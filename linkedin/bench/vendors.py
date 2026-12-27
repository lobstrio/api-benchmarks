"""One class per API, each called as its own documentation says (read on 27 December 2026), with default settings unless
noted. Jobs (inputs.json), one call per item:
- P, profile(slug): a person's whole profile, by its public id;
- S, people(search): the first page of a people search, words and a place;
- T, posts(slug): the first page of a person's posts;
- C, company(slug): a company page;
- J, jobs(search): the first page of a job search, words and a place, capped at inputs.json page_cap (25) where the
  API takes a count.
Group A (unipile, linkedapi, linkup) and lobstr.io read with the same small LinkedIn test account, connected to
each. Group B (brightdata, apify, renidly, scrapingdog) is asked for C and J only, data LinkedIn shows signed out.
A step an API does not offer is NOT_OFFERED; a step not asked of group B is NOT_ASKED. LinkedIn's own API is not
called: no developer app was opened for this test."""
import time, urllib.parse
from common import INPUTS, call, env

NOT_OFFERED = "not offered"
NOT_ASKED = "not asked: signed-in data"
I = INPUTS
CAP = I["page_cap"]


def _j(a):
    j = a.get("json") if isinstance(a, dict) else None
    return j if isinstance(j, (dict, list)) else {}


def profile_url(slug):
    return f"https://www.linkedin.com/in/{slug}/"


def company_url(slug):
    return f"https://www.linkedin.com/company/{slug}/"


def geo(place):
    return I["geo_ids"].get(place)


# lobstr.io: POST /v2/run, source linkedin. profiles/get 1.2.1, profiles/search 1.1.2, posts/list 1.1.2,
# companies/get 1.1.3 with `account` (the connected test account); jobs/search 1.0.1 reads signed out (no
# account option). 1 credit a call, stated in each answer (cost.credits). Pages of 10 (jobs, people, posts).
class lobstr:
    def _run(operation, options):
        return call("POST", "https://api.lobstr.io/v2/run", headers={"Authorization": f"Bearer {env()['LOBSTR_API_KEY']}"},
                    json={"source": "linkedin", "operation": operation, "options": options})

    def _acc():
        return env()["LOBSTR_LINKEDIN_ACCOUNT"]

    def profile(slug):
        return lobstr._run("profiles/get", {"profile": slug, "account": lobstr._acc()})

    def people(s):
        return lobstr._run("profiles/search", {"keywords": s["keywords"], "locations": [s["location"]],
                                               "account": lobstr._acc()})

    def posts(slug):
        return lobstr._run("posts/list", {"profile": slug, "account": lobstr._acc()})

    def company(slug):
        return lobstr._run("companies/get", {"company": slug, "account": lobstr._acc()})

    def jobs(s):
        return lobstr._run("jobs/search", {"keywords": s["keywords"], "location": s["location"]})


# Unipile, API v2 (https://api.unipile.com/v2, OpenAPI 2.87.0): X-API-KEY header, account id in the path.
# Profile: GET /users/{public id}?with_sections=linkedin_* (every section). People: POST /linkedin/search/people,
# keywords + location (LinkedIn geo ids from GET /linkedin/search/parameters?type=LOCATION). Posts: GET
# /users/{provider id}/posts, the id from the P answer of the same person. Company: GET /linkedin/company/{public id}.
# Jobs: POST /linkedin/search/jobs?limit=25, keywords + primary_location (a geo id). Flat price per connected account.
class unipile:
    def _url(path):
        e = env()
        return f"{e['UNIPILE_DSN'].rstrip('/')}/{e['UNIPILE_ACCOUNT_ID']}{path}"

    def _h():
        return {"X-API-KEY": env()["UNIPILE_API_KEY"], "accept": "application/json"}

    def profile(slug):
        return call("GET", unipile._url(f"/users/{slug}"), headers=unipile._h(), params={"with_sections": "linkedin_*"})

    def people(s):
        body = {"keywords": s["keywords"]}
        if geo(s["location"]):
            body["location"] = [geo(s["location"])]
        return call("POST", unipile._url("/linkedin/search/people"), headers=unipile._h(), json=body)

    def posts(slug, provider_id=None):
        return call("GET", unipile._url(f"/users/{provider_id or slug}/posts"), headers=unipile._h())

    def company(slug):
        return call("GET", unipile._url(f"/linkedin/company/{slug}"), headers=unipile._h())

    def jobs(s):
        body = {"keywords": s["keywords"]}
        if geo(s["location"]):
            body["primary_location"] = geo(s["location"])
        return call("POST", unipile._url("/linkedin/search/jobs"), headers=unipile._h(), params={"limit": CAP}, json=body)

    def locations(place):
        return call("GET", unipile._url("/linkedin/search/parameters"), headers=unipile._h(),
                    params={"type": "LOCATION", "keywords": place, "limit": 5})


