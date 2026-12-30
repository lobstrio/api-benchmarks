"""One class per API, each called as its own documentation says (read on 30 December 2026), default settings unless the
job needs a parameter. Jobs (inputs.json), one call each:
- 1, search(j): "data analyst" in "New York, NY", United States, no filter, page 1;
- 2, page2(j, prev): page 2 of the same search, the way the API pages (a cursor, a next-page token, or a row limit
  that covers two pages); prev is the API's own answer to job 1;
- 3, job(j): one job's details, the same job key for every API (or its Indeed address, where the API takes one);
- 4, company(j): one company, its page or its reviews, the same company for every API.
A job an API does not offer is NOT_OFFERED and is not attempted. lobstr.io's jobs are PENDING until its Indeed
operations are in its catalog (run.py checks it before any call)."""
import time
from common import call, env

NOT_OFFERED = "not offered"
PENDING = "pending"


def _j(a):
    j = a.get("json") if isinstance(a, dict) else None
    return j if isinstance(j, (dict, list)) else {}


def viewjob(key):
    """A job's address on Indeed, the form every API here takes."""
    return f"https://www.indeed.com/viewjob?jk={key}"


def _failed(text, t0=None):
    return {"status": None, "seconds": round(time.perf_counter() - t0, 3) if t0 else 0, "bytes": 0, "json": None,
            "text": text}


# lobstr.io: POST https://api.lobstr.io/v2/run (source, operation, options). Its Indeed operations are built today
# (30 December 2026) and are not in its catalog yet: the names and options below follow its LinkedIn jobs operations
# (keywords, location; an answer's `next` is the whole call for the following page, sent as it is) and are checked
# against each contract (https://api.lobstr.io/v2/catalog/indeed/<operation>) before the first call.
class lobstr:
    SOURCE = "indeed"
    CATALOG = {"1": ["jobs/search"], "2": ["jobs/search"], "3": ["jobs/get"],
               "4": ["companies/get", "reviews/list", "companies/reviews"]}

    def _post(body):
        return call("POST", "https://api.lobstr.io/v2/run",
                    headers={"Authorization": f"Bearer {env()['LOBSTR_API_KEY']}"}, json=body)

    def _run(operation, options):
        return lobstr._post({"source": lobstr.SOURCE, "operation": operation, "options": options})

    def search(j):
        return lobstr._run("jobs/search", {"keywords": j["keywords"], "location": j["location"],
                                           "country": j["country"]})

    def page2(j, prev):
        nxt = _j(prev).get("next")
        return lobstr._post(nxt) if nxt else _failed("page 1's answer has no next")

    def job(j):
        return lobstr._run("jobs/get", {"job": j["job_key"]})

    def company(j):
        return lobstr._run("companies/get", {"company": j["company"]})


# SerpApi: GET https://serpapi.com/search.json, engine indeed_jobs, q and l (US only). "Indeed requires signing in to see
# more than one page of results, so the Indeed Jobs API returns a single page of results and does not support result
# offsets" (its docs): no page 2. No Indeed job, company or review engine: the first job of a search comes with its
# description and apply link, the others without. 1 search a call; no_cache so the call reads Indeed now.
class serpapi:
    KEY = "SERPAPI_API_KEY_3"

    def search(j):
        return call("GET", "https://serpapi.com/search.json",
                    params={"engine": "indeed_jobs", "q": j["keywords"], "l": j["location"], "no_cache": "true",
                            "api_key": env()[serpapi.KEY]})

    page2 = NOT_OFFERED
    job = NOT_OFFERED
    company = NOT_OFFERED


