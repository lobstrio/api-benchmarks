"""Runs one job for every API (or those named), APIs in parallel:
    python3 bench/run.py first [api ...]      # the hotel's first page of reviews, newest first
    python3 bench/run.py every [api ...]      # every review of the hotel, page after page
    python3 bench/run.py activity [api ...]   # the activity's first page of reviews
One attempt per call, no retry. Each answer is kept in raw/<api>/<job>/<n>.json, and a line per call in
results/calls.jsonl (no key, no answer)."""
import json, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from common import ROOT, save
from vendors import ALL

LOCK = threading.Lock()


def log(row):
    row["at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with LOCK:
        (ROOT / "results").mkdir(exist_ok=True)
        with open(ROOT / "results" / "calls.jsonl", "a") as f:
            f.write(json.dumps(row) + "\n")
        print(json.dumps(row), flush=True)


def line(api, job, n, a):
    ok = a["status"] in (200, 201)
    row = {"api": api, "job": job, "n": n, "status": a["status"], "seconds": a["seconds"], "bytes": a["bytes"],
           "error": None if ok else (a.get("text") or json.dumps(a.get("json")))[:300]}
    if a.get("run"):
        row["apify"] = {k: a["run"].get(k) for k in ("status", "usageTotalUsd", "chargedEventCounts")}
    return row


def run(api, job):
    v = ALL[api]
    out = getattr(v, job)()
    if out is None:
        return log({"api": api, "job": job, "status": "no call"})
    if isinstance(out, dict):
        save(api, job, "1", out)
        return log(line(api, job, 1, out))
    t0 = time.perf_counter()  # a generator: one call after another, until the last page
    n = 0
    for n, a in enumerate(out, 1):
        save(api, job, str(n), a)
        log(line(api, job, n, a))
    log({"api": api, "job": job, "status": "done", "calls": n, "seconds": round(time.perf_counter() - t0, 3)})


if __name__ == "__main__":
    job, apis = sys.argv[1], sys.argv[2:] or list(ALL)
    with ThreadPoolExecutor(len(apis)) as ex:
        list(ex.map(lambda a: run(a, job), apis))
