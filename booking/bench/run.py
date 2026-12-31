"""Runs one job for the APIs named, all at the same time (one thread per API), so that every API is asked the same
thing within the same seconds:
    python3 bench/run.py 1 api [api ...]   # stays in San Diego, 12 to 14 February 2027, 2 adults, 1 room, USD, page 1
    python3 bench/run.py 2 api [api ...]   # page 2 of the same search, the way each API pages
    python3 bench/run.py 3 api [api ...]   # DoubleTree by Hilton San Diego Del Mar whole, for the same dates
    python3 bench/run.py 4 api [api ...]   # that hotel's reviews, first page, newest first
APIs: lobstr apify brightdata serpapi hasdata stayapi searchapi.
Each call is one attempt. Run again, a job that failed is attempted once more (never a third time), a job that
answered is not called again. A job an API does not offer is logged "not offered", never called. Apify and Bright Data
runs are refused before they start when their cap would take the run past its budget. Each answer is kept in
raw/<api>/<job>/<item>-<attempt>.json (private), a line per call in results/calls.jsonl (no key, no answer)."""
import json, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from common import ROOT, RAW, INPUTS, save, call, env
from vendors import ALL, NOT_OFFERED, apify, brightdata
from parse import records

JOBS = INPUTS["jobs"]
METHOD = {"1": "search", "2": "page2", "3": "hotel", "4": "reviews"}
LOCK = threading.Lock()

# What the run may spend where it is paid (Sasha's OK, 31/12/2026): Apify from the free plan's credit, Bright Data
# billed on its pay-as-you-go account.
APIFY_BUDGET_USD = 0.45
BRIGHTDATA_BUDGET_USD = 1.60
BRIGHTDATA_PAYG = 0.0015  # $ a record, pay as you go

# Each API's unit on its best public plan (the lowest unit price it sells without a quote, paid monthly), read on
# 31 December 2026 (content-writer article-38 research/vendors.md).
BEST = {
    "lobstr": 500 / 1_000_000,       # Team, $500 a month for 1,000,000 credits; 1 credit a call
    "serpapi": 106_050 / 54_000_000,  # Cloud 54M, $106,050 a month for 54,000,000 searches; 1 search a call
    "hasdata": 10 * 1_660 / 20_000_000,  # $1,660 a month for 20,000,000 credits; 10 credits a request
    "searchapi": 5_000 / 5_000_000,  # $5,000 a month for 5,000,000 searches; 1 search a call
    "stayapi": 450 / 100_000,        # Scale, $450 a month (promotion, $900 listed) for 100,000 requests; 1 a request
    "brightdata": 499 / 384_000,     # Scale, $499 a month for 384,000 records; 1 record a hotel or a review
}
# Apify, Business plan (GOLD prices of each actor's pay-per-event pricing).
APIFY_GOLD = {"place-scraped": 0.002, "additional-details-scraped": 0.001, "review-scraped": 0.0009,
              "apify-actor-start": 0.00005}


def ok(api, a):
    """A call that answered with data."""
    if a is None or a.get("status") not in (200, 201):
        return False
    j = a.get("json")
    if not isinstance(j, (dict, list)) or not j:
        return False
    if a.get("steps") and any(s.get("status") != 200 for s in a["steps"]):
        return False
    if isinstance(j, dict) and (j.get("error") or j.get("success") is False):
        return False
    if api == "lobstr" and any(x.get("status") != "succeeded"
                               for x in (j.values() if a.get("steps") else [j]) if isinstance(x, dict)):
        return False
    if api in ("serpapi", "searchapi") and (j.get("search_metadata") or {}).get("status") not in ("Success", "success"):
        return False
    if api == "stayapi" and any(isinstance(v, dict) and v.get("success") is False for v in j.values()):
        return False
    if a.get("run") and a["run"].get("status") != "SUCCEEDED":
        return False
    if isinstance(j, list) and all(isinstance(r, dict) and (r.get("error") or r.get("error_code")) for r in j):
        return False
    return True