# HasData: Indeed Listing API, GET https://api.hasdata.com/scrape/indeed/listing (keyword, location; nextPage: "The
# recommended way to paginate ... pass the pagination.nextPage value from the previous response"), and Indeed Job API,
# GET https://api.hasdata.com/scrape/indeed/job (url, a job's Indeed address). 10 credits a request. No company or
# review endpoint.
class hasdata:
    KEY = "HASDATA_API_KEY"

    def _get(path, **q):
        return call("GET", f"https://api.hasdata.com/scrape/indeed/{path}", params=q,
                    headers={"x-api-key": env()[hasdata.KEY]})

    def search(j):
        return hasdata._get("listing", keyword=j["keywords"], location=j["location"])

    def page2(j, prev):
        nxt = (_j(prev).get("pagination") or {}).get("nextPage")
        if not nxt:
            return _failed("page 1's answer has no pagination.nextPage")
        return hasdata._get("listing", keyword=j["keywords"], location=j["location"], nextPage=nxt)

    def job(j):
        return hasdata._get("job", url=viewjob(j["job_key"]))

    company = NOT_OFFERED


# Bright Data, Web Scraper API (no zone): POST https://api.brightdata.com/datasets/v3/trigger, then
# /datasets/v3/progress/<snapshot> until ready, then /datasets/v3/snapshot/<snapshot>. Datasets "Indeed job listings
# information" (gd_l4dx9j9sscpvs7no2: discover_by keyword with country, domain, keyword_search, location; or a job's
# address) and "Indeed companies info" (gd_l7qekxkv2i7ve6hx1s, a company's address). A search takes no page: its
# depth is limit_per_input, the records wanted for one input. Billed per record delivered ($1.50 per 1,000 pay as you
# go; records that fail on a wrong input are billed too, its FAQ).
class brightdata:
    JOBS = "gd_l4dx9j9sscpvs7no2"
    COMPANIES = "gd_l7qekxkv2i7ve6hx1s"
    BASE = "https://api.brightdata.com/datasets/v3"

    def _collect(dataset, body, **params):
        t0 = time.perf_counter()
        h = {"Authorization": f"Bearer {env()['BRIGHTDATA_API_TOKEN']}"}
        a = call("POST", f"{brightdata.BASE}/trigger", headers=h, json=body,
                 params={"dataset_id": dataset, "include_errors": "true", "format": "json", **params})
        sid = _j(a).get("snapshot_id") if isinstance(_j(a), dict) else None
        if not sid:
            a["seconds"] = round(time.perf_counter() - t0, 3)
            return a
        p = {}
        while time.perf_counter() - t0 < 1800:
            time.sleep(5)
            p = _j(call("GET", f"{brightdata.BASE}/progress/{sid}", headers=h, timeout=60))
            if p.get("status") not in ("starting", "running", "building", None):
                break
        if p.get("status") != "ready":
            return {"status": None, "seconds": round(time.perf_counter() - t0, 3), "bytes": 0, "json": None,
                    "text": f"snapshot {sid}: {p}", "snapshot": {"id": sid, "progress": p}}
        for _ in range(30):
            d = call("GET", f"{brightdata.BASE}/snapshot/{sid}", headers=h, params={"format": "json"}, timeout=120)
            if d.get("status") != 202:  # 202: the file is still being written
                break
            time.sleep(5)
        d["seconds"] = round(time.perf_counter() - t0, 3)
        d["snapshot"] = {"id": sid, "progress": p}
        return d

    def _discover(j):
        return brightdata._collect(brightdata.JOBS,
                                   {"input": [{"country": j["country"], "domain": "indeed.com",
                                               "keyword_search": j["keywords"], "location": j["location"]}],
                                    "limit_per_input": j["rows"]},
                                   type="discover_new", discover_by="keyword")

    def search(j):
        return brightdata._discover(j)

    def page2(j, prev):
        return brightdata._discover(j)

    def job(j):
        return brightdata._collect(brightdata.JOBS, {"input": [{"url": viewjob(j["job_key"])}]})

    def company(j):
        return brightdata._collect(brightdata.COMPANIES, {"input": [{"url": j["company_url"]}]})


