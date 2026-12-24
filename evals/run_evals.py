"""Evals for the ai-valuation-screen skill, on real companies.

  python evals/run_evals.py behavior --data FOLDER [--arm skill|none] [--runs 3]
                                                     answer the requests in cases.json, then judge them
  python evals/run_evals.py triggers --classifier PATH               does the right skill load?
  python evals/run_evals.py report

FOLDER holds your own financials.csv, ai_activity.csv and ai_sentences.csv (and prices.csv for cases_2025.json), plus facts.txt: the true ranking and evidence, which
only the judge sees. They are not included, because Compustat and CRSP are licensed.
Needs the Claude Code CLI (set CLAUDE_BIN if it is not on the PATH). Runs cost money. Finished runs are kept and skipped."""
import argparse, json, os, re, shutil, subprocess, sys, tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent / "ai-valuation-screen"
OUT = HERE / "results"
C = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
MODEL, JUDGE = "claude-sonnet-5-5", "claude-opus-5-6"


def claude(prompt, cwd, model, *extra):
    env = {**os.environ, "PATH": str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"], "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([os.environ.get("CLAUDE_BIN", "claude"), "-p", "--model", model, "--setting-sources", "project",
                        "--no-session-persistence", "--strict-mcp-config", "--output-format", "stream-json", "--verbose", *extra],
                       input=prompt, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", timeout=900)
    ev = [json.loads(x) for x in r.stdout.splitlines() if x.startswith("{")]
    res = next((e for e in reversed(ev) if e.get("type") == "result"), {})
    tools = [c for e in ev if e.get("type") == "assistant" for c in e["message"].get("content", []) if c.get("type") == "tool_use"]
    return {"text": res.get("result") or "", "cost": res.get("total_cost_usd") or 0, "error": res.get("is_error", True),
            "seconds": (res.get("duration_ms") or 0) / 1000, "skills": [t["input"].get("skill") for t in tools if t["name"] == "Skill"],
            "tools": [t["name"] for t in tools], "stderr": r.stderr[-300:]}


def folder(*skills):
    d = Path(tempfile.mkdtemp(prefix="eval_"))
    for s in skills:
        shutil.copytree(s, d / ".claude/skills" / Path(s).name, ignore=shutil.ignore_patterns("__pycache__"))
    return d


def behave(job):
    arm, case, n, data = job
    f = OUT / f"{arm}-{case['id']}-{n}.json"
    if f.exists():
        return
    d = folder(*([SKILL] if arm == "skill" else []))
    for x in ("financials", "ai_activity", "ai_sentences", "prices"):
        if x != "prices" or (Path(data) / "prices.csv").exists():
            shutil.copy(Path(data) / f"{x}.csv", d)
    r = claude(case["prompt"] + "\n\n" + C["files_note"], d, MODEL, "--tools", "Skill,Read,Grep,Glob,Bash,Write", "--allowedTools",
               "Skill", "Read", "Grep", "Glob", "Write", "Bash(python:*)", "Bash(ls:*)", "Bash(head:*)", "Bash(cat:*)", "Bash(grep:*)")
    shutil.rmtree(d, ignore_errors=True)
    if r["error"]:
        print("run failed:", f.name, r["text"][:200], r["stderr"])
        return
    checks = "\n".join(f"- {c['id']}: {c['text']}" for c in case["checks"])
    e = folder()
    j = claude(f"Grade an assistant's answer against a list of checks. Judge only what the answer says. Facts you can rely on:\n{(Path(data) / 'facts.txt').read_text(encoding='utf-8')}"
               f"\n\nThe user asked:\n{case['prompt']}\n\n<answer>\n{r['text']}\n</answer>\n\nChecks:\n{checks}\n\nReply with one JSON object only: "
               "for each check id, {\"pass\": true or false, \"why\": \"one short sentence\"}.", e, JUDGE, "--tools", "")
    shutil.rmtree(e, ignore_errors=True)
    m = re.search(r"\{.*\}", j["text"], re.S)
    try:
        g = json.loads(m.group(0))
        assert set(g) == {c["id"] for c in case["checks"]}
    except (AttributeError, ValueError, AssertionError):
        print("grading failed:", f.name, j["text"][:200], j["stderr"])
        return
    f.write_text(json.dumps({"arm": arm, "case": case["id"], **r, "grades": g, "judge_cost": j["cost"]}, indent=1, ensure_ascii=False), encoding="utf-8")


def trigger(job):
    i, t, n, classifier = job
    f = OUT / f"trigger-{i:02d}-{n}.json"
    if f.exists():
        return
    d = folder(SKILL, classifier)
    r = claude(t["prompt"], d, MODEL, "--tools", "Skill,Read", "--max-turns", "2")
    shutil.rmtree(d, ignore_errors=True)
    f.write_text(json.dumps({**t, "got": (r["skills"] or ["none"])[0], "cost": r["cost"]}, ensure_ascii=False), encoding="utf-8")


def report():
    R = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(OUT.glob("*.json"))]
    B, T = [r for r in R if "grades" in r], [r for r in R if "expect" in r]
    only = {(c["id"], k["id"]) for c in C["cases"] for k in c["checks"] if k.get("skill_only")}
    S = defaultdict(list)
    for r in B:
        for k, g in r["grades"].items():
            S[r["arm"], r["case"], k].append(g["pass"])
    print("| Request | Check | With the skill | Without |\n|---|---|---|---|")
    show = lambda v: f"{sum(v)} of {len(v)}" if v else "-"
    for c in C["cases"]:
        for k in c["checks"]:
            a, b = S["skill", c["id"], k["id"]], S["none", c["id"], k["id"]]
            print(f"| {c['id']} | {k['id']} | {show(a)} | {'n/a' if (c['id'], k['id']) in only else show(b)} |")
    for arm in ("skill", "none"):
        v = [x for (a, c, k), g in S.items() if a == arm and (c, k) not in only for x in g]
        w = [x for (a, c, k), g in S.items() if a == arm and (c, k) in only for x in g]
        n = [r for r in B if r["arm"] == arm]
        if n:
            print(f"{arm}: shared checks {show(v)}" + (f", skill-only checks {show(w)}" if arm == "skill" else "")
                  + f"; skill loaded in {sum('ai-valuation-screen' in r['skills'] for r in n)} of {len(n)}; mean {sum(r['seconds'] for r in n) / len(n):.0f}s, "
                  f"${sum(r['cost'] for r in n) / len(n):.2f} per answer")
    if T:
        print(f"triggers: {sum(t['got'] == t['expect'] for t in T)} of {len(T)}")
        for t in T:
            if t["got"] != t["expect"]:
                print(f"  expected {t['expect']}, got {t['got']}: {t['prompt']}")
    print(f"total cost ${sum(r.get('cost', 0) + r.get('judge_cost', 0) for r in R):.2f}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["behavior", "triggers", "report"])
    p.add_argument("--arm", choices=["skill", "none"], default="skill")
    p.add_argument("--runs", type=int, default=3)
    p.add_argument("--only", nargs="+", help="case ids to run")
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--data", help="folder with the input files and facts.txt")
    p.add_argument("--cases", default="cases.json", help="cases file in evals/ (default cases.json)")
    p.add_argument("--results", default="results", help="results folder in evals/ (default results)")
    p.add_argument("--classifier", help="path to the ai-disclosure-classifier skill folder")
    a = p.parse_args()
    C, OUT = json.loads((HERE / a.cases).read_text(encoding="utf-8")), HERE / a.results
    OUT.mkdir(exist_ok=True)
    with ThreadPoolExecutor(a.workers) as ex:
        if a.what == "behavior":
            if not a.data:
                p.error("behavior needs --data")
            list(ex.map(behave, [(a.arm, c, n, a.data) for n in range(1, a.runs + 1) for c in C["cases"]
                                 if not a.only or c["id"] in a.only]))
        if a.what == "triggers":
            if not a.classifier:
                p.error("triggers needs --classifier")
            list(ex.map(trigger, [(i, t, n, a.classifier) for n in range(1, a.runs + 1) for i, t in enumerate(C["triggers"])]))
    report()
