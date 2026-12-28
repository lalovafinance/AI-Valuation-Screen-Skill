"""Find companies with concrete AI activity and show how they are valued against industry peers.

Python 3.9 or later, no packages. Commands (run each with -h for its options):

  prepare       cut a Compustat-style annual file down to the columns used here
  add-labels    turn one filing's classifier output into one row of the AI activity file
  screen        rank the companies of one pricing year by idea score: low value, concrete AI use, business trend
  backtest      test whether past top-ranked companies earned higher returns the following year

How a company-year is built
  fundamentals  fiscal year t, from the 10-K for year t
  AI activity   the same 10-K
  peers         every company with financials, with or without AI data; only companies with AI data can be picked
  price         the first fiscal year-end after that 10-K was filed (end of year t+1), or --prices
  return        from that price to the next fiscal year-end (t+2); backtest only
Everything used to pick a company was public before the price it is judged at.
"""
import argparse
import csv
import json
import math
import re
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta

csv.field_size_limit(10**8)

COLUMNS = ["gvkey", "cik", "tic", "conm", "datadate", "fyear", "sic", "at", "ceq", "sale", "oibdp", "ib", "xrd",
           "dltt", "dlc", "csho", "prcc_f", "ajex", "dvpsx_f"]
LOW_SUBSTANCE, LOW_PRODUCT = 0.25, 0.10        # below these a concern is shown; the score does not change
AI_COLUMNS = ["cik", "report_date", "filing_date", "ai_activity", "ai_sentences"]


# ---------------------------------------------------------------- small helpers

def num(v):
    try:
        x = float(v)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError):
        return None


def to_date(v):
    """ISO, m/d/yyyy or an Excel serial number."""
    v = (v or "").strip()
    if v.isdigit() and len(v) == 5:
        return date(1899, 12, 30) + timedelta(days=int(v))
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%Y%m%d"):
        try:
            return datetime.strptime(v, fmt).date()
        except ValueError:
            pass
    return None


def firm_id(v):
    return str(v or "").strip().split(".")[0].lstrip("0")


def mean(x):
    return sum(x) / len(x) if x else None


def median(x):
    s = sorted(x)
    n = len(s)
    return None if not n else (s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2)


def tstat(x):
    if len(x) < 3:
        return None
    m = mean(x)
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))
    return m / (sd / math.sqrt(len(x))) if sd else None


# two-sided 5% critical values of Student's t by degrees of freedom (years - 1)
T_CRIT = {2: 4.30, 3: 3.18, 4: 2.78, 5: 2.57, 6: 2.45, 7: 2.36, 8: 2.31, 9: 2.26, 10: 2.23, 15: 2.13, 20: 2.09}


def t_needed(years):
    df = years - 1
    return None if df < 2 else T_CRIT[max(k for k in T_CRIT if k <= df)]


def clip(x, lo, hi):
    return max(lo, min(hi, x))


def industry(sic):
    """Fama-French 12 industries. Financial companies (11) are dropped by default."""
    s = int(num(sic) or 0)

    def r(*spans):
        return any(a <= s <= b for a, b in spans)
    if r((100, 999), (2000, 2399), (2700, 2749), (2770, 2799), (3100, 3199), (3940, 3989)):
        return 1
    if r((2500, 2519), (2590, 2599), (3630, 3659), (3710, 3711), (3714, 3714), (3716, 3716), (3750, 3751),
         (3792, 3792), (3900, 3939), (3990, 3999)):
        return 2
    if r((2520, 2589), (2600, 2699), (2750, 2769), (3000, 3099), (3200, 3569), (3580, 3629), (3700, 3709),
         (3712, 3713), (3715, 3715), (3717, 3749), (3752, 3791), (3793, 3799), (3830, 3839), (3860, 3899)):
        return 3
    if r((1200, 1399), (2900, 2999)):
        return 4
    if r((2800, 2829), (2840, 2899)):
        return 5
    if r((3570, 3579), (3660, 3692), (3694, 3699), (3810, 3829), (7370, 7379)):
        return 6
    if r((4800, 4899)):
        return 7
    if r((4900, 4949)):
        return 8
    if r((5000, 5999), (7200, 7299), (7600, 7699)):
        return 9
    if r((2830, 2839), (3693, 3693), (3840, 3859), (8000, 8099)):
        return 10
    if r((6000, 6999)):
        return 11
    return 12


