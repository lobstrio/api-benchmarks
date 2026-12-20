"""Runs one job for every API (or those named), APIs in parallel, one call each:
    python3 bench/run.py search [api ...]    # "levis 501" on vinted.co.uk, the first page
    python3 bench/run.py item [api ...]      # the item of inputs.json, whole
    python3 bench/run.py reviews [api ...]   # the member of inputs.json, the first answer of their reviews
One attempt per call, no retry. Each answer is kept in raw/<api>/<job>.json, and a line per call in
results/calls.jsonl (no key, no answer)."""
import json, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from common import ROOT, save
from vendors import ALL, INPUTS

LOCK = threading.Lock()


def run(api, job):
    v = ALL[api]
    args = {"search": (INPUTS["search"],), "item": (INPUTS["item"], INPUTS["item_url"]), "reviews": (INPUTS["member"],)}[job]
    a = getattr(v, job)(*args)
    if a is None:
        row = {"api": api, "job": job, "status": "no call"}
    else:
        save(api, job, "1", a)
        ok = a["status"] in (200, 201)
        row = {"api": api, "job": job, "status": a["status"], "seconds": a["seconds"], "bytes": a["bytes"],
               "error": None if ok else (a.get("text") or json.dumps(a.get("json")))[:300]}
        if a.get("run"):
            row["apify"] = {k: a["run"].get(k) for k in ("status", "usageTotalUsd", "chargedEventCounts")}
    row["at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with LOCK:
        (ROOT / "results").mkdir(exist_ok=True)
        with open(ROOT / "results" / "calls.jsonl", "a") as f:
            f.write(json.dumps(row) + "\n")
        print(json.dumps(row), flush=True)


if __name__ == "__main__":
    job, apis = sys.argv[1], sys.argv[2:] or list(ALL)
    with ThreadPoolExecutor(len(apis)) as ex:
        list(ex.map(lambda a: run(a, job), apis))
