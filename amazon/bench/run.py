"""Runs one job for every API (or those named), APIs in parallel, each one's calls in turn:
    python3 bench/run.py search [api ...]       # "wireless earbuds" on amazon.com, pages 1 to 3 (one call where an
                                                # API reads several pages in one)
    python3 bench/run.py product [api ...]      # the product of inputs.json on amazon.com
    python3 bench/run.py product_de [api ...]   # the same product on amazon.de
    python3 bench/run.py offers [api ...]       # its offers on amazon.com, page after page until none is new (or 20)
One attempt per call, no retry. Each answer is kept in raw/<api>/<job>/, and a line per call in results/calls.jsonl
(no key, no answer)."""
import json, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from common import ROOT, save
from vendors import ALL, INPUTS
from parse import asins, offers

LOCK = threading.Lock()
PACE = {"rapidapi": 1.2}


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def log(row):
    with LOCK:
        (ROOT / "results").mkdir(exist_ok=True)
        with open(ROOT / "results" / "calls.jsonl", "a") as f:
            f.write(json.dumps(row) + "\n")
        print(json.dumps(row), flush=True)


def record(api, job, n, a, items, new, total):
    ok = a["status"] in (200, 201)
    err = None if ok else (a.get("text") or json.dumps(a.get("json")))[:300]
    log({"api": api, "job": job, "call": n, "status": a["status"], "seconds": a["seconds"], "bytes": a["bytes"],
         "items": items, "new": new, "total": total, "error": err, "at": now()})


def run(api, job):
    v = ALL[api]
    if job in ("product", "product_de"):
        a = v.product(INPUTS[job], "de" if job == "product_de" else "com")
        save(api, job, "call-01", a)
        record(api, job, 1, a, None, None, None)
        return
    if job == "search":
        seen, prev = [], None
        for page in ([1] if getattr(v, "MULTI_PAGE", False) else [1, 2, 3]):
            if page > 1 and api in PACE:
                time.sleep(PACE[api])
            a = v.search(INPUTS["search"], page, prev) if api == "lobstr" and page > 1 else v.search(INPUTS["search"], page)
            prev = a
            save(api, job, f"call-{page:02d}", a)
            got, sponsored = asins(a)
            new = [x for x in got if x not in seen]
            seen += new
            record(api, job, page, a, len(got), len(new), len(seen))
        return
    total, pages, prev = 0, set(), None
    for page in range(1, 21):
        if page > 1 and api in PACE:
            time.sleep(PACE[api])
        a = v.offers(INPUTS["offers"], page, prev) if api == "lobstr" and prev is not None else v.offers(INPUTS["offers"], page)
        if a is None:
            break
        save(api, job, f"call-{page:02d}", a)
        got = offers(a)
        repeat = tuple(got) in pages      # the same offers as a page before: the API repeats its last page
        pages.add(tuple(got))
        n_new = 0 if repeat else len(got)
        total += n_new
        record(api, job, page, a, len(got), n_new, total)
        prev = a
        if getattr(v, "ONE_OFFERS_CALL", False) or not n_new or a["status"] not in (200, 201):
            break


if __name__ == "__main__":
    job = sys.argv[1]
    apis = sys.argv[2:] or list(ALL)
    with ThreadPoolExecutor(len(apis)) as ex:
        list(ex.map(lambda api: run(api, job), apis))
