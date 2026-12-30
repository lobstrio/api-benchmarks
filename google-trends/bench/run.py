"""Runs one job for the APIs named, one call at a time:
    python3 bench/run.py 1 api [api ...]   # interest over time, "coffee" and "tea", US, past 12 months
    python3 bench/run.py 2 api [api ...]   # interest by region, "coffee", US, past 12 months, by state
    python3 bench/run.py 3 api [api ...]   # related queries, "coffee", US, past 12 months, top and rising
    python3 bench/run.py 4 api [api ...]   # trending now, US, past 24 hours
Each call is one attempt. Run again, a job that failed is attempted once more (never a third time), a job that
answered is not called again. A job an API does not offer is logged "not offered", never called. lobstr.io's Explore
jobs (1 to 3) are logged "pending" and not called while their operation is not in its catalog. Each answer is kept in
raw/<api>/<job>/<item>-<attempt>.json, a line per call in results/calls.jsonl (no key, no answer)."""
import json, sys, time
from common import ROOT, RAW, INPUTS, save, call
from vendors import ALL, NOT_OFFERED, PENDING, lobstr
from parse import records

JOBS = INPUTS["jobs"]
METHOD = {"1": "timeline", "2": "regions", "3": "queries", "4": "trending"}


def ok(api, a):
    """A call that answered with data."""
    if a is None or a.get("status") not in (200, 201):
        return False
    j = a.get("json")
    if not isinstance(j, (dict, list)) or not j:
        return False
    if isinstance(j, dict) and (j.get("error") or j.get("status") is False or j.get("success") is False):
        return False
    if api == "lobstr" and j.get("status") != "succeeded":
        return False
    if api == "dataforseo":
        t = (j.get("tasks") or [{}])[0]
        if t.get("status_code") != 20000 or not t.get("result"):
            return False
    if api == "serpapi" and (j.get("search_metadata") or {}).get("status") != "Success":
        return False
    if a.get("run") and a["run"].get("status") != "SUCCEEDED":
        return False
    if isinstance(j, list) and j and all(isinstance(r, dict) and (r.get("error") or r.get("errorCode")) for r in j):
        return False
    return True


def billed(api, a):
    """What the call was billed, in the API's own unit (a failed call is free on every API here)."""
    if not ok(api, a):
        return None
    j = a["json"]
    if api == "lobstr":
        return {"credits": (j.get("cost") or {}).get("credits")}
    if api == "serpapi":
        return {"searches": 1}
    if api == "apify":
        return {"events": (a.get("run") or {}).get("chargedEventCounts"), "usd": (a.get("run") or {}).get("usageTotalUsd")}
    if api == "dataforseo":
        return {"usd": j.get("cost")}
    if api == "brightdata":
        return {"requests": 1}
    if api == "hasdata":
        return {"credits": 10}


def attempts(api, job, key):
    return sorted((RAW / api / job).glob(f"{key}-*.json"), key=lambda p: p.name)


def log(row):
    row["at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    (ROOT / "results").mkdir(exist_ok=True)
    with open(ROOT / "results" / "calls.jsonl", "a") as f:
        f.write(json.dumps(row) + "\n")
    print(json.dumps(row), flush=True)


def in_catalog(operation):
    r = call("GET", f"https://api.lobstr.io/v2/catalog/google_trends/{operation}")
    return r["status"] == 200


def run(api, job):
    m = getattr(ALL[api], METHOD[job])
    if isinstance(m, str):
        log({"api": api, "job": job, "status": m})
        return
    if api == "lobstr" and job != "4" and not in_catalog(lobstr.CATALOG[job]):
        log({"api": api, "job": job, "status": PENDING, "error": f"google_trends/{lobstr.CATALOG[job]} not in the catalog"})
        return
    j = JOBS[job]
    key = j["item"]
    done = attempts(api, job, key)
    last = json.loads(done[-1].read_text()) if done else None
    if last is not None and ok(api, last):
        print(f"{api} {job} {key}: answered already", flush=True)
        return
    if len(done) >= 2:
        print(f"{api} {job} {key}: two attempts already, no third", flush=True)
        return
    try:
        a = m(j)
    except KeyError as e:  # a key this API needs is not in .env
        a = {"status": None, "seconds": 0, "bytes": 0, "json": None, "text": f"missing key in .env: {e}"}
    save(api, job, f"{key}-{len(done) + 1}", a)
    good = ok(api, a)
    row = {"api": api, "job": job, "item": key, "attempt": len(done) + 1, "status": a.get("status"),
           "seconds": a.get("seconds"), "bytes": a.get("bytes"),
           "records": len(records(api, job, a["json"])) if good else 0, "billed": billed(api, a),
           "error": None if good else (a.get("text") or json.dumps(a.get("json")))[:300]}
    if not good and a.get("status") in (200, 201):
        row["status"] = f"{a.get('status')}, no data"
    if a.get("run"):
        row["apify"] = {k: a["run"].get(k) for k in ("id", "status", "usageTotalUsd", "chargedEventCounts")}
    log(row)


if __name__ == "__main__":
    job, apis = sys.argv[1], sys.argv[2:]
    if job not in JOBS or not apis:
        sys.exit(__doc__)
    for api in apis:
        run(api, job)
