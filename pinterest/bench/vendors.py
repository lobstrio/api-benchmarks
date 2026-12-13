"""One class per API, each called as its own documentation says (read on 13 December 2026), with default settings
unless noted. search(q): the first page of a pin search for q (inputs.json); get(n): one pin whole, by its number (or
its pinterest.com/pin/<number>/ address, for the APIs that take an address only). A method returns None when the API
has no such call."""
import json, time
from common import ROOT, call, env

PIN = "https://www.pinterest.com/pin/{}/"
INPUTS = json.loads((ROOT / "inputs.json").read_text())


# lobstr.io: POST /v2/run, pinterest/pins/search (query; signed out unless an account is given) and pinterest/pins/get
# (pin: its number).
class lobstr:
    def _run(operation, options):
        return call("POST", "https://api.lobstr.io/v2/run", headers={"Authorization": f"Bearer {env()['LOBSTR_API_KEY']}"},
                    json={"source": "pinterest", "operation": operation, "options": options})

    def search(q, **extra):
        return lobstr._run("pins/search", {"query": q, **extra})

    def get(n):
        return lobstr._run("pins/get", {"pin": n})


# Apify, epctex/pinterest-scraper (the most used Pinterest actor): search (keyword), maxItems 25 (a page of
# pinterest.com signed out), getDetails off for the search (its summaries, the cheap mode its README prices); a pin
# by its address in startUrls, getDetails on (default).
class apify:
    def _run(body):
        return call("POST", "https://api.apify.com/v2/acts/epctex~pinterest-scraper/run-sync-get-dataset-items",
                    params={"token": env()["APIFY_TOKEN"]}, json=body, timeout=600)

    def search(q):
        return apify._run({"search": q, "maxItems": 25, "getDetails": False})

    def get(n):
        return apify._run({"startUrls": [PIN.format(n)], "getDetails": True, "maxItems": 1})


# Apify, silentflow/pinterest-scraper-ppr (first on Google for "pinterest scraper api", the cheapest per pin of the
# most used actors): searchQueries, searchType pins, maxItems 25; a pin by its address in startUrls, includeDetails on.
class apify_sf:
    def _run(body):
        return call("POST", "https://api.apify.com/v2/acts/silentflow~pinterest-scraper-ppr/run-sync-get-dataset-items",
                    params={"token": env()["APIFY_TOKEN"]}, json=body, timeout=600)

    def search(q):
        return apify_sf._run({"searchQueries": [q], "searchType": "pins", "maxItems": 25})

    def get(n):
        return apify_sf._run({"startUrls": [PIN.format(n)], "includeDetails": True, "maxItems": 1})


# Bright Data: Scraper API, Pinterest posts dataset gd_lk0sjs4d21kdr7cnlv: discover by keyword, capped at 25 records
# (limit_per_input), and collect by URL (a pin); /datasets/v3/scrape, its snapshot polled when the collection outlasts
# the synchronous window.
class brightdata:
    DATASET = "gd_lk0sjs4d21kdr7cnlv"

    def _scrape(inputs, **params):
        t0 = time.perf_counter()
        auth = {"Authorization": f"Bearer {env()['BRIGHTDATA_API_TOKEN']}"}
        a = call("POST", "https://api.brightdata.com/datasets/v3/scrape", timeout=600, headers=auth, json={"input": inputs},
                 params={"dataset_id": brightdata.DATASET, "notify": "false", "include_errors": "true", "format": "json",
                         **params})
        snap = (a.get("json") or {}).get("snapshot_id") if a["status"] == 202 and isinstance(a.get("json"), dict) else None
        polls = 0
        while snap and time.perf_counter() - t0 < 1800:
            time.sleep(10)
            polls += 1
            r = call("GET", f"https://api.brightdata.com/datasets/v3/snapshot/{snap}", params={"format": "json"}, headers=auth)
            if r["status"] != 202:
                a = r
                break
        a["seconds"] = round(time.perf_counter() - t0, 3)
        a["polls"] = polls
        return a

    def search(q):
        return brightdata._scrape([{"keyword": q}], type="discover_new", discover_by="keyword", limit_per_input=25)

    def get(n):
        return brightdata._scrape([{"url": PIN.format(n)}])


# ScrapeCreators: GET /v1/pinterest/search (query), /v1/pinterest/pin (url); x-api-key.
class scrapecreators:
    def _get(path, q):
        return call("GET", f"https://api.scrapecreators.com/v1/pinterest/{path}", params=q,
                    headers={"x-api-key": env()["SCRAPECREATORS_API_KEY"]})

    def search(q):
        return scrapecreators._get("search", {"query": q})

    def get(n):
        return scrapecreators._get("pin", {"url": PIN.format(n)})