IND_NAMES = ["", "Consumer nondurables", "Consumer durables", "Manufacturing", "Energy", "Chemicals",
             "Business equipment and software", "Telecom", "Utilities", "Shops", "Healthcare", "Finance", "Other"]


def ols(X, y):
    """Least squares by normal equations with a tiny ridge, so a constant column cannot break it."""
    k = len(X[0])
    A = [[sum(r[i] * r[j] for r in X) + (1e-8 * len(X) if i == j else 0) for j in range(k)]
         + [sum(r[i] * v for r, v in zip(X, y))] for i in range(k)]
    for i in range(k):
        p = max(range(i, k), key=lambda q: abs(A[q][i]))
        A[i], A[p] = A[p], A[i]
        for q in range(k):
            if q != i:
                f = A[q][i] / A[i][i]
                for c in range(i, k + 1):
                    A[q][c] -= f * A[i][c]
    return [A[i][k] / A[i][i] for i in range(k)]


# ---------------------------------------------------------------- reading

def read_financials(path):
    """{firm: {fiscal year-end: row}}, one row per firm and date."""
    with open(path, encoding="utf-8-sig", errors="replace", newline="") as h:
        r = csv.reader(h)
        head = [c.strip().lower() for c in next(r)]
        need = [c for c in COLUMNS if c not in head and c not in ("tic", "dvpsx_f", "ajex")]
        if need:
            sys.exit(f"{path} lacks these columns: {', '.join(need)}")
        ix = {c: head.index(c) for c in COLUMNS if c in head}
        flt = [(head.index(c), v) for c, v in (("indfmt", "INDL"), ("consol", "C"), ("datafmt", "STD")) if c in head]
        prim = head.index("linkprim") if "linkprim" in head else None
        out, rank = defaultdict(dict), {}
        for x in r:
            if len(x) != len(head) or any(x[i] not in (v, "") for i, v in flt):
                continue
            row = {c: x[i] for c, i in ix.items()}
            g, d = firm_id(row["gvkey"]), to_date(row["datadate"])
            if not g or not d:
                continue
            for c in COLUMNS[7:]:
                row[c] = num(row.get(c))
            row["date"] = d
            # keep the primary share class, then the fuller row
            q = (prim is None or x[prim] in ("P", "C"), sum(row[c] is not None for c in COLUMNS[7:]))
            if (g, d) not in rank or q > rank[g, d]:
                rank[g, d] = q
                out[g][d] = row
    return out


def read_ai(path):
    """{cik: [filing, ...]}. An amended or repeated filing for the same period: the first one filed is kept."""
    best = {}
    with open(path, encoding="utf-8-sig", newline="") as h:
        rd = csv.DictReader(h)
        miss = [c for c in AI_COLUMNS if c not in (rd.fieldnames or [])]
        if miss:
            sys.exit(f"{path} lacks these columns: {', '.join(miss)}")
        for r in rd:
            p, f = to_date(r["report_date"]), to_date(r["filing_date"])
            a = num(r["ai_activity"])
            if not p or not f or a is None:
                continue
            k = (firm_id(r["cik"]), p)
            if k not in best or f < best[k]["filed"]:
                best[k] = {"period": p, "filed": f, "activity": a, "sentences": num(r["ai_sentences"]) or 0}
    out = defaultdict(list)
    for (c, _), v in best.items():
        out[c].append(v)
    return out


def read_prices(path):
    """cik, price_date, market_cap (millions): prices the user supplies for a current screen."""
    out = {}
    with open(path, encoding="utf-8-sig", newline="") as h:
        for r in csv.DictReader(h):
            d, m = to_date(r["price_date"]), num(r["market_cap"])
            if d and m:
                out[firm_id(r["cik"])] = (d, m)
    return out


def read_sentences(path):
    """cik, filing_date, label, concrete, sentence: the concrete Current sentences of each 10-K."""
    out = defaultdict(list)
    with open(path, encoding="utf-8-sig", newline="") as h:
        for r in csv.DictReader(h):
            if r["label"] == "Current" and r["concrete"].strip().lower() == "true":
                out[firm_id(r["cik"]), to_date(r["filing_date"])].append(r["sentence"])
    return out


