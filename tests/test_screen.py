"""Run: python tests/test_screen.py   Made-up companies with a known answer; no licensed data."""
import csv, json, math, random, subprocess, sys, tempfile
from pathlib import Path
S = Path(__file__).parent.parent / "ai-valuation-screen/scripts/valuation_screen.py"
sys.path.insert(0, str(S.parent)); sys.dont_write_bytecode = True
import valuation_screen as v

def run(*a, ok=True):
    r = subprocess.run([sys.executable, "-B", str(S), *map(str, a)], capture_output=True, text=True, encoding="utf-8")
    assert (r.returncode == 0) == ok, r.stdout + r.stderr
    return r.stdout + r.stderr

def make(d, bonus):
    """200 software companies, 2015-2023. The first 40 have AI; 20 of those are priced at half their normal value."""
    rnd = random.Random(1); fin, ai = [], []
    for i in range(200):
        size = rnd.uniform(5, 8); price = None
        for y in range(2015, 2024):
            book = math.exp(size + 0.05 * (y - 2015)); cheap = i < 20
            cap = 2 * book * math.exp(rnd.gauss(0, 0.05)) * (0.5 if cheap else 1)
            new = cap / 100
            if price is not None and cheap: new = price * (1.05 + bonus)
            elif price is not None: new = price * 1.05
            price = new
            fin.append(dict(gvkey=i + 1, cik=1000 + i, tic=f"T{i}", conm=f"Firm {i}", datadate=f"{y}-12-31", fyear=y, sic=7372,
                at=2 * book, ceq=book, sale=book, oibdp=.2 * book, ib=.1 * book, xrd=.1 * book, dltt=.1 * book, dlc=0,
                csho=cap / new, prcc_f=new, ajex=1, dvpsx_f=0))
            if i < 150: ai.append(dict(cik=1000 + i, report_date=f"{y}-12-31", filing_date=f"{y + 1}-02-20", ai_activity=1.86 if i < 40 else 0, ai_sentences=4 if i < 40 else 1))
    for n, rows in (("fin", fin), ("ai", ai)):
        with open(d / f"{n}.csv", "w", newline="") as h:
            w = csv.DictWriter(h, rows[0]); w.writeheader(); w.writerows(rows)