# Linked API: POST https://api.linkedapi.io/workflows (linked-api-token + identification-token headers), then GET
# /workflows/{id} until completed; one cloud browser per account, workflows run one at a time. Profile:
# st.openPersonPage basicInfo + experience, education, skills and languages (child actions). People: st.searchPeople
# term + filter.locations, limit 10 (LinkedIn's page). Posts: st.openPersonPage then st.retrievePersonPosts (its default
# limit, 20). Company: st.openCompanyPage basicInfo. Jobs: st.searchJobs term + location, limit 25. Price per seat.
class linkedapi:
    def _wf(body):
        t0 = time.perf_counter()
        e = env()
        h = {"linked-api-token": e["LINKEDAPI_API_KEY"], "identification-token": e["LINKEDAPI_ACCOUNT_TOKEN"]}
        a = call("POST", "https://api.linkedapi.io/workflows", headers=h, json=body)
        wid = ((_j(a) or {}).get("result") or {}).get("workflowId")
        polls = 0
        while wid and time.perf_counter() - t0 < 1800:
            time.sleep(10)
            polls += 1
            r = call("GET", f"https://api.linkedapi.io/workflows/{wid}", headers=h)
            st = ((_j(r) or {}).get("result") or {}).get("workflowStatus")
            if st not in ("pending", "running"):
                a = r
                break
        a["seconds"] = round(time.perf_counter() - t0, 3)
        a["polls"] = polls
        a["workflow_id"] = wid
        return a

    def profile(slug):
        return linkedapi._wf({"actionType": "st.openPersonPage", "personUrl": profile_url(slug), "basicInfo": True,
                              "then": [{"actionType": "st.retrievePersonExperience"},
                                       {"actionType": "st.retrievePersonEducation"},
                                       {"actionType": "st.retrievePersonSkills"},
                                       {"actionType": "st.retrievePersonLanguages"}]})

    def people(s):
        return linkedapi._wf({"actionType": "st.searchPeople", "term": s["keywords"], "limit": 10,
                              "filter": {"locations": [s["location"]]}})

    def posts(slug):
        return linkedapi._wf({"actionType": "st.openPersonPage", "personUrl": profile_url(slug), "basicInfo": False,
                              "then": {"actionType": "st.retrievePersonPosts"}})

    def company(slug):
        return linkedapi._wf({"actionType": "st.openCompanyPage", "companyUrl": company_url(slug), "basicInfo": True})

    def jobs(s):
        return linkedapi._wf({"actionType": "st.searchJobs", "term": s["keywords"], "location": s["location"],
                              "limit": CAP})


# LinkupAPI v2: POST https://api.linkupapi.com/v2/<group> with x-api-key, {account_id, action, params}. Profile:
# profiles get (profile_url). People: profiles search_people (keyword, location as text, count 10, its default).
# Posts: profiles get_posts (profile_url, count 10, its default). Company: profiles get_company (company_url). Jobs:
# jobs search (keywords, location as text, count 25). Flat price per connected account.
class linkup:
    def _post(group, action, params):
        e = env()
        return call("POST", f"https://api.linkupapi.com/v2/{group}", headers={"x-api-key": e["LINKUPAPI_API_KEY"]},
                    json={"account_id": e["LINKUPAPI_ACCOUNT"], "action": action, "params": params})

    def profile(slug):
        return linkup._post("profiles", "get", {"profile_url": profile_url(slug)})

    def people(s):
        return linkup._post("profiles", "search_people", {"keyword": s["keywords"], "location": s["location"]})

    def posts(slug):
        return linkup._post("profiles", "get_posts", {"profile_url": profile_url(slug)})

    def company(slug):
        return linkup._post("profiles", "get_company", {"company_url": company_url(slug)})

    def jobs(s):
        return linkup._post("jobs", "search", {"keywords": s["keywords"], "location": s["location"], "count": CAP})


