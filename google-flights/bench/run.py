"""Runs one job for every API (or those named), one call at a time:
    python3 bench/run.py A [api ...]   # one way, JFK to LAX: the search's first call
    python3 bench/run.py B [api ...]   # one way, JFK to LHR: the search's first call
    python3 bench/run.py C [api ...]   # round trip, JFK to LAX: the search, the first departing itinerary's return
                                       # flights, the first return's booking options
Each call is one attempt. Run again, a step that failed is attempted once more (never a third time), the steps before
it reused. Each answer is kept in raw/<api>/<job>/<step>-<attempt>.json, a line per call in results/calls.jsonl (no
key, no answer)."""
import json, sys, time
from common import ROOT, RAW, save
from vendors import ALL, INPUTS
import parse

STEPS = {"A": ["search"], "B": ["search"], "C": ["search", "returns", "booking"]}


def ok(api, a):
    """A call that answered with data: a 2xx answer, no error in its body, and for Apify a run that succeeded."""
    if a.get("status") not in (200, 201):
        return False
    j = a.get("json")
    if isinstance(j, dict) and (j.get("error") or j.get("status") is False or j.get("success") is False):
        return False
    if a.get("run") and a["run"].get("status") != "SUCCEEDED":
        return False
    if isinstance(j, list) and j and all(isinstance(r, dict) and r.get("error") for r in j):  # Bright Data error records
        return False
    return True


def attempts(api, job, step):
    return sorted((RAW / api / job).glob(f"{step}-*.json"), key=lambda p: p.name)


def log(row):
    row["at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    (ROOT / "results").mkdir(exist_ok=True)
    with open(ROOT / "results" / "calls.jsonl", "a") as f:
        f.write(json.dumps(row) + "\n")
    print(json.dumps(row), flush=True)


def run(api, job):
    v = ALL[api]
    prev = None
    for step in STEPS[job]:
        done = attempts(api, job, step)
        last = json.loads(done[-1].read_text()) if done else None
        if last is not None and ok(api, last):
            prev = last
            continue
        m = getattr(v, step)
        if isinstance(m, str):  # not offered, or in the search's own call
            log({"api": api, "job": job, "step": step, "status": m})
            continue
        if len(done) >= 2:
            print(f"{api} {job} {step}: two attempts already, no third", flush=True)
            return
        a = m(INPUTS["jobs"][job]) if step == "search" else m(prev)
        save(api, job, f"{step}-{len(done) + 1}", a)
        good = ok(api, a)
        row = {"api": api, "job": job, "step": step, "attempt": len(done) + 1, "status": a.get("status"),
               "seconds": a.get("seconds"), "bytes": a.get("bytes"),
               "error": None if good else (a.get("text") or json.dumps(a.get("json")))[:300]}
        if not good and a.get("status") == 200:
            row["status"] = "200, no data"
        if a.get("run"):
            row["apify"] = {k: a["run"].get(k) for k in ("status", "usageTotalUsd", "chargedEventCounts")}
        if a.get("snapshot_id") or a.get("polls"):
            row["brightdata"] = {"snapshot_id": a.get("snapshot_id"), "polls": a.get("polls")}
        if good:
            row["itineraries" if step != "booking" else "options"] = len(
                parse.itineraries(api, a["json"]) if step != "booking" else parse.options(api, a["json"]))
        log(row)
        if not good:
            return
        prev = a


if __name__ == "__main__":
    job, apis = sys.argv[1], sys.argv[2:] or list(ALL)
    for api in apis:
        run(api, job)
