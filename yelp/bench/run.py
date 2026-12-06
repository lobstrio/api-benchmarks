"""Runs one job for every vendor (or those named), vendors in parallel, each one's pages in turn:
    python3 bench/run.py search [vendor ...]
    python3 bench/run.py get [vendor ...]        # the businesses of businesses.json
    python3 bench/run.py reviews [vendor ...]    # every review of reviews.json's business
Pages go on until the job's want is reached, the vendor has no next page, or a call fails. Each answer is kept in
raw/<vendor>/<job>/, and a line per call in results/calls.jsonl (no key, no answer)."""
import json, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from common import ROOT, items, save
from vendors import ALL

LOCK = threading.Lock()
REVIEW_KEYS = ("text", "comment", "review_text", "reviewText", "content", "snippet")


def log(row):
    with LOCK:
        (ROOT / "results").mkdir(exist_ok=True)
        with open(ROOT / "results" / "calls.jsonl", "a") as f:
            f.write(json.dumps(row) + "\n")
        print(json.dumps(row), flush=True)


def pages(vendor, job, target, fn, want, max_pages, key):
    prev, got = None, 0
    for n in range(max_pages):
        answer = fn(target, n, prev)
        if answer is None:
            break
        save(vendor, job, f"{key}-{n}", answer)
        count = len(items(answer.get("json"), REVIEW_KEYS if job == "reviews" else ("name", "title", "business_name",
                                                                                     "businessName", "alias")))
        got += count
        log({"vendor": vendor, "job": job, "target": key, "page": n, "status": answer["status"],
             "seconds": answer["seconds"], "bytes": answer["bytes"], "items": count, "error": answer.get("text")
             if answer["status"] != 200 else None})
        if answer["status"] != 200 or count == 0 or got >= want:
            break
        prev = answer


def run(vendor, job):
    c = ALL[vendor]
    if job == "search":
        if not hasattr(c, "search"):
            return
        s = json.loads((ROOT / "inputs.json").read_text())["search"]
        pages(vendor, "search", s, c.search, s["want"], s["max_pages"], "pizza-brooklyn")
    elif job == "get":
        if not hasattr(c, "get"):
            return
        # Unwrangle: its first 5 businesses only, its free credits (100, at 10 a business) allowing no more.
        # Bright Data: stopped after 4, each answering "Block was detected" (detect_block) after 4 to 14 minutes.
        cap = {"unwrangle": 5, "brightdata": 4}.get(vendor, 20)
        for b in json.loads((ROOT / "businesses.json").read_text())[:cap]:
            a = c.get(b)
            save(vendor, "get", b["alias"], a)
            log({"vendor": vendor, "job": "get", "target": b["alias"], "page": 0, "status": a["status"],
                 "seconds": a["seconds"], "bytes": a["bytes"], "items": 1 if a["status"] == 200 else 0,
                 "error": a.get("text") if a["status"] != 200 else None})
    elif job == "reviews":
        if not hasattr(c, "reviews"):
            return
        b = json.loads((ROOT / "reviews.json").read_text())
        pages(vendor, "reviews", b, c.reviews, b["want"], b["max_pages"], b["alias"])


if __name__ == "__main__":
    job, names = sys.argv[1], sys.argv[2:] or list(ALL)
    t0 = time.time()
    with ThreadPoolExecutor(len(names)) as pool:
        list(pool.map(lambda v: run(v, job), names))
    print(f"done in {time.time() - t0:.0f}s")