# Bright Data Web Scraper API: POST /datasets/v3/scrape (sync, falls back to a snapshot polled every 10 s). Company:
# dataset gd_l1vikfnt1wgvvqz95w, collect by URL. Jobs: dataset gd_lpfll7v5hcqtkxl6l, discover_new by keyword
# (keyword, location, country US), limit_per_input 25. $1.5 per 1,000 records, pay as you go.
class brightdata:
    def _scrape(ds, inputs, **params):
        t0 = time.perf_counter()
        auth = {"Authorization": f"Bearer {env()['BRIGHTDATA_API_TOKEN']}"}
        a = call("POST", "https://api.brightdata.com/datasets/v3/scrape", timeout=600, headers=auth, json={"input": inputs},
                 params={"dataset_id": ds, "notify": "false", "include_errors": "true", "format": "json", **params})
        snap = (_j(a) or {}).get("snapshot_id") if a["status"] == 202 else None
        polls = 0
        while snap and time.perf_counter() - t0 < 1800:
            time.sleep(10)
            polls += 1
            r = call("GET", f"https://api.brightdata.com/datasets/v3/snapshot/{snap}", params={"format": "json"},
                     headers=auth)
            if r["status"] != 202:
                a = r
                break
        a["seconds"] = round(time.perf_counter() - t0, 3)
        a["polls"] = polls
        a["snapshot_id"] = snap
        return a

    profile = people = posts = NOT_ASKED

    def company(slug):
        return brightdata._scrape("gd_l1vikfnt1wgvvqz95w", [{"url": company_url(slug)}])

    def jobs(s):
        return brightdata._scrape("gd_lpfll7v5hcqtkxl6l", [{"keyword": s["keywords"], "location": s["location"],
                                                           "country": "US"}],
                                  type="discover_new", discover_by="keyword", limit_per_input=CAP)


def apify_run(actor, body, **opts):
    """An actor run started, waited for, then its dataset read: the time runs from the request to the data."""
    t0 = time.perf_counter()
    tok = {"token": env()["APIFY_TOKEN"]}
    a = call("POST", f"https://api.apify.com/v2/acts/{actor}/runs", params={**tok, "waitForFinish": 60,
             "maxTotalChargeUsd": 0.5, **opts}, json=body)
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
                                        "options")}
    return d


# Apify: valig/linkedin-jobs-scraper, the most used LinkedIn jobs actor of the last 30 days (11,000 users on
# 27/12/2026), keywords + location, limit 25 (its default is 100); $0.40 per 1,000 jobs on the free plan, $0.36 on
# Starter. harvestapi/linkedin-company, the most used company actor (8,198 users), companies by URL; $4 per 1,000.
class apify:
    profile = people = posts = NOT_ASKED

    def company(slug):
        return apify_run("harvestapi~linkedin-company", {"companies": [company_url(slug)]})

    def jobs(s):
        return apify_run("valig~linkedin-jobs-scraper", {"keywords": s["keywords"], "location": s["location"],
                                                        "limit": CAP})


# Renidly (ex LinkdAPI), Live API: GET https://renidly.com/api/v2/..., X-renidly-apikey header. Company: resolve-slug
# then organization/enrich (2 credits). Jobs: discover/opportunities, keyword + locations (a geo id), count 25.
class renidly:
    def _get(path, **q):
        return call("GET", f"https://renidly.com{path}", headers={"X-renidly-apikey": env()["RENIDLY_API_KEY"]}, params=q)

    profile = people = posts = NOT_ASKED

    def company(slug):
        t0 = time.perf_counter()
        r = renidly._get("/api/v2/organization/resolve-slug", slug=slug)
        d = _j(r).get("data") if isinstance(_j(r), dict) else None
        oid = (d or {}).get("id") if isinstance(d, dict) else None
        if not oid:
            return r
        a = renidly._get("/api/v2/organization/enrich", id=str(oid))
        a["seconds"] = round(time.perf_counter() - t0, 3)
        a["resolve"] = {"status": r["status"], "id": oid}
        return a

    def jobs(s):
        q = {"keyword": s["keywords"], "count": CAP}
        if geo(s["location"]):
            q["locations"] = geo(s["location"])
        return renidly._get("/api/v2/discover/opportunities", **q)


# Scrapingdog: GET /jobs (field, location), 5 credits a request; GET /profile?type=company&id=<slug>, 10 credits.
class scrapingdog:
    profile = people = posts = NOT_ASKED

    def company(slug):
        return call("GET", "https://api.scrapingdog.com/profile", params={"api_key": env()["SCRAPINGDOG_API_KEY"],
                                                                           "type": "company", "id": slug})

    def jobs(s):
        return call("GET", "https://api.scrapingdog.com/jobs", params={"api_key": env()["SCRAPINGDOG_API_KEY"],
                                                                        "field": s["keywords"], "location": s["location"]})


ALL = {"lobstr": lobstr, "unipile": unipile, "linkedapi": linkedapi, "linkup": linkup, "brightdata": brightdata,
       "apify": apify, "renidly": renidly, "scrapingdog": scrapingdog}
