"""Counts again, from the kept answers, the records and the error code of each line of results/calls.jsonl, with the
final parse.py and run.py (the lines are written as each call answers, some before parse.py knew every API's
fields). Times, statuses and bills are not touched.
    python3 bench/recount.py"""
import json
from common import ROOT, RAW, INPUTS
from parse import records
from run import ok, error_code

p = ROOT / "results" / "calls.jsonl"
rows = [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
for r in rows:
    if not r.get("attempt") or r.get("part"):
        continue
    f = RAW / r["api"] / r["job"] / f"{r['item']}-{r['attempt']}.json"
    if r["api"] == "apify" and r["job"] == "1" and r["status"] is None:
        f = RAW / "apify" / "1-timeout" / f"{r['item']}-1.json"
    if not f.exists():
        continue
    a = json.loads(f.read_text())
    good = ok(r["api"], a)
    r["records"] = len(records(r["api"], r["job"], a["json"])) if good else 0
    r["error"] = None if good else error_code(r["api"], a)
p.write_text("".join(json.dumps(r) + "\n" for r in rows))
print(f"{len(rows)} lines")
