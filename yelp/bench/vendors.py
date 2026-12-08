"""One adapter per vendor, from each vendor's own Yelp docs (read 06/12/2026). For a search (inputs.json): search(s, n,
prev) asks for page n (0-based), prev being the previous page's answer, None when the vendor has no further page to
ask. For a business (businesses.json: Yelp's id, alias and page): get(b); reviews(b, n, prev) as for a search.
Each returns the raw answer of one call (common.call). Default settings, one attempt; None = not offered."""
from urllib.parse import quote_plus
from common import call, env

SEARCH_URL = "https://www.yelp.com/search?find_desc={q}&find_loc={l}"


def yelp_search_url(s, start=0):
    u = SEARCH_URL.format(q=quote_plus(s["query"]), l=quote_plus(s["location"]))
    return u + (f"&start={start}" if start else "")


# Yelp Places API, the official one: docs.developer.yelp.com/reference/v3_business_search, v3_business_info,
# v3_business_reviews (Bearer key; trial of the Premium plan, 06/12/2026).
class yelp:
    URL = "https://api.yelp.com/v3/businesses"

    def _get(path, q=None):
        return call("GET", f"{yelp.URL}{path}", params=q or {}, headers={"Authorization": f"Bearer {env()['YELP_API_KEY']}"})

    def search(s, n, prev):
        return yelp._get("/search", {"term": s["query"], "location": s["location"], "limit": 50}) if n == 0 else None

    def get(b):
        return yelp._get(f"/{b['id']}")

    def reviews(b, n, prev):
        # limit max 50, sort_by only yelp_sort; the page says up to three excerpts (seven on Premium, per the plans).
        return yelp._get(f"/{b['id']}/reviews", {"limit": 50, "offset": 0}) if n == 0 else None


# SerpApi: serpapi.com/yelp-search-api (start 0, 10...), /yelp-place (id or alias), /yelp-reviews-api (id, num 49,
# start, sortby=date_desc).
class serpapi:
    def _get(q):
        return call("GET", "https://serpapi.com/search.json", params={**q, "api_key": env()["SERPAPI_API_KEY"]})

    def search(s, n, prev):
        return serpapi._get({"engine": "yelp", "find_desc": s["query"], "find_loc": s["location"], "start": 10 * n})

    def get(b):
        return serpapi._get({"engine": "yelp_place", "place_id": b["id"]})

    def reviews(b, n, prev):
        return serpapi._get({"engine": "yelp_reviews", "place_id": b["id"], "num": 49, "start": 49 * n,
                             "sortby": "date_desc"})


# SearchApi.io: searchapi.io/docs/yelp-search-api (page), /yelp-place-api, /yelp-reviews-api (next_page_token, num 49,
# sort_by=newest).
class searchapi:
    def _get(q):
        return call("GET", "https://www.searchapi.io/api/v1/search", params={**q, "api_key": env()["SEARCHAPI_API_KEY"]})

    def search(s, n, prev):
        return searchapi._get({"engine": "yelp_search", "q": s["query"], "location": s["location"], "page": n + 1})

    def get(b):
        return searchapi._get({"engine": "yelp_place", "place_id": b["id"]})

    def reviews(b, n, prev):
        q = {"engine": "yelp_reviews", "place_id": b["id"], "num": 49, "sort_by": "newest"}
        if n:
            token = ((prev or {}).get("json") or {}).get("pagination", {}).get("next_page_token")
            if not token:
                return None
            q["next_page_token"] = token
        return searchapi._get(q)


# HasData: docs.hasdata.com/apis/yelp/search (keyword, location, start), /place (placeId), /reviews (placeId, num 49,
# nextPageToken); 10 credits a call.
class hasdata:
    def _get(path, q):
        return call("GET", f"https://api.hasdata.com/scrape/yelp/{path}", params=q,
                    headers={"x-api-key": env()["HASDATA_API_KEY"]})

    def search(s, n, prev):
        return hasdata._get("search", {"keyword": s["query"], "location": s["location"], "start": 10 * n})

    def get(b):
        return hasdata._get("place", {"placeId": b["id"]})

    def reviews(b, n, prev):
        q = {"placeId": b["id"], "num": 49}
        if n:
            p = ((prev or {}).get("json") or {}).get("pagination", {})
            if not p.get("hasNextPage") or not p.get("nextPageToken"):
                return None
            q["nextPageToken"] = p["nextPageToken"]
        return hasdata._get("reviews", q)


