"""Runs one job for every vendor (or those named), vendors in parallel, each one's pages in turn:
    python3 bench/run.py search [vendor ...]   # Austin, TX, homes for sale, until the first 80 homes
    python3 bench/run.py get [vendor ...]      # the 20 homes of homes.json, each whole
    python3 bench/run.py sold [vendor ...]     # Miami, FL, recently sold, the first page
Pages go on until the job's want is reached, the vendor has no next page, or a call fails. One attempt per call, no
retry. Each answer is kept in raw/<vendor>/<job>/, and a line per call in results/calls.jsonl (no key, no answer)."""
import json, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from common import ROOT, homes, save
from vendors import ALL

LOCK = threading.Lock()


def log(row):
    with LOCK:
        (ROOT / "results").mkdir(exist_ok=True)
        with open(ROOT / "results" / "calls.jsonl", "a") as f:
            f.write(json.dumps(row) + "\n")
        print(json.dumps(row), flush=True)


def line(vendor, job, key, n, a, count):
    return {"vendor": vendor, "job": job, "target": key, "page": n, "status": a["status"], "seconds": a["seconds"],
            "bytes": a["bytes"], "items": count, "error": (a.get("text") or json.dumps(a.get("json"))[:300])
            if a["status"] not in (200, 201) else None, "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


def run(vendor, job):
    c = ALL[vendor]
    inputs = json.loads((ROOT / "inputs.json").read_text())
    if job == "search":
        s, prev, got = inputs["search"], None, 0
        for n in range(s["max_pages"]):
            a = c.search(s, n, prev)
            if a is None:
                break
            save(vendor, "search", f"austin-{n}", a)
            count = len(homes(a.get("json")))
            got += count
            log(line(vendor, "search", "austin", n, a, count))
            if a["status"] not in (200, 201) or count == 0 or got >= s["want"]:
                break
            prev = a
    elif job == "get":
        for h in json.loads((ROOT / "homes.json").read_text()):
            a = c.get(h)
            save(vendor, "get", h["zpid"], a)
            log(line(vendor, "get", h["zpid"], 0, a, 1 if a["status"] in (200, 201) else 0))
    elif job == "sold":
        a = c.sold(inputs["sold"])
        save(vendor, "sold", "miami-0", a)
        log(line(vendor, "sold", "miami", 0, a, len(homes(a.get("json")))))


if __name__ == "__main__":
    job, names = sys.argv[1], sys.argv[2:] or list(ALL)
    t0 = time.time()
    with ThreadPoolExecutor(len(names)) as pool:
        list(pool.map(lambda v: run(v, job), names))
    print(f"done in {time.time() - t0:.0f}s")
