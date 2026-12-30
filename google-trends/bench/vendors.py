"""One class per API, each called as its own documentation says (read on 30 December 2026), default settings unless the
job needs a parameter. Jobs (inputs.json), one call each:
- 1, timeline(job): "coffee" and "tea" compared, United States, past 12 months, web search;
- 2, regions(job): "coffee", United States, past 12 months, by state;
- 3, queries(job): "coffee", United States, past 12 months, related queries top and rising;
- 4, trending(job): Trending Now, United States, past 24 hours.
A job an API does not offer is NOT_OFFERED and is not attempted. lobstr.io's jobs 1 to 3 are PENDING until their
operations are in its catalog (run.py checks it before any call)."""
import time
from common import call, env

NOT_OFFERED = "not offered"
PENDING = "pending"
# The period as Google's Explore page writes it, and each API's own name for it.
PAST_12_MONTHS = "today 12-m"


def _j(a):
    j = a.get("json") if isinstance(a, dict) else None
    return j if isinstance(j, (dict, list)) else {}


# lobstr.io: POST https://api.lobstr.io/v2/run, source google_trends, 1 credit a call (stated in each answer,
# cost.credits). trends/list (Trending Now) is live; timelines/get, regions/list and queries/list (Explore) are built
# by another team: their options below follow the brief (query, geo, time) and are checked against each contract
# (https://api.lobstr.io/v2/catalog/google_trends/<operation>) before the first call.
class lobstr:
    CATALOG = {"1": "timelines/get", "2": "regions/list", "3": "queries/list", "4": "trends/list"}

    def _run(operation, options):
        return call("POST", "https://api.lobstr.io/v2/run", headers={"Authorization": f"Bearer {env()['LOBSTR_API_KEY']}"},
                    json={"source": "google_trends", "operation": operation, "options": options})

    def timeline(j):
        return lobstr._run("timelines/get", {"query": j["terms"], "geo": j["geo"], "time": j["time"]})

    def regions(j):
        return lobstr._run("regions/list", {"query": j["terms"], "geo": j["geo"], "time": j["time"],
                                            "resolution": j["resolution"].lower()})

    def queries(j):
        return lobstr._run("queries/list", {"query": j["terms"], "geo": j["geo"], "time": j["time"]})

    def trending(j):
        return lobstr._run("trends/list", {"geo": j["geo"], "hours": j["hours"]})


# SerpApi: GET https://serpapi.com/search.json, engine google_trends (q, geo, date, data_type TIMESERIES, GEO_MAP_0 with
# region REGION, RELATED_QUERIES) and engine google_trends_trending_now (geo, hours). 1 search a call; default tz (420)
# and gprop (web). Three free accounts: the one with the most searches left.
class serpapi:
    def _get(**q):
        return call("GET", "https://serpapi.com/search.json", params={**q, "no_cache": "true", "api_key": env()["SERPAPI_API_KEY_3"]})  # fresh, never its 1-hour cache

    def timeline(j):
        return serpapi._get(engine="google_trends", q=",".join(j["terms"]), geo=j["geo"], date=j["time"],
                            data_type="TIMESERIES")

    def regions(j):
        return serpapi._get(engine="google_trends", q=j["terms"][0], geo=j["geo"], date=j["time"], data_type="GEO_MAP_0",
                            region=j["resolution"])

    def queries(j):
        return serpapi._get(engine="google_trends", q=j["terms"][0], geo=j["geo"], date=j["time"],
                            data_type="RELATED_QUERIES")

    def trending(j):
        return serpapi._get(engine="google_trends_trending_now", geo=j["geo"], hours=j["hours"])


def apify_run(actor, body):
    """An actor run started, waited for, then its dataset read: the time runs from the request to the data."""
    t0 = time.perf_counter()
    tok = {"token": env()["APIFY_TOKEN_1228B"]}
    a = call("POST", f"https://api.apify.com/v2/acts/{actor}/runs", params={**tok, "waitForFinish": 60,
             "maxTotalChargeUsd": 0.1}, json=body)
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