# least squares, dates, industries
assert v.percentiles([3, None, 1, 3]) == [100 * 2 / 3, None, 100 / 6, 100 * 2 / 3]
b = v.ols([[1, x, x * x % 7] for x in range(30)], [2 + 3 * x - .5 * (x * x % 7) for x in range(30)])
assert all(abs(p - q) < 1e-4 for p, q in zip(b, (2, 3, -.5))), b
assert str(v.to_date("43982")) == "2020-05-31" == str(v.to_date("5/31/2020")) == str(v.to_date("2020-05-31"))
assert [v.industry(x) for x in ("7372", "2834", "6020", "4911", "3711")] == [6, 10, 11, 8, 2]
with tempfile.TemporaryDirectory() as t:
    d = Path(t)
    for bonus in (0, .10):
        make(d, bonus)
        out = run("backtest", "--financials", d / "fin.csv", "--ai", d / "ai.csv", "--cheap-pct", 10, "--out", d / "r.json")
        r = json.load(open(d / "r.json"))
        assert abs(r["contrasts"]["AI, cheap minus AI, not cheap"]["mean"] - bonus) < .002, out
        assert r["groups"]["AI unknown"]["n"] == 50 * len(r["pricing_years"])
    run("screen", "--financials", d / "fin.csv", "--ai", d / "ai.csv", "--out", d / "s.csv")
    s = list(csv.DictReader(open(d / "s.csv")))
    assert {x["company"] for x in s[:20]} == {f"Firm {i}" for i in range(20)} and [x["rank"] for x in s[:3]] == ["1", "2", "3"]
    assert sum(x["rank"] != "" for x in s) == 40 and all(x["idea_score"] in ("", "0.0") for x in s if not x["rank"])   # no AI use or no data: not ranked
    x = s[0]; assert abs(float(x["idea_score"]) - float(x["value_score"]) ** .4 * float(x["ai_score"]) ** .4 * float(x["trend_score"]) ** .2) < .01
    # a 10-K filed after the price date must not be used
    a = list(csv.DictReader(open(d / "ai.csv")))
    for x in a: x["filing_date"] = f"{int(x['report_date'][:4]) + 2}-02-20"
    with open(d / "late.csv", "w", newline="") as h: w = csv.DictWriter(h, a[0]); w.writeheader(); w.writerows(a)
    run("screen", "--financials", d / "fin.csv", "--ai", d / "late.csv", "--out", d / "s2.csv")
    assert not any(x["ai_activity"] for x in csv.DictReader(open(d / "s2.csv")))
    # user prices
    with open(d / "p.csv", "w") as h:
        h.write("cik,price_date,market_cap\n" + "".join(f"{x['cik']},2024-06-28,{float(x['csho']) * float(x['prcc_f'])}\n" for x in csv.DictReader(open(d / "fin.csv")) if x["fyear"] == "2023"))
    assert "40 report concrete AI use" in run("screen", "--financials", d / "fin.csv", "--ai", d / "ai.csv", "--prices", d / "p.csv", "--out", d / "s3.csv")
    # classifier output
    pr = lambda c: {k: float(k == c) for k in ("Current", "Plan", "Demand", "Risk", "Generic", "NotAI")}
    L = [("a", "Current", True), ("b", "Current", False), ("c", "Current", True), ("d", "Risk", True), ("e", "NotAI", False)]
    (d / "l.jsonl").write_text("\n".join(json.dumps(dict(id=i, label=c, concrete=k, probs=pr(c))) for i, c, k in L))
    (d / "m.jsonl").write_text("\n".join(json.dumps(dict(id=i, item="1A" if i == "c" else "1")) for i, _, _ in L))
    base = ["add-labels", d / "l.jsonl", "--cik", 9, "--report-date", "2023-12-31", "--filing-date", "2024-02-20", "--out", d / "act.csv"]
    run(*base, "--meta", d / "m.jsonl"); run(*base, "--meta", d / "m.jsonl")
    x = list(csv.DictReader(open(d / "act.csv"))); assert len(x) == 1 and float(x[0]["ai_activity"]) == 1 and x[0]["ai_sentences"] == "4", x
    (d / "m.jsonl").write_text((d / "m.jsonl").read_text() + '\n{"id": "z", "item": "1"}'); assert "no label" in run(*base, "--meta", d / "m.jsonl", ok=False)
    # repeated sentences count once; different ones do not merge
    X = ["We use machine learning to price claims in our network.", "We use machine learning to price claims in our network today.", "Our robots use computer vision to sort parcels."]
    assert v.distinct(X) == [[0, 1], [2]]
    (d / "l2.jsonl").write_text("\n".join(json.dumps(dict(id=str(i), label="Current", concrete=True, probs=pr("Current"))) for i in range(3)))
    (d / "r2.jsonl").write_text("\n".join(json.dumps(dict(id=str(i), target=x)) for i, x in enumerate(X)))
    run("add-labels", d / "l2.jsonl", "--records", d / "r2.jsonl", "--cik", 8, "--report-date", "2023-12-31", "--filing-date", "2024-02-20", "--out", d / "a2.csv")
    x = list(csv.DictReader(open(d / "a2.csv")))[0]; assert float(x["ai_activity"]) == 2 and x["ai_sentences"] == "2", x
    # the evidence behind the ranking is printed, repeated sentences once, risk factors and vague claims left out
    run("add-labels", d / "l2.jsonl", "--records", d / "r2.jsonl", "--cik", 1000, "--report-date", "2022-12-31", "--filing-date", "2023-02-20", "--out", d / "a3.csv", "--sentences", d / "t.csv")
    assert len(list(csv.DictReader(open(d / "t.csv")))) == 3
    with open(d / "t.csv", "a", encoding="utf-8") as h: h.write("1000,2023-02-20,Current,False,A vague claim\n1001,2023-02-20,Current,True,\u25cf Our \u201csmart\u201d robots use AI\n")
    scr = ["screen", "--financials", d / "fin.csv", "--ai", d / "ai.csv", "--out", d / "s4.csv"]
    out = run(*scr, "--sentences", d / "t.csv"); assert "Firm 0: 2 different concrete" in out and "vague" not in out and "\u25cf Our" in out, out
    assert "unverified" in out and "not checked" in run(*scr)
    # company measures are shown and can add a concern, but never change a score or a rank; another 10-K's row is not used
    (d / "cm.csv").write_text("cik,report_date,filing_date,substance_share,product_share,d_aicur_conc,note\n"
                              "1000,2022-12-31,2023-02-20,0.1,0.05,1.5,sample\n1001,2022-12-31,2023-02-20,0.8,,,\n1002,2022-12-31,2023-06-01,0.1,0,,\n")
    out = run(*scr[:-1], d / "s5.csv", "--measures", d / "cm.csv"); n = {x["cik"]: x for x in csv.DictReader(open(d / "s5.csv"))}; o = {x["cik"]: x for x in csv.DictReader(open(d / "s4.csv"))}
    assert all(n[c][k] == o[c][k] for c in o for k in ("rank", "idea_score", "value_score", "ai_score", "trend_score")) and "WHAT KIND OF AI" in out
    assert "little of its AI talk is specific; its AI is not in what it sells" in n["1000"]["concerns"] and n["1000"]["d_aicur_conc"] == "1.5"
    assert n["1001"]["concerns"] == o["1001"]["concerns"] and n["1001"]["product_share"] == "" and n["1002"]["substance_share"] == "" == o["1000"]["substance_share"]
    (d / "cm.csv").write_text("cik,report_date,filing_date,substance_share,product_share,note\n5,2022-12-31,,0.1,0,\n"); assert "matches a company" in run(*scr, "--measures", d / "cm.csv", ok=False)
    # rank, model error and loss flag are reported
    assert all(1 <= float(x["model_error"]) < 3 and x["loss"] == "False" for x in s) and max(float(x["industry_rank_pct"]) for x in s[:20]) <= 10.1
print("all checks passed")