# Scrapingdog: scrapingdog.com/documentation/yelp-scraper-api (find_desc, find_loc, start; 5 credits); search only.
class scrapingdog:
    def search(s, n, prev):
        return call("GET", "https://api.scrapingdog.com/yelp/search", params={"api_key": env()["SCRAPINGDOG_API_KEY"],
                    "find_desc": s["query"], "find_loc": s["location"], "start": 10 * n})


# ScrapeBadger: docs.scrapebadger.com/yelp/overview (query, location, page 1 to 11; 15 credits a page); search only.
class scrapebadger:
    def search(s, n, prev):
        return call("GET", "https://scrapebadger.com/v1/yelp/search", headers={"X-API-Key": env()["SCRAPEBADGER_API_KEY"]},
                    params={"query": s["query"], "location": s["location"], "page": n + 1})


# Piloterr: piloterr.com/library/yelp-search (query = a Yelp search URL), /yelp-business (a business URL),
# /yelp-reviews (the business id, page of 10); 2 credits a call.
class piloterr:
    def _get(path, q):
        return call("GET", f"https://api.piloterr.com/v2/yelp/{path}", params=q, headers={"x-api-key": env()["PILOTERR_API_KEY"]})

    def search(s, n, prev):
        return piloterr._get("search", {"query": yelp_search_url(s, 10 * n)})

    def get(b):
        return piloterr._get("business", {"query": b["url"]})

    def reviews(b, n, prev):
        return piloterr._get("reviews", {"query": b["id"], "page": n + 1})


# Outscraper: docs.outscraper.com/tags/yelp (yelp-search takes a Yelp search URL, yelp-biz an alias or id, yelp-reviews
# an id, limit, sort=date_desc), run asynchronously.
class outscraper:
    def _get(path, q):
        # Asynchronous, as the docs default: the request answers 202 with its results_location, polled every 5 s until
        # its status is no longer Pending (async=false hit the gateway's 300 s timeout on 06/12/2026). One answer: the
        # time runs from the request to its results.
        import time
        t0 = time.perf_counter()
        a = call("GET", f"https://api.app.outscraper.com/{path}", headers={"X-API-KEY": env()["OUTSCRAPER_API_KEY"]},
                 params={**q, "async": "true"})
        where = (a.get("json") or {}).get("results_location") if isinstance(a.get("json"), dict) else None
        polls = 0
        while where and time.perf_counter() - t0 < 1800:
            time.sleep(5)
            polls += 1
            r = call("GET", where, headers={"X-API-KEY": env()["OUTSCRAPER_API_KEY"]})
            if (r.get("json") or {}).get("status") != "Pending":
                a = r
                break
        a["seconds"] = round(time.perf_counter() - t0, 3)
        a["polls"] = polls
        return a

    def search(s, n, prev):
        return outscraper._get("yelp-search", {"query": yelp_search_url(s), "limit": 50}) if n == 0 else None

    # By the business's page: its alias or id, which the docs also list, answered the query alone, no business
    # (06/12/2026, 20 of 20 by alias; one by id).
    def get(b):
        return outscraper._get("yelp-biz", {"query": b["url"]})

    def reviews(b, n, prev):
        return outscraper._get("yelp-reviews", {"query": b["url"], "limit": 1000, "sort": "date_desc"}) if n == 0 else None