def error_code(api, a):
    """The API's own error code or message for a call that did not answer with data."""
    j = a.get("json")
    if isinstance(j, list):
        codes = sorted({str(r.get("error_code")) for r in j if isinstance(r, dict) and r.get("error_code")})
        return ", ".join(codes) or None
    if isinstance(j, dict):
        if api == "stayapi":
            for name, v in j.items():
                if isinstance(v, dict) and (v.get("error_code") or v.get("detail")):
                    return f"{name}: {v.get('error_code') or v.get('detail')}"
        e = j.get("error")
        if isinstance(e, dict):
            return e.get("code") or e.get("message")
        if e:
            return str(e)[:200]
        if j.get("error_code"):
            return j["error_code"]
        if isinstance(j.get("errors"), list) and j["errors"]:  # HasData's validation errors
            e0 = j["errors"][0]
            return f"{e0.get('field')}: {e0.get('message')}" if isinstance(e0, dict) else str(e0)[:200]
        if api == "lobstr" and j.get("status") not in (None, "succeeded"):
            return j.get("status")
    if a.get("run") and a["run"].get("status") != "SUCCEEDED":
        return f"{a['run'].get('status')}: {a['run'].get('statusMessage')}"
    return (a.get("text") or "")[:200] or None


def apify_best_usd(events):
    return round(sum(APIFY_GOLD.get(k, 0) * v for k, v in (events or {}).items()), 6)


def billed(api, a):
    """What the call was billed, in the API's own unit, and the same at its best public plan."""
    j = a.get("json")
    if api == "brightdata" and isinstance(j, list):  # error rows apart: billed only when the input was wrong (its FAQ)
        good = [r for r in j if isinstance(r, dict) and not r.get("error") and not r.get("error_code")]
        errs = [r for r in j if isinstance(r, dict) and (r.get("error") or r.get("error_code"))]
        return {"records": len(good), "error_records": len(errs), "usd_payg": round(len(good) * BRIGHTDATA_PAYG, 5),
                "usd_best": round(len(good) * BEST["brightdata"], 5)}
    if api == "apify":
        run = a.get("run") or {}
        if not run:
            return None
        return {"events": run.get("chargedEventCounts"), "usd_free_tier": run.get("usageTotalUsd"),
                "usd_best": apify_best_usd(run.get("chargedEventCounts"))}
    if api == "stayapi":  # 1 credit a request; a failed request is not counted here (its usage route says after)
        n = sum(1 for s in a.get("steps") or [] if s.get("status") == 200)
        return {"requests": n, "usd_best": round(n * BEST["stayapi"], 5)}
    if not ok(api, a):
        return None
    if api == "lobstr":  # job 3 is two calls since 31/12 (hotels/get, rooms/list): their costs added
        c = sum(((x.get("cost") or {}).get("credits") or 0) for x in (j.values() if a.get("steps") else [j])
                if isinstance(x, dict))
        return {"credits": c, "usd_best": round((c or 0) * BEST["lobstr"], 6)}
    if api == "serpapi":
        return {"searches": 1, "usd_best": round(BEST["serpapi"], 6)}
    if api == "searchapi":
        return {"searches": 1, "usd_best": round(BEST["searchapi"], 6)}
    if api == "hasdata":
        return {"credits": 10, "usd_best": round(BEST["hasdata"], 6)}
    return None


def attempts(api, job):
    return sorted((RAW / api / job).glob(f"{JOBS[job]['item']}-*.json"), key=lambda p: p.name)


def last_good(api, job):
    """The API's last answer to a job when it answered with data, else None."""
    done = attempts(api, job)
    a = json.loads(done[-1].read_text()) if done else None
    return a if a is not None and ok(api, a) else None