def read_measures(path):
    """{cik: [row, ...]} from company_measures.py of the ai-disclosure-classifier skill (its add or its panel output)."""
    out = defaultdict(list)
    with open(path, encoding="utf-8-sig", newline="") as h:
        rd = csv.DictReader(h)
        miss = [c for c in ("cik", "report_date", "filing_date", "substance_share", "product_share", "note") if c not in (rd.fieldnames or [])]
        if miss:
            sys.exit(f"{path} lacks these columns: {', '.join(miss)}. Make it with company_measures.py.")
        for r in rd:
            p = to_date(r["report_date"])
            if p:
                out[firm_id(r["cik"])].append({"period": p, "filed": to_date(r["filing_date"]), "measures_note": r["note"],
                                              **{k: num(r.get(k)) for k in ("substance_share", "product_share", "d_aicur_conc")}})
    return out


# ---------------------------------------------------------------- building company-years

def next_year(dates, d):
    for e in dates:
        if 330 <= (e - d).days <= 400:
            return e
    return None


def build(fin, ai, prices=None, min_cap=50.0, min_price=1.0, keep_financials=False):
    obs, skipped = [], defaultdict(int)
    for g, years in fin.items():
        dates = sorted(years)
        for i, d in enumerate(dates):
            f = years[d]
            cik = firm_id(f["cik"])
            ind = industry(f["sic"])
            if ind == 11 and not keep_financials:
                continue
            filing = next((a for a in ai.get(cik, []) if abs((a["period"] - d).days) <= 10), None)
            e = next_year(dates, d)
            if prices is not None:
                if cik not in prices or i != len(dates) - 1:
                    continue
                pdate, cap, price = prices[cik][0], prices[cik][1], None
            else:
                if e is None:
                    continue
                p = years[e]
                if not p["csho"] or not p["prcc_f"]:
                    skipped["no price"] += 1
                    continue
                pdate, price, cap = e, p["prcc_f"], p["csho"] * p["prcc_f"]
            # without AI data a company still serves as a valuation peer; its 10-K is taken as public after 120 days
            filed = filing["filed"] if filing else d + timedelta(days=120)
            if filed >= pdate:
                skipped["10-K filed after the price date"] += 1
                continue
            if (pdate - filed).days > 550:
                skipped["10-K too old"] += 1
                continue
            if cap < min_cap or (price is not None and price < min_price):
                skipped["too small"] += 1
                continue
            if not f["at"] or not f["ceq"] or f["ceq"] <= 0 or f["ib"] is None or not f["sale"] or f["sale"] <= 0:
                skipped["missing fundamentals or negative book value"] += 1
                continue
            prev = next((years[q] for q in reversed(dates[:i]) if 330 <= (d - q).days <= 400), None)
            o = {"gvkey": g, "cik": cik, "tic": f.get("tic") or "", "company": f["conm"], "industry": ind,
                 "fiscal_year_end": d, "filed": filing["filed"] if filing else None, "price_date": pdate, "market_cap": cap,
                 "book": f["ceq"], "ai_activity": filing["activity"] if filing else None,
                 "ai_sentences": filing["sentences"] if filing else None,
                 "sales": f["sale"], "margin": f["oibdp"] / f["sale"] if f["oibdp"] is not None else None,
                 "growth": None, "margin_change": None, "ret": None, "year": pdate.year, "loss": f["ib"] < 0}
            if prev and prev["sale"] and prev["sale"] > 0:
                o["growth"] = f["sale"] / prev["sale"] - 1
                if prev["oibdp"] is not None and o["margin"] is not None:
                    o["margin_change"] = o["margin"] - prev["oibdp"] / prev["sale"]
            debt = (f["dltt"] or 0) + (f["dlc"] or 0)
            ni = f["ib"]
            lni = math.log(max(abs(ni), 0.01))
            o["y"] = math.log(cap)
            o["x"] = [1.0, math.log(f["ceq"]), lni, float(ni < 0), lni * (ni < 0), clip(debt / f["at"], 0, 1.5),
                      clip(o["growth"] or 0, -0.5, 1), clip((f["xrd"] or 0) / f["at"], 0, 0.5)]
            if prices is None:
                o["next"] = None
                z = next_year(dates, e)
                if z:
                    a, b = years[e], years[z]
                    if a["prcc_f"] and b["prcc_f"]:
                        ja, jb = a["ajex"] or 1, b["ajex"] or 1
                        o["ret"] = ((b["prcc_f"] + (b["dvpsx_f"] or 0)) / jb) / (a["prcc_f"] / ja) - 1
                        o["next"] = z
            obs.append(o)
    return obs, skipped