def apify_run(actor, body, max_usd):
    """An actor run started, waited for, then its dataset read: the time runs from the request to the data. Its cost is
    capped by maxTotalChargeUsd."""
    t0 = time.perf_counter()
    tok = {"token": env()["APIFY_TOKEN_1228B"]}
    a = call("POST", f"https://api.apify.com/v2/acts/{actor}/runs",
             params={**tok, "waitForFinish": 60, "maxTotalChargeUsd": max_usd}, json=body)
    run = (_j(a) or {}).get("data") or {}
    while run.get("status") in ("READY", "RUNNING") and time.perf_counter() - t0 < 1800:
        r = call("GET", f"https://api.apify.com/v2/actor-runs/{run['id']}", params={**tok, "waitForFinish": 60})
        run = (_j(r) or {}).get("data") or run
    if not run.get("defaultDatasetId"):
        a["seconds"] = round(time.perf_counter() - t0, 3)
        return a
    d = call("GET", f"https://api.apify.com/v2/datasets/{run['defaultDatasetId']}/items", params={**tok, "format": "json"})
    d["seconds"] = round(time.perf_counter() - t0, 3)
    d["run"] = {k: run.get(k) for k in ("id", "status", "statusMessage", "usageTotalUsd", "stats", "chargedEventCounts",
                                        "options", "pricingInfo")}
    return d


# Apify, valig/indeed-jobs-scraper (the most used Indeed actor: 48,215 users): country, title, location, limit (up to
# 1,000). Pay per event: a result and an actor start. It takes no page, no job key and no company: its depth is
# `limit`. Each job of a search carries its full description and an employer block (name, page, rating, rating count).
class apify_valig:
    ACTOR = "TrtlecxAsNRbKl1na"  # valig/indeed-jobs-scraper, by its id

    def _search(j):
        return apify_run(apify_valig.ACTOR, {"country": j["country"].lower(), "title": j["keywords"],
                                             "location": j["location"], "limit": j["rows"]}, max_usd=0.02)

    def search(j):
        return apify_valig._search(j)

    def page2(j, prev):
        return apify_valig._search(j)

    job = NOT_OFFERED
    company = NOT_OFFERED


# Apify, misceres/indeed-scraper (2nd on "indeed api"): position, country, location, maxItemsPerSearch; startUrls takes
# a job's address or a company's jobs address (https://www.indeed.com/cmp/<company>/jobs), and parseCompanyDetails adds
# the company's details to each job "from the same API response". Pay per event: a job listing. Its depth is
# maxItemsPerSearch.
class apify_misceres:
    ACTOR = "hMvNSpz3JnHgl5jkh"  # misceres/indeed-scraper, by its id
    PER_JOB = 0.006  # its FREE-tier price, for the run's guard

    def _search(j):
        return apify_run(apify_misceres.ACTOR, {"position": j["keywords"], "country": j["country"],
                                                "location": j["location"], "maxItemsPerSearch": j["rows"],
                                                "saveOnlyUniqueItems": True},
                         max_usd=round(j["rows"] * apify_misceres.PER_JOB + 0.01, 2))

    def search(j):
        return apify_misceres._search(j)

    def page2(j, prev):
        return apify_misceres._search(j)

    def job(j):
        return apify_run(apify_misceres.ACTOR, {"startUrls": [{"url": viewjob(j["job_key"])}], "country": "US",
                                                "maxItemsPerSearch": 1}, max_usd=0.02)

    def company(j):
        return apify_run(apify_misceres.ACTOR, {"startUrls": [{"url": j["company_url"].rstrip("/") + "/jobs"}],
                                                "country": "US", "maxItemsPerSearch": 1, "parseCompanyDetails": True},
                         max_usd=0.02)


ALL = {"lobstr": lobstr, "serpapi": serpapi, "hasdata": hasdata, "brightdata": brightdata,
       "apify_valig": apify_valig, "apify_misceres": apify_misceres}