# SociaVault: GET /v1/scrape/pinterest/search (query), /v1/scrape/pinterest/pin (url); X-API-Key.
class sociavault:
    def _get(path, q):
        return call("GET", f"https://api.sociavault.com/v1/scrape/pinterest/{path}", params=q,
                    headers={"X-API-Key": env()["SOCIAVAULT_API_KEY"]})

    def search(q):
        return sociavault._get("search", {"query": q})

    def get(n):
        return sociavault._get("pin", {"url": PIN.format(n)})


# SearchAPI.io: engine pinterest_search (q, country us). No pin engine.
class searchapi:
    def _get(q):
        return call("GET", "https://www.searchapi.io/api/v1/search", params={**q, "api_key": env()["SEARCHAPI_API_KEY_2"]})

    def search(q):
        return searchapi._get({"engine": "pinterest_search", "q": q, "country": INPUTS["country"]})

    def get(n):
        return None


# SerpApi: engine pinterest (q; type pins, the default). No pin engine.
class serpapi:
    def _get(q):
        return call("GET", "https://serpapi.com/search.json", params={**q, "api_key": env()["SERPAPI_API_KEY_2"]})

    def search(q):
        return serpapi._get({"engine": "pinterest", "q": q})

    def get(n):
        return None


# CaptAPI: GET /v1/pinterest/search (q, limit 25: its docs' example), /v1/pinterest/pin-details (url); Bearer key.
class captapi:
    def _get(path, q):
        return call("GET", f"https://api.captapi.com/v1/pinterest/{path}", params=q,
                    headers={"Authorization": f"Bearer {env()['CAPTAPI_API_KEY']}"})

    def search(q):
        return captapi._get("search", {"q": q, "limit": 25})

    def get(n):
        return captapi._get("pin-details", {"url": PIN.format(n)})


# RapidAPI, "Pinterest Scraper" by Premium API (the most subscribed Pinterest API there): GET /explore/search (query,
# scope pins), /explore/pin (pin_id: its number, "Full URLs are not accepted"); x-rapidapi-key and -host.
class rapidapi:
    HOST = "pinterest-scraper5.p.rapidapi.com"

    def _get(path, q):
        return call("GET", f"https://{rapidapi.HOST}{path}", params=q,
                    headers={"x-rapidapi-key": env()["RAPIDAPI_KEY"], "x-rapidapi-host": rapidapi.HOST})

    def search(q):
        return rapidapi._get("/explore/search", {"query": q, "scope": "pins"})

    def get(n):
        return rapidapi._get("/explore/pin", {"pin_id": n})


ALL = {c.__name__: c for c in (lobstr, apify, apify_sf, brightdata, scrapecreators, sociavault, searchapi, serpapi,
                                captapi, rapidapi)}


# The following page of a search, from the cursor the API's previous answer gave (None when it gives none). Apify and
# Bright Data take a number of pins, not pages: they are left out of the pages job.
def _j(a):
    return a.get("json") if isinstance(a.get("json"), dict) else {}


def following(api, q, prev):
    j = _j(prev)
    if api == "lobstr":
        n = j.get("next")
        return n and lobstr._run(n["operation"], n["options"])
    if api == "scrapecreators":
        c = j.get("cursor")
        return c and scrapecreators._get("search", {"query": q, "cursor": c})
    if api == "sociavault":
        d = j.get("data") if isinstance(j.get("data"), dict) else j
        c = d.get("cursor")
        return c and sociavault._get("search", {"query": q, "cursor": c})
    if api == "searchapi":
        t = (j.get("pagination") or {}).get("next_page_token")
        return t and searchapi._get({"engine": "pinterest_search", "q": q, "country": INPUTS["country"], "next_page_token": t})
    if api == "serpapi":
        t = (j.get("serpapi_pagination") or {}).get("next_page_token")
        return t and serpapi._get({"engine": "pinterest", "q": q, "next_page_token": t})
    if api == "captapi":
        d = j.get("data") if isinstance(j.get("data"), dict) else j
        c = d.get("nextCursor") if d.get("hasMore") else None
        return c and captapi._get("search", {"q": q, "limit": 25, "cursor": c})
    if api == "rapidapi":
        d = j.get("data") if isinstance(j.get("data"), dict) else j
        b = d.get("next_bookmark") or d.get("bookmark")
        return b and rapidapi._get("/explore/search", {"query": q, "scope": "pins", "bookmark": b})


PAGED = ("lobstr", "scrapecreators", "sociavault", "searchapi", "serpapi", "captapi", "rapidapi")
