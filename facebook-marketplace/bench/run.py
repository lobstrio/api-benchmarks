"""Runs one job for every API (or those named), APIs in parallel, each one's calls in turn:
    python3 bench/run.py search [api ...]   # "honda civic" in New York, the first page
    python3 bench/run.py get [api ...]      # the listings of listings.json, each whole
    python3 bench/run.py pages [api ...]    # the same search, three pages in a row (the APIs that page)
    python3 bench/run.py seller [api ...]   # the seller of each of those listings, by the id the API's own listing gave
One attempt per call, no retry. Each answer is kept in raw/<api>/<job>/, and a line per call in results/calls.jsonl
(no key, no answer)."""
import json, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from common import ROOT, RAW, save, listings
from vendors import ALL, INPUTS, PAGED, following

LOCK = threading.Lock()
SELLERS = ("lobstr", "socialapis")  # the APIs with a seller call


def log(row):
    with LOCK:
        (ROOT / "results").mkdir(exist_ok=True)
        with open(ROOT / "results" / "calls.jsonl", "a") as f:
            f.write(json.dumps(row) + "\n")
        print(json.dumps(row), flush=True)


def line(api, job, target, n, a, count):
    ok = a["status"] in (200, 201)
    return {"api": api, "job": job, "target": target, "call": n, "status": a["status"], "seconds": a["seconds"],
            "bytes": a["bytes"], "items": count, "error": None if ok else (a.get("text") or json.dumps(a.get("json"))[:300]),
            "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


def record(api, job, target, out, count=lambda a: None):
    answers = out["calls"] if "calls" in out else [out]
    for n, a in enumerate(answers):
        save(api, job, f"{target}-{n}", a)
        log(line(api, job, target, n, a, count(a)))


def run(api, job):
    c = ALL[api]
    if job == "search":
        record(api, "search", "query", c.search(INPUTS["search"]), lambda a: len(listings(a.get("json"))))
        return
    if job == "pages":  # three pages in a row, each from the cursor of the one before
        if api not in PAGED:
            return
        a = c.search(INPUTS["search"])
        for n in range(3):
            save(api, "pages", f"page-{n + 1}", a)
            log(line(api, "pages", f"page-{n + 1}", 0, a, len(listings(a.get("json")))))
            if n == 2 or a["status"] not in (200, 201):
                return
            a = following(api, INPUTS["search"], a)
            if not a:
                log({"api": api, "job": "pages", "target": f"page-{n + 2}", "call": 0, "status": None, "seconds": 0,
                     "bytes": 0, "items": None, "error": "no next page in the previous answer",
                     "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
                return
        return
    ids = [x["id"] for x in json.loads((ROOT / "listings.json").read_text())]
    only = [a for a in sys.argv[3:] if a.isdigit()]  # listing ids given after the API: only those
    for i in (only or ids):
        if job == "get":
            out = c.get(i)
        else:
            if api not in SELLERS:
                return
            import sellers  # reads each API's own listing answers, written by the get job
            x = None
            for n in (0, 1):  # a second read of the listing, when the first one's page held no seller
                f = RAW / api / "get" / f"{i}-{n}.json"
                x = x or (sellers.seller_id(api, json.loads(f.read_text())) if f.exists() else None)
            out = c.seller(x) if x else None
            if out is None:
                log({"api": api, "job": job, "target": i, "call": 0, "status": None, "seconds": 0, "bytes": 0,
                     "items": None, "error": "no seller id in this API's own listing", "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
                continue
        if out is None:
            return
        record(api, job, i, out)


if __name__ == "__main__":
    job, names = sys.argv[1], [a for a in sys.argv[2:] if not a.isdigit()] or list(ALL)
    t0 = time.time()
    with ThreadPoolExecutor(len(names)) as pool:
        list(pool.map(lambda a: run(a, job), names))
    print(f"done in {time.time() - t0:.0f}s")
