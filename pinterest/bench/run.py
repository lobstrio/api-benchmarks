"""Runs one job for every API (or those named), APIs in parallel, each one's calls in turn:
    python3 bench/run.py search [api ...]   # "living room ideas", the first page
    python3 bench/run.py pages [api ...]    # the same search, three pages in a row (the APIs that page)
    python3 bench/run.py get [api ...]      # the pins of pins.json, each whole
    python3 bench/run.py less_ai            # lobstr.io, the same search with Pinterest's Less AI filter, three pages
One attempt per call, no retry. Each answer is kept in raw/<api>/<job>/, and a line per call in results/calls.jsonl
(no key, no answer)."""
import json, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from common import ROOT, save, pins
from vendors import ALL, INPUTS, PAGED, following

LOCK = threading.Lock()


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def log(row):
    with LOCK:
        (ROOT / "results").mkdir(exist_ok=True)
        with open(ROOT / "results" / "calls.jsonl", "a") as f:
            f.write(json.dumps(row) + "\n")
        print(json.dumps(row), flush=True)


def line(api, job, target, a, count):
    ok = a["status"] in (200, 201)
    return {"api": api, "job": job, "target": target, "status": a["status"], "seconds": a["seconds"], "bytes": a["bytes"],
            "items": count, "error": None if ok else (a.get("text") or json.dumps(a.get("json"))[:300]), "at": now()}


def run(api, job):
    c = ALL[api]
    q = INPUTS["search"]
    if job == "search":
        a = c.search(q)
        save(api, "search", "query", a)
        log(line(api, "search", "query", a, len(pins(a.get("json")))))
        return
    if job == "pages":  # three pages in a row, each from the cursor of the one before
        if api not in PAGED:
            return
        a = c.search(q)
        for n in range(3):
            save(api, "pages", f"page-{n + 1}", a)
            log(line(api, "pages", f"page-{n + 1}", a, len(pins(a.get("json")))))
            if n == 2 or a["status"] not in (200, 201):
                return
            a = following(api, q, a)
            if not a:
                log({"api": api, "job": "pages", "target": f"page-{n + 2}", "status": None, "seconds": 0, "bytes": 0,
                     "items": None, "error": "no next page in the previous answer", "at": now()})
                return
        return
    if job == "less_ai":
        if api != "lobstr":
            return
        a = c.search(q, less_ai=True)
        for n in range(3):
            save(api, "less_ai", f"page-{n + 1}", a)
            log(line(api, "less_ai", f"page-{n + 1}", a, len(pins(a.get("json")))))
            if n == 2 or a["status"] not in (200, 201):
                return
            a = following(api, q, a)
        return
    if job == "get":
        numbers = [x["pin"] for x in json.loads((ROOT / "pins.json").read_text())]
        only = [a for a in sys.argv[3:] if a.isdigit()]  # pin numbers given after the API: only those
        for n in (only or numbers):
            a = c.get(n)
            if a is None:
                return
            save(api, "get", n, a)
            log(line(api, "get", n, a, None))


if __name__ == "__main__":
    job = sys.argv[1]
    apis = [a for a in sys.argv[2:] if not a.isdigit()] or list(ALL)
    with ThreadPoolExecutor(len(apis)) as ex:
        for f in [ex.submit(run, a, job) for a in apis]:
            f.result()