def value(obs, min_group=30):
    """valuation gap = actual minus expected log market value, within industry and pricing year."""
    groups = defaultdict(list)
    for o in obs:
        groups[o["year"], o["industry"]].append(o)
    kept, fits = [], {}
    for k, g in groups.items():
        if len(g) < min_group:
            continue
        b = ols([o["x"] for o in g], [o["y"] for o in g])
        for o in g:
            o["gap"] = o["y"] - sum(p * q for p, q in zip(b, o["x"]))
            o["expected_cap"] = math.exp(o["y"] - o["gap"])
        for n, o in enumerate(sorted(g, key=lambda o: o["gap"])):
            o["gap_pct"] = 100 * (n + 0.5) / len(g)
        m = mean([o["y"] for o in g])
        err = math.sqrt(sum(o["gap"] ** 2 for o in g) / max(1, len(g) - len(b)))
        for o in g:
            o["model_error"] = math.exp(err)              # typical error as a factor: 2.9 = off by 2.9 times
            o["within_error"] = abs(o["gap"]) <= err
        fits[k] = 1 - sum(o["gap"] ** 2 for o in g) / sum((o["y"] - m) ** 2 for o in g)
        kept += g
    return kept, fits


def flags(o, a):
    o["strong_ai"] = o["ai_activity"] is not None and o["ai_activity"] >= a.min_activity and \
        (not o["ai_sentences"] or o["ai_activity"] / o["ai_sentences"] >= a.min_share)
    o["cheap"] = o["gap_pct"] <= a.cheap_pct
    o["not_shrinking"] = o["growth"] is not None and o["growth"] >= 0 and \
        o["margin_change"] is not None and o["margin_change"] >= -0.02
    o["match"] = o["strong_ai"] and o["cheap"] and o["not_shrinking"]


WEIGHTS = {"value": 0.4, "ai": 0.4, "trend": 0.2}        # fixed before any ranking was seen; do not tune them


def percentiles(values):
    """0 to 100 for each value, ties sharing their average place; None stays None."""
    values = [None if v is None else round(v, 9) for v in values]        # rounding noise is not a difference
    known = sorted(v for v in values if v is not None)
    place = {}
    for i, v in enumerate(known):
        place.setdefault(v, []).append(i)
    return [None if v is None else 100 * (mean(place[v]) + 0.5) / len(known) for v in values]


def score(obs, weights=WEIGHTS, top=20):
    """Idea score, 0 to 100: weighted geometric mean of low value, concrete AI use and business trend.

    A company without AI data, or without a prior year to compare with, is not ranked."""
    groups, years = defaultdict(list), defaultdict(list)
    for o in obs:
        groups[o["year"], o["industry"]].append(o)
    for g in groups.values():
        for o, a, b in zip(g, percentiles([o["growth"] for o in g]), percentiles([o["margin_change"] for o in g])):
            known = [v for v in (a, b) if v is not None]
            o["trend_score"] = mean(known) if known else None
            o["value_score"] = 100 - o["gap_pct"]
            o["ai_score"] = None if o["ai_activity"] is None else 100 * (1 - 0.5 ** (o["ai_activity"] / 1.5))
            parts = {k: o[k + "_score"] for k in weights}
            o["idea_score"] = None if None in parts.values() else 0.0 if min(parts.values()) <= 0 else \
                math.exp(sum(w * math.log(parts[k]) for k, w in weights.items()) / sum(weights.values()))
            o["rank"], o["concerns"] = None, concerns(o)
            if o["idea_score"]:
                years[o["year"]].append(o)
    for g in years.values():
        for n, o in enumerate(sorted(g, key=lambda o: -o["idea_score"]), 1):
            o["rank"] = n
    for o in obs:
        o["top"] = o["rank"] is not None and o["rank"] <= top


def concerns(o):
    """What to look into before taking a high score seriously. These do not change the score."""
    c = []
    if o["loss"]:
        c.append("loses money")
    if o["gap_pct"] <= 5:
        c.append("extremely low value, look for a cause")
    if o["within_error"]:
        c.append("low value is within model error")
    if o["ai_activity"] is not None and 0 < o["ai_activity"] < 1.5:
        c.append("thin AI evidence")
    if o["growth"] is not None and o["growth"] > 1:
        c.append("sales more than doubled")
    if o["growth"] is not None and o["growth"] < 0:
        c.append("sales fell")
    return "; ".join(c)


