"""Runs one job for every API (or those named), APIs in parallel, each one's calls in turn:
    python3 bench/run.py search [api ...]       # "how to make sourdough bread", the first page
    python3 bench/run.py get [api ...]          # the 20 videos of videos.json, each whole
    python3 bench/run.py transcript [api ...]   # the same 20 videos' transcripts
    python3 bench/run.py comments [api ...]     # the first page of comments of the first video
One attempt per call, no retry. Each answer is kept in raw/<api>/<job>/, and a line per call in results/calls.jsonl
(no key, no answer)."""
import json, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from common import ROOT, save, videos
from vendors import ALL

LOCK = threading.Lock()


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
    inputs = json.loads((ROOT / "inputs.json").read_text())
    if job == "search":
        record(api, "search", "query", c.search(inputs["search"]["query"]), lambda a: len(videos(a.get("json"))))
        return
    vids = [v["id"] for v in json.loads((ROOT / "videos.json").read_text())]
    if job == "comments":
        vids = vids[:1]
    for v in vids:
        out = getattr(c, job)(v)
        if out is None:
            return
        record(api, job, v, out)


if __name__ == "__main__":
    job, names = sys.argv[1], sys.argv[2:] or list(ALL)
    t0 = time.time()
    with ThreadPoolExecutor(len(names)) as pool:
        list(pool.map(lambda a: run(a, job), names))
    print(f"done in {time.time() - t0:.0f}s")