# Apify, apify/google-trends-scraper (the most used Google Trends actor): searchTerms, isMultiple (a comma separates
# terms to compare), timeRange, geo. One dataset item per search term holds its timeline, its regions and its related
# lists; each job is its own run. Its timeRange takes "" for the past 12 months (its default; "today 12-m" is refused,
# 400 on 30/12). Pay per event: a result, and an actor start. No Trending Now (its README sends to another, deprecated
# actor).
class apify:
    ACTOR = "apify~google-trends-scraper"
    TIME = {PAST_12_MONTHS: ""}

    def timeline(j):
        return apify_run(apify.ACTOR, {"searchTerms": [",".join(j["terms"])], "isMultiple": True,
                                       "timeRange": apify.TIME.get(j["time"], j["time"]),
                                       "geo": j["geo"]})

    def regions(j):
        return apify_run(apify.ACTOR, {"searchTerms": j["terms"], "isMultiple": False,
                                       "timeRange": apify.TIME.get(j["time"], j["time"]),
                                       "geo": j["geo"]})

    queries = regions
    trending = NOT_OFFERED


# DataForSEO, Google Trends API (not DataForSEO Trends, its own index): POST /v3/keywords_data/google_trends/explore/
# live, the synchronous mode (the Standard queue costs less and answers within 45 minutes). keywords, location_code 2840
# (United States), time_range past_12_months, type web, item_types one at a time as its docs advise: google_trends_graph,
# google_trends_map, google_trends_queries_list. Each answer states its cost in dollars. No Trending Now.
class dataforseo:
    def _live(j, item_type):
        e = env()
        return call("POST", "https://api.dataforseo.com/v3/keywords_data/google_trends/explore/live",
                    auth=(e["DATAFORSEO_LOGIN"], e["DATAFORSEO_PASSWORD"]),
                    json=[{"keywords": j["terms"], "location_code": 2840, "language_code": "en",
                           "time_range": "past_12_months", "type": "web", "item_types": [item_type]}])

    def timeline(j):
        return dataforseo._live(j, "google_trends_graph")

    def regions(j):
        return dataforseo._live(j, "google_trends_map")

    def queries(j):
        return dataforseo._live(j, "google_trends_queries_list")

    trending = NOT_OFFERED


# Bright Data, SERP API: POST https://api.brightdata.com/request with a SERP zone, the Google Trends address and format
# raw. Its docs (Google Trends pages) say it serves only Trending Now, as HTML, and answers 502 to Explore; its product
# page shows Explore read with brd_trends=timeseries,geo_map and brd_json=1. Jobs 1 and 2 follow the product page, job 3
# is in neither (not offered), job 4 follows the docs. The zone is BRIGHTDATA_SERP_ZONE in .env.
class brightdata:
    def _req(url):
        e = env()
        args = ("POST", "https://api.brightdata.com/request")
        kw = dict(timeout=300, headers={"Authorization": f"Bearer {e['BRIGHTDATA_API_TOKEN']}"},
                    json={"zone": e["BRIGHTDATA_SERP_ZONE"], "url": url, "format": "raw"})
        a = call(*args, **kw)
        if a.get("json") is None and (a.get("text") or "").lstrip().startswith("<"):
            a["json"] = {"html": a["text"]}  # the page as HTML, read by parse.py
        return a

    def _explore(j, kind):
        q = ",".join(j["terms"])
        return brightdata._req(f"https://trends.google.com/trends/explore?q={q}&geo={j['geo']}&date=today%2012-m"
                               f"&brd_trends={kind}&brd_json=1")

    def timeline(j):
        return brightdata._explore(j, "timeseries")

    def regions(j):
        return brightdata._explore(j, "geo_map")

    queries = NOT_OFFERED

    def trending(j):
        return brightdata._req(f"https://trends.google.com/trending?geo={j['geo']}&hours={j['hours']}")


# HasData: GET https://api.hasdata.com/scrape/google-trends/search, x-api-key header, q (terms separated by a comma),
# geo, date, dataType timeseries, geoMap (region region), relatedQueries. 10 credits a request. No Trending Now ("Do
# not invent a live Trending Now ... endpoint", its agent guide).
class hasdata:
    def _get(**q):
        return call("GET", "https://api.hasdata.com/scrape/google-trends/search", params=q,
                    headers={"x-api-key": env()["HASDATA_API_KEY"]})

    def timeline(j):
        return hasdata._get(q=",".join(j["terms"]), geo=j["geo"], date=j["time"], dataType="timeseries")

    def regions(j):
        return hasdata._get(q=j["terms"][0], geo=j["geo"], date=j["time"], dataType="geoMap",
                            region=j["resolution"].lower())

    def queries(j):
        return hasdata._get(q=j["terms"][0], geo=j["geo"], date=j["time"], dataType="relatedQueries")

    trending = NOT_OFFERED


ALL = {"lobstr": lobstr, "serpapi": serpapi, "apify": apify, "dataforseo": dataforseo, "brightdata": brightdata,
       "hasdata": hasdata}