def log(row):
    row["at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    with LOCK:
        (ROOT / "results").mkdir(exist_ok=True)
        with open(ROOT / "results" / "calls.jsonl", "a") as f:
            f.write(json.dumps(row) + "\n")
        print(json.dumps(row), flush=True)


def spent(api):
    """What the paid APIs' runs have charged so far, from their kept answers."""
    usd = 0.0
    for p in (RAW / api).glob("*/*.json"):
        a = json.loads(p.read_text())
        if api == "apify":
            usd += (a.get("run") or {}).get("usageTotalUsd") or 0
        elif api == "brightdata" and isinstance(a.get("json"), list):
            usd += len(a["json"]) * BRIGHTDATA_PAYG  # error rows counted too, the worst case
    return usd


def budget_refusal(api, job):
    if api == "apify":
        cap = apify.CAP[job]
        before = next((r for r in json.loads((RAW / "balances.json").read_text()) if r["label"] == "before"), None) \
            if (RAW / "balances.json").exists() else None
        now = ((call("GET", "https://api.apify.com/v2/users/me/limits", params={"token": env()["APIFY_TOKEN"]})["json"]
                or {}).get("data") or {}).get("current", {}).get("monthlyUsageUsd")
        used = max(spent(api), (now - before["apify"]["month_usage_usd"]) if before and now is not None else 0)
        if used + cap > APIFY_BUDGET_USD:
            return f"Apify: ${used:.4f} used + this run's cap ${cap} would pass the ${APIFY_BUDGET_USD} budget"
    if api == "brightdata":
        cap = brightdata.CAP[job] * BRIGHTDATA_PAYG
        used = spent(api)
        if used + cap > BRIGHTDATA_BUDGET_USD:
            return f"Bright Data: ${used:.4f} used + this run's {brightdata.CAP[job]} records would pass the budget"
    return None


def run(api, job):
    m = getattr(ALL[api], METHOD[job])
    if isinstance(m, str):
        log({"api": api, "job": job, "status": m})
        return
    item = JOBS[job]["item"]
    done = attempts(api, job)
    last = json.loads(done[-1].read_text()) if done else None
    if last is not None and ok(api, last):
        print(f"{api} {job} {item}: answered already", flush=True)
        return
    if len(done) >= 2:
        print(f"{api} {job} {item}: two attempts already, no third", flush=True)
        return
    refusal = budget_refusal(api, job)
    if refusal:
        log({"api": api, "job": job, "item": item, "status": "not run", "error": refusal})
        return
    try:
        if job == "2":
            a = m(INPUTS, last_good(api, "1"))
        else:
            a = m(INPUTS)
    except KeyError as e:  # a key this API needs is not in .env
        a = {"status": None, "seconds": 0, "bytes": 0, "json": None, "text": f"missing key in .env: {e}"}
    save(api, job, f"{item}-{len(done) + 1}", a)
    good = ok(api, a)
    recs = records(api, job, a["json"]) if good else []
    row = {"api": api, "job": job, "item": item, "attempt": len(done) + 1, "status": a.get("status"),
           "seconds": a.get("seconds"), "bytes": a.get("bytes"), "records": len(recs), "billed": billed(api, a),
           "error": None if good else error_code(api, a)}
    if not good and a.get("status") in (200, 201):
        row["status"] = f"{a.get('status')}, no data"
    if a.get("steps"):
        row["steps"] = a["steps"]
    if a.get("run"):
        row["apify"] = {k: a["run"].get(k) for k in ("id", "status", "usageTotalUsd", "chargedEventCounts")}
    if a.get("snapshot"):
        row["snapshot"] = {"id": a["snapshot"]["id"], "cancelled": a["snapshot"].get("cancelled"),
                           **{k: (a["snapshot"].get("progress") or {}).get(k)
                              for k in ("status", "records", "errors", "error_codes", "collection_duration")}}
    log(row)


if __name__ == "__main__":
    job, apis = sys.argv[1], sys.argv[2:]
    if job not in JOBS or not apis or any(a not in ALL for a in apis):
        sys.exit(__doc__)
    with ThreadPoolExecutor(len(apis)) as ex:
        list(ex.map(lambda a: run(a, job), apis))
