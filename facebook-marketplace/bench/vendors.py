"""One class per API, each called as its own documentation says (read on 10 December 2026), with default settings
unless noted. search(s): the first page of a listing search ("honda civic" in New York, as inputs.json gives it, in the
form each API takes a place); get(i): one listing whole, by its id; seller(x): one seller's profile, by the id the
API's own listing gave. A method returns None when the API has no such call. A job that takes two calls returns
{"calls": [answer, ...]}."""
import json, time
from common import ROOT, call, env

ITEM = "https://www.facebook.com/marketplace/item/{}/"
INPUTS = json.loads((ROOT / "inputs.json").read_text())


# lobstr.io: POST /v2/run, facebook_marketplace/listings/search (a Marketplace page's address), listings/get (signed
# out, as the other APIs read), sellers/get and reviews/list (both need a connected account made outside the EU).
class lobstr:
    def _run(operation, options):
        return call("POST", "https://api.lobstr.io/v2/run", headers={"Authorization": f"Bearer {env()['LOBSTR_API_KEY']}"},
                    json={"source": "facebook_marketplace", "operation": operation, "options": options})

    def search(s):
        return lobstr._run("listings/search", {"search": s["url"]})

    def get(i):
        return lobstr._run("listings/get", {"listing": i})

    def seller(x):
        # A connected account pauses a few seconds between two calls (429 account_rate_limited, retry_after): the
        # client waits as the answer says, before each call, and once more if the account still asks it to.
        acc = env()["LOBSTR_FACEBOOK_ACCOUNT"]  # a Facebook account connected to lobstr.io (GET /v2/accounts), made outside the EU

        def paced(operation, options):
            time.sleep(4)
            a = lobstr._run(operation, options)
            j = a.get("json") if isinstance(a.get("json"), dict) else {}
            if a["status"] == 429 and (j.get("error") or {}).get("code") == "account_rate_limited":
                time.sleep(float(j["error"].get("retry_after") or 5) + 1)
                a = {**lobstr._run(operation, options), "waited_after_429": True}
            return a
        return {"calls": [paced("sellers/get", {"seller": x, "account": acc}),
                          paced("reviews/list", {"seller": x, "account": acc})]}


# Apify, apify/facebook-marketplace-scraper (the most used actor): startUrls (location, category or search pages),
# resultsLimit set to 24 (a page of facebook.com), listing details off; no listing URL input, no seller call.
class apify:
    def search(s):
        return call("POST", "https://api.apify.com/v2/acts/apify~facebook-marketplace-scraper/run-sync-get-dataset-items",
                    params={"token": env()["APIFY_TOKEN"]}, timeout=600,
                    json={"startUrls": [{"url": s["url"]}], "resultsLimit": 24, "includeListingDetails": False})

    def get(i):
        return None

    def seller(x):
        return None


# Apify, curious_coder/facebook-marketplace: urls (search or listing pages), maxPagesPerUrl 1; getListingDetails for
# a listing. No cookies given: its seller details need a signed-in session's cookies.
class apify_cc:
    def _run(body):
        return call("POST", "https://api.apify.com/v2/acts/curious_coder~facebook-marketplace/run-sync-get-dataset-items",
                    params={"token": env()["APIFY_TOKEN"]}, json=body, timeout=600)

    def search(s):
        return apify_cc._run({"urls": [s["url"]], "maxPagesPerUrl": 1})

    def get(i):
        return apify_cc._run({"urls": [ITEM.format(i)], "getListingDetails": True})

    def seller(x):
        return None


# Bright Data: Scraper API, Facebook Marketplace dataset gd_lvt9iwuh6fbcwmx1a: discover by URL (a search page) and
# collect by URL (a listing); a discovery capped at 24 records (limit_per_input; uncapped, it reads the whole search:
# 695 listings and counting after 12 minutes on 10/12); /datasets/v3/scrape, its snapshot polled when the collection outlasts the synchronous
# window. No seller call.
class brightdata:
    DATASET = "gd_lvt9iwuh6fbcwmx1a"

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

    def search(s):
        return brightdata._scrape([{"url": s["url"]}], type="discover_new", discover_by="url", limit_per_input=24)

    def get(i):
        return brightdata._scrape([{"url": ITEM.format(i)}])

    def seller(x):
        return None


# ScrapeCreators: GET /v1/facebook/marketplace/search (query, lat, lng), /item (id); x-api-key. No seller call.
class scrapecreators:
    def _get(path, q):
        return call("GET", f"https://api.scrapecreators.com/v1/facebook/marketplace/{path}", params=q,
                    headers={"x-api-key": env()["SCRAPECREATORS_API_KEY"]})

    def search(s):
        return scrapecreators._get("search", {"query": s["query"], "lat": s["lat"], "lng": s["lng"]})

    def get(i):
        return scrapecreators._get("item", {"id": i})

    def seller(x):
        return None