def add_measures(obs, measures):
    """Put the company measures of the same 10-K beside each company. For information only: scores and ranks stay the same."""
    n = 0
    for o in obs:
        m = next((m for m in measures.get(o["cik"], []) if o["filed"] and abs((m["period"] - o["fiscal_year_end"]).days) <= 10
                  and m["filed"] in (None, o["filed"])), None)
        if not m:
            continue
        n += 1
        o.update({k: m[k] for k in ("substance_share", "product_share", "d_aicur_conc", "measures_note")})
        c = [o["concerns"]] if o["concerns"] else []
        if o["rank"] and m["substance_share"] is not None and m["substance_share"] < LOW_SUBSTANCE:
            c.append("little of its AI talk is specific")
        if o["rank"] and m["product_share"] is not None and m["product_share"] < LOW_PRODUCT:
            c.append("its AI is not in what it sells")
        o["concerns"] = "; ".join(c)
    return n


def distinct(texts, same=0.6):
    """Group near-identical sentences: a list of index lists. Same = share of words in common (Jaccard)."""
    groups = []
    for i, t in enumerate(texts):
        w = set(re.findall(r"[a-z0-9]+", t.lower()))
        for g in groups:
            if len(w & g[0]) >= same * max(1, len(w | g[0])):
                g[1].append(i)
                break
        else:
            groups.append((w, [i]))
    return [g[1] for g in groups]


def activity(rows, texts=None):
    """(expected number of concrete Current sentences, AI sentences), each repeated sentence counted once.

    rows: classifier outputs from Items 1 and 7; texts: their target sentences, or None to skip the repeat check."""
    rows = [(r, t) for r, t in zip(rows, texts or [None] * len(rows)) if r["label"] != "NotAI"]
    groups = distinct([t for _, t in rows]) if texts else [[i] for i in range(len(rows))]
    score = [r["probs"]["Current"] if r["concrete"] else 0.0 for r, _ in rows]
    return sum(max(score[i] for i in g) for g in groups), len(groups)


# ---------------------------------------------------------------- commands

