"""One class per API, each called as its own documentation says (read on 28 December 2026), with default settings:
search(s) is the first page of a search for homes for sale in a place (inputs.json); page(s, n, prev) is page n (from
1) for depth.py, None when the API has no further page. Adapted from the Zillow article test of 7 December 2026.
Zillow's own APIs are not here: MLS Listings and Public Records are "currently invite only", the Zestimates API is for
businesses with a commercial use, and none searches homes by place (zillowgroup.com/developers)."""
import json
from urllib.parse import quote
from common import call, env


def search_url(s):
    """The Zillow search page of a place, as a browser has it: its `searchQueryState` holds Zillow's id for the place, a
    map box around it, and Zillow's default order (the article test's search_url)."""
    state = {"pagination": {}, "isMapVisible": True, "mapBounds": s["bounds"], "regionSelection": [s["region"]],
             "filterState": {"sort": {"value": "globalrelevanceex"}}, "isListVisible": True,
             "usersSearchTerm": s["location"]}
    return "https://www.zillow.com/homes/for_sale/?searchQueryState=" + quote(json.dumps(state, separators=(",", ":")))


# lobstr.io: api.lobstr.io/v2, zillow/homes/search, 1 credit a call, a page of up to 41 homes; `next` is the following
# page's call (api.lobstr.io/v2/operations, its contract).
class lobstr:
    def _run(body):
        return call("POST", "https://api.lobstr.io/v2/run", headers={"Authorization": f"Bearer {env()['LOBSTR_API_KEY']}"},
                    json={"source": "zillow", **body})

    def search(s):
        return lobstr._run({"operation": "homes/search", "options": {"location": s["location"]}})

    def page(s, n, prev):
        if n == 1:
            return lobstr.search(s)
        nxt = ((prev or {}).get("json") or {}).get("next")
        return lobstr._run({k: v for k, v in nxt.items() if k != "source"}) if nxt else None


# Apify: maxcopell/zillow-scraper, the most used Zillow search Actor of Apify Store (9,001 users, 28/12/2026), run
# synchronously through run-sync-get-dataset-items. It takes a Zillow search URL (`searchUrls`, "must contain
# ?searchQueryState=") and returns every home of the search unless `resultsLimit` is set: 41, Zillow's first page.
class apify:
    def _run(s, limit):
        return call("POST", "https://api.apify.com/v2/acts/X46xKaa20oUA1fRiP/run-sync-get-dataset-items",
                    params={"token": env()["APIFY_TOKEN"]}, json={"searchUrls": [{"url": search_url(s)}],
                                                                  "resultsLimit": limit}, timeout=300)

    def search(s):
        return apify._run(s, 41)

    def page(s, n, prev):  # no pages: one run reads the search, up to its resultsLimit (depth.py sets it)
        return None


# HasData: Zillow Listing API (keyword, type, page), 10 credits a call (docs.hasdata.com/apis/zillow/listing).
class hasdata:
    def search(s):
        return hasdata.page(s, 1, None)

    def page(s, n, prev):
        if n > 1 and not (((prev or {}).get("json") or {}).get("pagination") or {}).get("nextPage"):
            return None
        return call("GET", "https://api.hasdata.com/scrape/zillow/listing",
                    params={"keyword": s["location"], "type": "forSale", "page": n},
                    headers={"x-api-key": env()["HASDATA_API_KEY"], "Content-Type": "application/json"})


# RealtyAPI: zillow.realtyapi.io/search/byaddress (location, listingStatus, page), 200 homes a page, 1 request a call
# (realtyapi.io/api/zillow).
class realtyapi:
    def search(s):
        return realtyapi.page(s, 1, None)

    def page(s, n, prev):
        if n > 1:
            info = (((prev or {}).get("json") or {}).get("pagesInfo") or {})
            if n > (info.get("totalPages") or 0):
                return None
        return call("GET", "https://zillow.realtyapi.io/search/byaddress",
                    params={"location": s["location"], "listingStatus": "For_Sale", "page": n},
                    headers={"x-realtyapi-key": env()["REALTYAPI_API_KEY"]})


# OpenWeb Ninja: Real-Time Zillow Data, /search (location, home_status, page), 1 request a call
# (openwebninja.com/api/real-time-zillow-data).
class openwebninja:
    def search(s):
        return openwebninja.page(s, 1, None)

    def page(s, n, prev):
        return call("GET", "https://api.openwebninja.com/realtime-zillow-data/search",
                    params={"location": s["location"], "home_status": "FOR_SALE", "page": n},
                    headers={"x-api-key": env()["OPENWEBNINJA_API_KEY"]})


# ZillAPI: api.zillapi.com/v1/listings, a search by map box, up to 50 homes, 1 credit a home (zillapi.com/api/listings).
# Left out of this run: our free account had 12 credits left on 28/12/2026, under one search's 41 to 50.
class zillapi:
    def search(s):
        b = s["bounds"]
        return call("GET", "https://api.zillapi.com/v1/listings", headers={"Authorization": f"Bearer {env()['ZILLAPI_API_KEY']}"},
                    params={"status": "for_sale", "bbox": f"{b['west']},{b['south']},{b['east']},{b['north']}",
                            "location": s["location"], "max_items": 50})

    def page(s, n, prev):
        return zillapi.search(s) if n == 1 else None


ALL = {c.__name__: c for c in (lobstr, apify, hasdata, realtyapi, openwebninja, zillapi)}