# SociaVault: GET /v1/scrape/facebook-marketplace/search (query, lat, lng; count set to 24, its docs' example and a
# page of facebook.com), /item (id); X-API-Key. No seller call.
class sociavault:
    def _get(path, q):
        return call("GET", f"https://api.sociavault.com/v1/scrape/facebook-marketplace/{path}", params=q,
                    headers={"X-API-Key": env()["SOCIAVAULT_API_KEY"]})

    def search(s):
        return sociavault._get("search", {"query": s["query"], "lat": s["lat"], "lng": s["lng"], "count": 24})

    def get(i):
        return sociavault._get("item", {"id": i})

    def seller(x):
        return None


# SearchAPI.io: engine facebook_marketplace (q, location_id: the city's name in a Marketplace link, "nyc"),
# facebook_marketplace_item (item_id). No seller engine.
class searchapi:
    def _get(q):
        return call("GET", "https://www.searchapi.io/api/v1/search", params={**q, "api_key": env()["SEARCHAPI_API_KEY_2"]})

    def search(s):
        return searchapi._get({"engine": "facebook_marketplace", "q": s["query"], "location_id": s["slug"]})

    def get(i):
        return searchapi._get({"engine": "facebook_marketplace_item", "item_id": i})

    def seller(x):
        return None


# SerpApi: engine facebook_marketplace (q, location "City, State, Country"). No listing or seller engine.
class serpapi:
    def search(s):
        return call("GET", "https://serpapi.com/search.json",
                    params={"engine": "facebook_marketplace", "q": s["query"], "location": s["place"],
                            "api_key": env()["SERPAPI_API_KEY_2"]})

    def get(i):
        return None

    def seller(x):
        return None


# socialapis.io: GET /facebook/marketplace/search (query, filter_location_latitude/longitude), /listing (listing_id),
# /seller (seller_id); x-api-token.
class socialapis:
    def _get(path, q):
        return call("GET", f"https://api.socialapis.io/facebook/marketplace/{path}", params=q,
                    headers={"x-api-token": env()["SOCIALAPIS_API_KEY"]})

    def search(s):
        return socialapis._get("search", {"query": s["query"], "filter_location_latitude": s["lat"],
                                          "filter_location_longitude": s["lng"]})

    def get(i):
        return socialapis._get("listing", {"listing_id": i})

    def seller(x):
        return socialapis._get("seller", {"seller_id": x})


# CaptAPI: GET /v1/facebook/marketplace-search (q, searchLocation "City, ST"; limit set to 24, a page of
# facebook.com), /marketplace-item (url); Bearer key. No seller call.
class captapi:
    def _get(path, q):
        return call("GET", f"https://api.captapi.com/v1/facebook/{path}", params=q,
                    headers={"Authorization": f"Bearer {env()['CAPTAPI_API_KEY']}"})

    def search(s):
        return captapi._get("marketplace-search", {"q": s["query"], "searchLocation": s["city"], "limit": 24})

    def get(i):
        return captapi._get("marketplace-item", {"url": ITEM.format(i)})

    def seller(x):
        return None


ALL = {c.__name__: c for c in (lobstr, apify, apify_cc, brightdata, scrapecreators, sociavault, searchapi, serpapi,
                                socialapis, captapi)}


# The following page of a search, from the cursor the API's previous answer gave (None when it gives none). Apify and
# Bright Data take a number of listings, not pages: they are left out of the pages job.
def _j(a):
    return a.get("json") if isinstance(a.get("json"), dict) else {}


def following(api, s, prev):
    j = _j(prev)
    if api == "lobstr":
        n = j.get("next")
        return n and lobstr._run(n["operation"], n["options"])
    if api == "scrapecreators":
        c = j.get("cursor") if j.get("has_next_page") else None
        return c and scrapecreators._get("search", {"query": s["query"], "lat": s["lat"], "lng": s["lng"], "cursor": c})
    if api == "sociavault":
        d = j.get("data") or {}
        c = d.get("cursor") if d.get("has_next_page") else None
        return c and sociavault._get("search", {"query": s["query"], "lat": s["lat"], "lng": s["lng"], "count": 24,
                                                "cursor": c})
    if api == "searchapi":
        t = (j.get("pagination") or {}).get("next_page_token")
        return t and searchapi._get({"engine": "facebook_marketplace", "next_page_token": t})
    if api == "serpapi":
        t = (j.get("serpapi_pagination") or {}).get("next_page_token")
        return t and call("GET", "https://serpapi.com/search.json",
                          params={"engine": "facebook_marketplace", "q": s["query"], "location": s["place"],
                                  "next_page_token": t, "api_key": env()["SERPAPI_API_KEY_2"]})
    if api == "socialapis":
        p = (j.get("data") or {}).get("page_info") or {}
        c = p.get("end_cursor") if p.get("has_next_page", p.get("has_next")) else None
        return c and socialapis._get("search", {"query": s["query"], "filter_location_latitude": s["lat"],
                                                "filter_location_longitude": s["lng"], "end_cursor": c})
    if api == "captapi":
        d = j.get("data") or {}
        c = d.get("nextCursor") if d.get("hasMore") else None
        return c and captapi._get("marketplace-search", {"q": s["query"], "searchLocation": s["city"], "limit": 24,
                                                         "cursor": c})


PAGED = ("lobstr", "scrapecreators", "sociavault", "searchapi", "serpapi", "socialapis", "captapi")