def cmd_prepare(a):
    fin = read_financials(a.source)
    with open(a.out, "w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, COLUMNS, extrasaction="ignore")
        w.writeheader()
        n = 0
        for g in fin:
            for d in sorted(fin[g]):
                w.writerow({**fin[g][d], "gvkey": g, "datadate": d.isoformat()})
                n += 1
    print(f"{n} company-years for {len(fin)} companies written to {a.out}")


def cmd_add_labels(a):
    items = {}
    if a.meta:
        for line in open(a.meta, encoding="utf-8"):
            if line.strip():
                m = json.loads(line)
                items[m["id"]] = str(m.get("item", ""))
    text = open(a.labels, encoding="utf-8").read().strip()
    try:
        rows = json.loads(text)
        rows = rows.get("outputs", [rows]) if isinstance(rows, dict) else rows
    except json.JSONDecodeError:
        rows = [json.loads(x) for x in text.splitlines() if x.strip()]
    if items:
        lost = set(items) - {r["id"] for r in rows}
        if lost:
            sys.exit(f"{len(lost)} records have no label, e.g. {sorted(lost)[:3]}. Label them first.")
    texts = {}
    if a.records:
        for line in open(a.records, encoding="utf-8"):
            if line.strip():
                m = json.loads(line)
                texts[m["id"]] = m["target"]
        gone = [r["id"] for r in rows if r["id"] not in texts]
        if gone:
            sys.exit(f"{len(gone)} labels have no record in {a.records}, e.g. {gone[:3]}")
    main = [r for r in rows if items.get(r["id"], "").upper() != "1A"]
    risk = [r for r in rows if items.get(r["id"], "").upper() == "1A"]
    act, n_main = activity(main, [texts[r["id"]] for r in main] if texts else None)
    n_ai = n_main + activity(risk, [texts[r["id"]] for r in risk] if texts else None)[1]
    new = {"cik": a.cik, "report_date": a.report_date, "filing_date": a.filing_date,
           "ai_activity": round(act, 3), "ai_sentences": n_ai}
    try:
        old = list(csv.DictReader(open(a.out, encoding="utf-8-sig", newline="")))
    except FileNotFoundError:
        old = []
    old = [r for r in old if (firm_id(r["cik"]), r["report_date"]) != (firm_id(a.cik), a.report_date)]
    with open(a.out, "w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, AI_COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(old + [new])
    if a.sentences:
        if not texts:
            sys.exit("--sentences needs --records")
        cols = ["cik", "filing_date", "label", "concrete", "sentence"]
        try:
            old = list(csv.DictReader(open(a.sentences, encoding="utf-8-sig", newline="")))
        except FileNotFoundError:
            old = []
        old = [r for r in old if (firm_id(r["cik"]), r["filing_date"]) != (firm_id(a.cik), a.filing_date)]
        with open(a.sentences, "w", encoding="utf-8", newline="") as h:
            w = csv.DictWriter(h, cols, extrasaction="ignore")
            w.writeheader()
            w.writerows(old + [dict(cik=a.cik, filing_date=a.filing_date, label=r["label"], concrete=r["concrete"],
                                    sentence=texts[r["id"]]) for r in main])
    print(f"CIK {a.cik}: AI activity {act:.2f} from {n_ai} distinct AI sentences")


OUT = ["rank", "company", "tic", "cik", "industry_name", "idea_score", "value_score", "ai_score", "trend_score", "concerns",
       "price_date", "fiscal_year_end", "filed", "market_cap", "industry_rank_pct", "model_error", "within_error",
       "ai_activity", "ai_sentences", "growth", "margin", "margin_change", "loss",
       "substance_share", "product_share", "d_aicur_conc", "measures_note"]


def load(a):
    prices = read_prices(a.prices) if getattr(a, "prices", None) else None
    obs, skipped = build(read_financials(a.financials), read_ai(a.ai), prices, a.min_cap)
    obs, fits = value(obs, a.min_group)
    for o in obs:
        flags(o, a)
    score(obs, top=a.top)
    return obs, skipped, fits


def cmd_screen(a):
    obs, skipped, fits = load(a)
    if not obs:
        sys.exit(f"No company could be valued. Skipped: {dict(skipped)}")
    # the latest year with a full set of companies; the last calendar year in an export is often a fragment
    size = defaultdict(int)
    for o in obs:
        size[o["year"]] += 1
    year = a.year or max(y for y in size if size[y] >= 0.5 * max(size.values()))
    obs = [o for o in obs if o["year"] == year]
    if not obs:
        sys.exit(f"No company could be valued in {year}. Years available: {sorted(size)}")
    obs.sort(key=lambda o: (o["rank"] is None, o["rank"] or 0, o["company"]))
    if a.measures and not add_measures(obs, read_measures(a.measures)):
        sys.exit(f"No 10-K in {a.measures} matches a company in this list. Check cik, report_date and filing_date.")
    with open(a.out, "w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, OUT, extrasaction="ignore")
        w.writeheader()
        for o in obs:
            r = {**o, "industry_name": IND_NAMES[o["industry"]], "industry_rank_pct": round(o["gap_pct"], 1)}
            w.writerow({k: round(v, 4) if isinstance(v, float) else v for k, v in r.items()})
    lo, hi = min(o["price_date"] for o in obs), max(o["price_date"] for o in obs)
    print(f"Pricing year {year} (prices from {lo} to {hi}): {len(obs)} companies valued, "
          f"{sum(o['ai_activity'] is not None for o in obs)} of them with AI data, {sum(o['rank'] is not None for o in obs)} "
          f"report concrete AI use and are ranked")
    print("Fit of the valuation model by industry (R2): "
          + ", ".join(f"{IND_NAMES[k[1]]} {v:.2f}" for k, v in sorted(fits.items()) if k[0] == year))
    print("Scores run from 0 to 100. Value: 95 means only 5% of industry peers are valued lower for their fundamentals.\n")
    print(f"{'rank':>4}  {'company':32}{'score':>6}{'value':>7}{'AI':>5}{'trend':>7}  concerns")
    for o in obs[:a.top]:
        if o["rank"]:
            print(f"{o['rank']:>4}  {o['company'][:31]:32}{o['idea_score']:>6.0f}{o['value_score']:>7.0f}{o['ai_score']:>5.0f}"
                  f"{o['trend_score']:>7.0f}  {o['concerns'] or '-'}")
    if a.measures:
        pc = lambda x: "-" if x is None else f"{100 * x:.0f}%"
        print("\nWHAT KIND OF AI (information only, not in the score). Specific: concrete current AI as a share of all its AI talk. Sold: AI in"
              "\nwhat it sells as a share of its current AI. Change: concrete current AI per 10,000 words, against the 10-K a year earlier.\n")
        print(f"{'rank':>4}  {'company':32}{'specific':>9}{'sold':>7}{'change':>8}  note")
        for o in obs[:a.top]:
            if o["rank"]:
                d = o.get("d_aicur_conc")
                print(f"{o['rank']:>4}  {o['company'][:31]:32}{pc(o.get('substance_share')):>9}{pc(o.get('product_share')):>7}"
                      f"{'-' if d is None else format(d, '+.1f'):>8}  {o.get('measures_note', 'no measures') or '-'}")
    if not a.sentences:
        print("\nAI evidence not checked: add --sentences FILE to see whose AI each company describes.")
        return
    text = read_sentences(a.sentences)
    print("\nAI EVIDENCE. Decide for each company whether this AI is its own. If every sentence is about a partner's, supplier's or "
          "customer's AI, take the company out of any list you show and say why.")
    for o in obs[:a.top]:
        if o["rank"]:
            t = text.get((o["cik"], o["filed"]), [])
            t = [t[g[0]] for g in distinct(t)]
            print(f"\n{o['rank']}. {o['company']}: {len(t)} different concrete sentences" + ("" if t else ", so the AI score is unverified"))
            for x in t[:4]:
                print("   - " + (x if len(x) <= 300 else x[:297] + "..."))


def market_return(index, d0, d1):
    """Compounded monthly market return over the months after d0 up to d1."""
    r, n = 1.0, 0
    y, m = d0.year, d0.month
    while (y, m) < (d1.year, d1.month):
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
        if (y, m) not in index:
            return None
        r *= 1 + index[y, m]
        n += 1
    return r - 1 if n else None


def cmd_backtest(a):
    obs, skipped, _ = load(a)
    index = {}
    if a.market:
        for r in csv.DictReader(open(a.market, encoding="utf-8-sig", newline="")):
            r = {k.lower(): v for k, v in r.items()}
            d, v = to_date(r["date"]), num(r["vwretd"])
            if d and v is not None:
                index[d.year, d.month] = v
    last = max((o["next"] for o in obs if o["next"]), default=None)
    if last is None:
        sys.exit(f"No company has a following-year return. Skipped: {dict(skipped)}")
    obs = [o for o in obs if (last - o["price_date"]).days >= 366]
    lost = defaultdict(lambda: [0, 0])

    def group(o):
        if o["ai_activity"] is None:
            return "AI unknown"
        if o["strong_ai"]:
            return "AI, cheap" if o["cheap"] else "AI, not cheap"
        return "no AI, cheap" if o["cheap"] else "no AI, not cheap"
    for o in obs:
        for g in [group(o)] + (["match"] if o["match"] else []) + (["top ranked"] if o["top"] else []):
            lost[g][0] += 1
            lost[g][1] += o["ret"] is None
    obs = [o for o in obs if o["ret"] is not None]
    s = sorted(o["ret"] for o in obs)
    lo, hi = s[int(0.01 * len(s))], s[int(0.99 * len(s)) - 1]
    peers = defaultdict(list)
    for o in obs:
        o["ret"] = clip(o["ret"], lo, hi)
        peers[o["year"], o["industry"]].append(o["ret"])
    for o in obs:
        o["adj"] = o["ret"] - mean(peers[o["year"], o["industry"]])
        m = market_return(index, o["price_date"], o["next"]) if index else None
        o["mkt"] = o["ret"] - m if m is not None else None
    names = ["top ranked", "match", "AI, cheap", "AI, not cheap", "no AI, cheap", "no AI, not cheap", "AI unknown"]
    sets = {n: [o for o in obs if (o["top"] if n == "top ranked" else o["match"] if n == "match" else group(o) == n)]
            for n in names}
    years = sorted({o["year"] for o in obs})
    res = {"pricing_years": years, "company_years": len(obs), "groups": {}, "contrasts": {}}
    print(f"{len(obs)} company-years, pricing years {years[0]} to {years[-1]}; returns are for the following year\n")
    print(f"{'group':18}{'n':>6}{'mean':>8}{'median':>8}{'vs market':>11}{'vs industry':>13}{'no return*':>12}")
    pc = lambda v: "n/a" if v is None else f"{100 * v:.1f}%"
    for n in names:
        g = sets[n]
        if not g:
            continue
        v = {"n": len(g), "mean": mean([o["ret"] for o in g]), "median": median([o["ret"] for o in g]),
             "vs_market": mean([o["mkt"] for o in g if o["mkt"] is not None]), "vs_industry": mean([o["adj"] for o in g]),
             "no_return": lost[n][1] / lost[n][0] if lost[n][0] else None}
        res["groups"][n] = v
        print(f"{n:18}{v['n']:>6}{pc(v['mean']):>8}{pc(v['median']):>8}{pc(v['vs_market']):>11}"
              f"{pc(v['vs_industry']):>13}{pc(v['no_return']):>12}")
    print("* no later price: acquired, delisted or missing. These are left out, which can flatter any group.\n")
    print("Contrasts, industry-adjusted. The average is over years, so one big year cannot decide it.")
    for hi_, lo_ in (("top ranked", "no AI, cheap"), ("AI, cheap", "no AI, cheap"), ("match", "no AI, cheap"), ("AI, cheap", "AI, not cheap"),
                     ("no AI, cheap", "no AI, not cheap")):
        d = {}
        for y in years:
            p = [o["adj"] for o in sets[hi_] if o["year"] == y]
            q = [o["adj"] for o in sets[lo_] if o["year"] == y]
            if len(p) >= a.min_year_n and len(q) >= a.min_year_n:
                d[y] = mean(p) - mean(q)
        t = tstat(list(d.values()))
        res["contrasts"][f"{hi_} minus {lo_}"] = {"by_year": d, "mean": mean(list(d.values())), "t": t,
                                                   "t_needed": t_needed(len(d))}
        print(f"  {hi_ + ' minus ' + lo_:38} {pc(mean(list(d.values()))):>7}  t = "
              f"{'n/a' if t is None else f'{t:.2f} (needs {t_needed(len(d)):.2f})'}  over {len(d)} years   "
              + " ".join(f"{y}:{100 * v:+.0f}" for y, v in d.items()))
    if a.out:
        json.dump(res, open(a.out, "w", encoding="utf-8"), indent=1)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    q = s.add_parser("prepare")
    q.add_argument("source")
    q.add_argument("--out", required=True)
    q.set_defaults(run=cmd_prepare)
    q = s.add_parser("add-labels")
    q.add_argument("labels", help="classifier output: JSON lines or a JSON list")
    q.add_argument("--meta", help="records.meta.jsonl from build_records.py; checks ids and leaves out Item 1A")
    q.add_argument("--records", help="records.jsonl given to the classifier; needed to count repeated sentences once")
    q.add_argument("--sentences", help="file of labeled sentences to create or update, for the evidence check in screen")
    q.add_argument("--cik", required=True)
    q.add_argument("--report-date", required=True, help="fiscal year-end, YYYY-MM-DD")
    q.add_argument("--filing-date", required=True, help="YYYY-MM-DD")
    q.add_argument("--out", required=True, help="AI activity file to create or update")
    q.set_defaults(run=cmd_add_labels)
    for name, fn in (("screen", cmd_screen), ("backtest", cmd_backtest)):
        q = s.add_parser(name)
        q.add_argument("--financials", required=True)
        q.add_argument("--ai", required=True)
        q.add_argument("--top", type=int, default=20, help="length of the list shown or tested (default 20)")
        q.add_argument("--min-activity", type=float, default=1.5,
                       help="backtest filter: expected concrete Current sentences (default 1.5, about two clear ones)")
        q.add_argument("--min-share", type=float, default=0.25, help="backtest filter: share of AI sentences (default 0.25)")
        q.add_argument("--cheap-pct", type=float, default=30, help="backtest filter: cheapest X%% of the industry-year (default 30)")
        q.add_argument("--min-cap", type=float, default=50, help="smallest market value, $ millions (default 50)")
        q.add_argument("--min-group", type=int, default=30, help="companies needed per industry-year (default 30)")
        q.add_argument("--out", required=name == "screen")
        if name == "screen":
            q.add_argument("--prices", help="cik, price_date, market_cap ($ millions) for a current screen")
            q.add_argument("--sentences", help="cik, filing_date, label, concrete, sentence: prints the AI evidence of the top companies")
            q.add_argument("--measures", help="company measures from the ai-disclosure-classifier skill: shown beside the ranking, not scored")
            q.add_argument("--year", type=int, help="pricing year (default: latest full year)")
        else:
            q.add_argument("--market", help="monthly index file with DATE and vwretd")
            q.add_argument("--min-year-n", type=int, default=5, help="companies per side for a year to count")
        q.set_defaults(run=fn)
    a = p.parse_args()
    for f in (sys.stdout, sys.stderr):
        f.reconfigure(encoding="utf-8", errors="replace")     # 10-K text holds characters a Windows console cannot print
    a.run(a)


if __name__ == "__main__":
    main()
