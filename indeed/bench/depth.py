"""How far one lobstr.io search goes: job 1's search, followed by its `next` until there is none (80 pages at most),
counting the jobs and the distinct job keys. Answers in raw/lobstr/depth/ (not committed), the count in
results/depth.json.

    python3 bench/depth.py
"""
import datetime, json, os, sys, time

sys.path.insert(0, os.path.dirname(__file__))
from vendors import lobstr  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = json.load(open(os.path.join(HERE, "inputs.json")))["jobs"]["1"]
MAX_PAGES = 80


def main():
    os.makedirs(os.path.join(HERE, "raw", "lobstr", "depth"), exist_ok=True)
    started = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    a = lobstr._run("jobs/search", {"query": J["keywords"], "location": J["location"], "country": J["country"]})
    pages, jobs, keys, seconds, failed = 0, 0, set(), 0.0, []
    while True:
        pages += 1
        j = a.get("json") or {}
        json.dump(j, open(os.path.join(HERE, "raw", "lobstr", "depth", f"page-{pages:03d}.json"), "w"))
        rs = j.get("results") or []
        jobs += len(rs)
        keys.update(r.get("id") for r in rs)
        seconds += a.get("seconds") or 0
        if a.get("status") != 200:
            failed.append({"page": pages, "status": a.get("status"), "error": (j.get("error") or {}).get("code")})
        print(pages, a.get("status"), len(rs), len(keys), j.get("has_more"), flush=True)
        nxt = j.get("next")
        if not nxt or pages >= MAX_PAGES:
            break
        time.sleep(0.5)
        a = lobstr._post(nxt)
    out = {"search": {"query": J["keywords"], "location": J["location"], "country": J["country"]},
           "started": started, "ended": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "pages": pages, "jobs": jobs, "distinct_jobs": len(keys), "last_has_more": j.get("has_more"),
           "stopped_at_max_pages": pages >= MAX_PAGES and bool(j.get("next")), "seconds": round(seconds, 1),
           "failed_pages": failed}
    json.dump(out, open(os.path.join(HERE, "results", "depth.json"), "w"), indent=1)
    print(json.dumps(out))


if __name__ == "__main__":
    main()
