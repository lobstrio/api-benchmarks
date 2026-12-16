"""Runs one job for every API (or those named), APIs in parallel, each one's calls in turn:
    python3 bench/run.py search [api ...]      # "gta 6": 3 pages in a row (one call of 25 posts where an API
                                               # takes a number of posts, not pages)
    python3 bench/run.py comments [api ...]    # the post of inputs.json, every comment: each cursor followed to the end
    python3 bench/run.py subreddit [api ...]   # r/webscraping's newest posts: pages until 25 posts came
One attempt per call, no retry. Each answer is kept in raw/<api>/<job>/, and a line per call in results/calls.jsonl
(no key, no answer)."""
import json, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from common import ROOT, save
from vendors import ALL, INPUTS, cursors
from parse import items

LOCK = threading.Lock()
LIMIT = {"search": 3, "comments": 80, "subreddit": 3}   # calls at most, per API and job
PACE = {"rapidapi": 1.2}   # seconds between calls, where a plan says how many a second (reddit3 Basic: 1)


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def log(row):
    with LOCK:
        (ROOT / "results").mkdir(exist_ok=True)
        with open(ROOT / "results" / "calls.jsonl", "a") as f:
            f.write(json.dumps(row) + "\n")
        print(json.dumps(row), flush=True)


def run(api, job):
    first = getattr(ALL[api], job)(INPUTS["post"] if job == "comments" else INPUTS["search" if job == "search" else "subreddit"])
    if first is None:
        return
    queue, n, seen = [first], 0, set()
    while queue and n < LIMIT[job]:
        if n and api in PACE:
            time.sleep(PACE[api])
        a = queue.pop(0) if not callable(queue[0]) else queue.pop(0)()
        n += 1
        save(api, job, f"call-{n:02d}", a)
        got = items(api, job, a)
        new = {i for i in got if i not in seen}
        seen |= new
        ok = a["status"] in (200, 201)
        log({"api": api, "job": job, "call": n, "status": a["status"], "seconds": a["seconds"], "bytes": a["bytes"],
             "items": len(got), "new": len(new), "total": len(seen),
             "error": None if ok else (a.get("text") or json.dumps(a.get("json")))[:300], "at": now()})
        if job == "subreddit" and len(seen) >= 25:
            break
        queue += cursors(api, job, a)


if __name__ == "__main__":
    job = sys.argv[1]
    apis = sys.argv[2:] or list(ALL)
    with ThreadPoolExecutor(len(apis)) as ex:
        list(ex.map(lambda api: run(api, job), apis))