# Unwrangle: docs.unwrangle.com (getter: yelp_search, page of 10, 1 credit; yelp_detail by URL, 10 credits; yelp_reviews
# by biz_id, page of 10, sort_by DATE_DESC, 1 credit).
class unwrangle:
    def _get(q):
        return call("GET", "https://data.unwrangle.com/api/getter/", params={**q, "api_key": env()["UNWRANGLE_KEY"]})

    def search(s, n, prev):
        return unwrangle._get({"platform": "yelp_search", "search": s["query"], "location": s["location"], "page": n + 1})

    def get(b):
        return unwrangle._get({"platform": "yelp_detail", "url": b["url"]})

    def reviews(b, n, prev):
        return unwrangle._get({"platform": "yelp_reviews", "biz_id": b["id"], "page": n + 1, "sort_by": "DATE_DESC"})


# Apify: api-ninja/yelp-ultimate-scraper (the most used actor that searches, gets businesses and lists reviews; Store,
# 06/12/2026), run synchronously.
class apify:
    def _run(body):
        return call("POST", "https://api.apify.com/v2/acts/api-ninja~yelp-ultimate-scraper/run-sync-get-dataset-items",
                    params={"token": env()["APIFY_TOKEN"]}, json=body, timeout=600)

    def search(s, n, prev):
        return apify._run({"query": s["query"], "location": s["location"], "numberOfResults": 50}) if n == 0 else None

    def get(b):
        return apify._run({"businessUrl": [b["url"]], "details": "advanced"})

    def reviews(b, n, prev):
        return apify._run({"reviewsUrl": [b["url"]], "scrapeAllReviews": True, "reviewsSorting": "Newest_first"}) \
            if n == 0 else None


# Bright Data: Scraper API, Yelp businesses (gd_lgugwl0519h1p14rwk) and Yelp business reviews (gd_lgzhlu9323u3k24jkv),
# by URL, synchronous /datasets/v3/scrape; no search by term and location.
class brightdata:
    def _scrape(dataset, inputs):
        # The synchronous scrape answers 202 with a snapshot_id when the collection outlasts its window (06/12/2026,
        # about 60 s): the snapshot is then polled every 10 s until it is ready. The time runs from the request to the data.
        import time
        t0 = time.perf_counter()
        auth = {"Authorization": f"Bearer {env()['BRIGHTDATA_API_TOKEN']}"}
        a = call("POST", "https://api.brightdata.com/datasets/v3/scrape", timeout=600, headers=auth, json={"input": inputs},
                 params={"dataset_id": dataset, "notify": "false", "include_errors": "true", "format": "json"})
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

    def get(b):
        return brightdata._scrape("gd_lgugwl0519h1p14rwk", [{"url": b["url"]}])

    def reviews(b, n, prev):
        return brightdata._scrape("gd_lgzhlu9323u3k24jkv", [{"url": b["url"], "unrecommended_reviews": False,
                                                             "sort_by": "DATE_DESC"}]) if n == 0 else None


# lobstr.io: api.lobstr.io/v2 (yelp/businesses/search 1 credit a page of 20 since 8 December 2026, 5 a page of 10
# before; businesses/get 1, reviews/list 1 a page of 49), following `next`.
class lobstr:
    def _run(body):
        return call("POST", "https://api.lobstr.io/v2/run", headers={"Authorization": f"Bearer {env()['LOBSTR_API_KEY']}"},
                    json={"source": "yelp", **body})

    def _next(n, prev, first):
        if n == 0:
            return lobstr._run(first)
        nxt = ((prev or {}).get("json") or {}).get("next")
        if not nxt:
            return None
        return lobstr._run({k: v for k, v in nxt.items() if k != "source"})

    def search(s, n, prev):
        return lobstr._next(n, prev, {"operation": "businesses/search", "options": {"query": s["query"],
                                                                                    "location": s["location"]}})

    def get(b):
        return lobstr._run({"operation": "businesses/get", "options": {"business": b["id"]}})

    def reviews(b, n, prev):
        return lobstr._next(n, prev, {"operation": "reviews/list", "options": {"business": b["id"], "sort": "newest"}})


# Left out on 06/12/2026: Scrapingdog and ScrapeBadger (no credits left on our accounts, search only), Piloterr
# (our account suspended). Their adapters stay, for anyone who runs the test with a funded key.
ALL = {c.__name__: c for c in (yelp, serpapi, searchapi, hasdata, outscraper, unwrangle, apify, brightdata, lobstr)}
