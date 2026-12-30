"""Runs one job for the APIs named, one call at a time:
    python3 bench/run.py 1 api [api ...]   # search "data analyst" in "New York, NY", United States, page 1
    python3 bench/run.py 2 api [api ...]   # page 2 of the same search, the way each API pages
    python3 bench/run.py 3 api [api ...]   # one job's details (inputs.json: job_key)
    python3 bench/run.py 4 api [api ...]   # one company, its page or its reviews (inputs.json: company)
APIs: lobstr serpapi hasdata brightdata apify_valig apify_misceres.
Each call is one attempt. Run again, a job that failed is attempted once more (never a third time), a job that
answered is not called again. A job an API does not offer is logged "not offered", never called. lobstr.io's jobs are
logged "pending" and not called while their operation is not in its catalog. Each answer is kept in
raw/<api>/<job>/<item>-<attempt>.json, a line per call in results/calls.jsonl (no key, no answer)."""
import json, sys, time
from common import ROOT, RAW, INPUTS, save, call
from vendors import ALL, NOT_OFFERED, PENDING, lobstr
from parse import records

JOBS = INPUTS["jobs"]
METHOD = {"1": "search", "2": "page2", "3": "job", "4": "company"}
# The rate a call is billed at on the accounts used here (Bright Data: pay as you go), for results/calls.jsonl.
BRIGHTDATA_PAYG = 0.0015


def ok(api, a):
    """A call that answered with data."""
    if a is None or a.get("status") not in (200, 201):
        return False
    j = a.get("json")
    if not isinstance(j, (dict, list)) or not j:
        return False
    if isinstance(j, dict) and (j.get("error") or j.get("status") is False or j.get("success") is False):
        return False
    if api == "lobstr" and j.get("status") not in (None, "succeeded"):
        return False
    if api == "serpapi" and (j.get("search_metadata") or {}).get("status") != "Success":
        return False
    if a.get("run") and a["run"].get("status") != "SUCCEEDED":
        return False
    if isinstance(j, list) and j and all(isinstance(r, dict) and (r.get("error") or r.get("errorCode")) for r in j):
        return False
    return True


def item(job):
    return JOBS[job]["item"]


def billed(api, a, n):
    """What the call was billed, in the API's own unit (a failed call is free on every API here, except Bright Data
    records that fail on a wrong input)."""
    j = a.get("json")
    if api == "brightdata" and isinstance(j, list):  # error rows apart: billed only when the input was wrong (its FAQ)
        good = [r for r in j if isinstance(r, dict) and not r.get("error")]
        errs = [r.get("error_code") for r in j if isinstance(r, dict) and r.get("error")]
        return {"records": len(good), "usd": round(len(good) * BRIGHTDATA_PAYG, 5), "error_records": len(errs),
                "error_codes": sorted(set(e for e in errs if e))}
    if not ok(api, a):
        return None
    if api == "lobstr":
        return {"credits": (j.get("cost") or {}).get("credits")}
    if api == "serpapi":
        return {"searches": 1}
    if api == "hasdata":
        return {"credits": 10}
    if api.startswith("apify"):
        return {"events": (a.get("run") or {}).get("chargedEventCounts"), "usd": (a.get("run") or {}).get("usageTotalUsd")}


def attempts(api, job, key):
    return sorted((RAW / api / job).glob(f"{key}-*.json"), key=lambda p: p.name)


def last_good(api, job):
    """The API's last answer to a job when it answered with data, else None."""
    if not item(job):
        return None
    done = attempts(api, job, item(job))
    a = json.loads(done[-1].read_text()) if done else None
    return a if a is not None and ok(api, a) and records(api, job, a["json"]) else None


def log(row):
    row["at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    (ROOT / "results").mkdir(exist_ok=True)
    with open(ROOT / "results" / "calls.jsonl", "a") as f:
        f.write(json.dumps(row) + "\n")
    print(json.dumps(row), flush=True)


def in_catalog(job):
    """lobstr.io's operation for a job, when its catalog has one."""
    for op in lobstr.CATALOG[job]:
        if call("GET", f"https://api.lobstr.io/v2/catalog/{lobstr.SOURCE}/{op}")["status"] == 200:
            return op
    return None


def run(api, job):
    m = getattr(ALL[api], METHOD[job])
    if isinstance(m, str):
        log({"api": api, "job": job, "status": m})
        return
    if api == "lobstr" and not in_catalog(job):
        log({"api": api, "job": job, "status": PENDING,
             "error": f"{lobstr.SOURCE}/{' or '.join(lobstr.CATALOG[job])} not in the catalog"})
        return
    j = JOBS[job]
    key = j["item"]
    if not key:
        sys.exit(f"job {job}: no item in inputs.json yet (pick it from job 1's answers)")
    done = attempts(api, job, key)
    last = json.loads(done[-1].read_text()) if done else None
    if last is not None and ok(api, last) and records(api, job, last["json"]):
        print(f"{api} {job} {key}: answered already", flush=True)
        return
    if len(done) >= 2:
        print(f"{api} {job} {key}: two attempts already, no third", flush=True)
        return
    try:
        if job == "2":
            prev = last_good(api, "1")
            a = m(j, prev)
        else:
            a = m(j)
    except KeyError as e:  # a key this API needs is not in .env
        a = {"status": None, "seconds": 0, "bytes": 0, "json": None, "text": f"missing key in .env: {e}"}
    save(api, job, f"{key}-{len(done) + 1}", a)
    recs = records(api, job, a["json"]) if ok(api, a) else []
    good = bool(recs)
    row = {"api": api, "job": job, "item": key, "attempt": len(done) + 1, "status": a.get("status"),
           "seconds": a.get("seconds"), "bytes": a.get("bytes"), "records": len(recs), "billed": billed(api, a, len(recs)),
           "error": None if good else (a.get("text") or json.dumps(a.get("json")))[:300]}
    if not good and a.get("status") in (200, 201):
        row["status"] = f"{a.get('status')}, no data"
    if a.get("run"):
        row["apify"] = {k: a["run"].get(k) for k in ("id", "status", "usageTotalUsd", "chargedEventCounts")}
    if a.get("snapshot"):
        row["snapshot"] = a["snapshot"]
    log(row)


if __name__ == "__main__":
    job, apis = sys.argv[1], sys.argv[2:]
    if job not in JOBS or not apis:
        sys.exit(__doc__)
    for api in apis:
        run(api, job)
