"""One class per vendor, each called as its own documentation says (read on 7 December 2026), with default settings.
search(s, n, prev): page n of a search (None when the vendor has no further page); get(h): one home whole;
sold(s): the first page of a sold search. Zillow's own APIs are not here: MLS Listings and Public Records are invite
only, and the Zestimates API is for businesses with a commercial use (zillowgroup.com/developers, 07/12/2026)."""
import json, re, time
from urllib.parse import quote
from common import call, env


def search_url(s):
    """The Zillow search page of a place, as a browser has it: the vendors that take a search URL get this one. Its
    `searchQueryState` holds the region (Zillow's own id), its bounds, the order, and for a sold search Zillow's Sold
    filter, as zillow.com writes them."""
    fs = {"sort": {"value": "globalrelevanceex"}}
    if s.get("sold"):
        fs = {"sort": {"value": "days"}, "rs": {"value": True}, "fsba": {"value": False}, "fsbo": {"value": False},
              "nc": {"value": False}, "cmsn": {"value": False}, "auc": {"value": False}, "fore": {"value": False}}
    state = {"pagination": {}, "isMapVisible": True, "mapBounds": s["bounds"], "regionSelection": [s["region"]],
             "filterState": fs, "isListVisible": True, "usersSearchTerm": s["location"]}
    return f"https://www.zillow.com/{s['slug']}/{'sold/' if s.get('sold') else ''}?searchQueryState=" + \
        quote(json.dumps(state, separators=(",", ":")))


def bbox(s):
    b = s["bounds"]
    return f"{b['west']},{b['south']},{b['east']},{b['north']}"


# HasData: Zillow Listing Scraper (keyword, type, page) and Zillow Property Scraper (url), 10 credits a call
# (docs.hasdata.com/apis/zillow/listing, /property).
class hasdata:
    def _get(path, q):
        return call("GET", f"https://api.hasdata.com/scrape/zillow/{path}", params=q,
                    headers={"x-api-key": env()["HASDATA_API_KEY"], "Content-Type": "application/json"})

    def search(s, n, prev):
        return hasdata._get("listing", {"keyword": s["location"], "type": "sold" if s.get("sold") else "forSale",
                                        "page": n + 1})

    def get(h):
        return hasdata._get("property", {"url": h["url"]})

    def sold(s):
        return hasdata.search(s, 0, None)


# Apify: maxcopell/zillow-scraper (searchUrls, resultsLimit) and maxcopell/zillow-detail-scraper (startUrls), run
# synchronously through Apify's run-sync-get-dataset-items (apify.com/maxcopell/zillow-scraper, /zillow-detail-scraper).
class apify:
    def _run(actor, body):
        return call("POST", f"https://api.apify.com/v2/acts/{actor}/run-sync-get-dataset-items",
                    params={"token": env()["APIFY_TOKEN"]}, json=body, timeout=600)

    def search(s, n, prev):
        return apify._run("maxcopell~zillow-scraper", {"searchUrls": [{"url": search_url(s)}],
                                                       "resultsLimit": s["want"]}) if n == 0 else None

    def get(h):
        return apify._run("maxcopell~zillow-detail-scraper", {"startUrls": [{"url": h["url"]}]})

    def sold(s):
        return apify.search(s, 0, None)


# Bright Data: Scraper API, "Zillow properties listing information" (gd_lfqkr8wm13ixtbd8f5, our account's dataset
# list), by a home's URL, or discovered from a Zillow search URL; synchronous /datasets/v3/scrape, its snapshot polled
# when the collection outlasts the synchronous window.
class brightdata:
    DATASET = "gd_lfqkr8wm13ixtbd8f5"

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

    def search(s, n, prev):
        return brightdata._scrape([{"url": search_url(s)}], type="discover_new", discover_by="url",
                                  limit_per_input=s["want"]) if n == 0 else None

    def get(h):
        return brightdata._scrape([{"url": h["url"]}])

    def sold(s):
        return brightdata.search(s, 0, None)


# ZillAPI: api.zillapi.com/v1, a search by map box (a place's name alone is refused, its docs), up to 50 homes
# synchronously, 1 credit a home; a home by zpid, 1 credit (zillapi.com/api/listings/, /api/properties/).
class zillapi:
    def _get(path, q=None):
        return call("GET", f"https://api.zillapi.com/v1/{path}", params=q or {},
                    headers={"Authorization": f"Bearer {env()['ZILLAPI_API_KEY']}"})

    def search(s, n, prev):
        return zillapi._get("listings", {"status": "sold" if s.get("sold") else "for_sale", "bbox": bbox(s),
                                         "location": s["location"], "max_items": min(s["want"], 50)}) if n == 0 else None

    def get(h):
        return zillapi._get(f"properties/{h['zpid']}")

    def sold(s):
        return zillapi.search(s, 0, None)


# RealtyAPI: zillow.realtyapi.io, search by place (location, listingStatus, page: 200 homes a page, 5 pages) and a
# home by zpid (/pro/byzpid), 1 request a call (realtyapi.io/api/zillow).
class realtyapi:
    def _get(path, q):
        return call("GET", f"https://zillow.realtyapi.io/{path}", params=q,
                    headers={"x-realtyapi-key": env()["REALTYAPI_API_KEY"]})

    def search(s, n, prev):
        return realtyapi._get("search/byaddress", {"location": s["location"],
                                                   "listingStatus": "Sold" if s.get("sold") else "For_Sale",
                                                   "page": n + 1})

    def get(h):
        return realtyapi._get("pro/byzpid", {"zpid": h["zpid"]})

    def sold(s):
        return realtyapi.search(s, 0, None)


# OpenWeb Ninja: Real-Time Zillow Data, search (location, home_status, page) and property-details (zpid).
class openwebninja:
    def _get(path, q):
        return call("GET", f"https://api.openwebninja.com/realtime-zillow-data/{path}", params=q,
                    headers={"x-api-key": env()["OPENWEBNINJA_API_KEY"]})

    def search(s, n, prev):
        return openwebninja._get("search", {"location": s["location"],
                                            "home_status": "RECENTLY_SOLD" if s.get("sold") else "FOR_SALE",
                                            "page": n + 1})

    def get(h):
        return openwebninja._get("property-details", {"zpid": h["zpid"]})

    def sold(s):
        return openwebninja.search(s, 0, None)


# lobstr.io: api.lobstr.io/v2, zillow/homes/search (1 credit a page of 41, following `next`) and zillow/homes/get
# (1 credit a home).
class lobstr:
    def _run(body):
        return call("POST", "https://api.lobstr.io/v2/run", headers={"Authorization": f"Bearer {env()['LOBSTR_API_KEY']}"},
                    json={"source": "zillow", **body})

    def search(s, n, prev):
        if n == 0:
            opts = {"location": s["location"], **({"status": "sold"} if s.get("sold") else {})}
            return lobstr._run({"operation": "homes/search", "options": opts})
        nxt = ((prev or {}).get("json") or {}).get("next")
        return lobstr._run({k: v for k, v in nxt.items() if k != "source"}) if nxt else None

    def get(h):
        return lobstr._run({"operation": "homes/get", "options": {"home": h["zpid"]}})

    def sold(s):
        return lobstr.search(s, 0, None)


ALL = {c.__name__: c for c in (hasdata, apify, brightdata, zillapi, realtyapi, openwebninja, lobstr)}


def zpid_of(x):
    """A home's zpid, whatever the vendor calls it: zpid, a numeric id, or the number before _zpid in its URL."""
    for k in ("zpid", "id"):
        v = x.get(k)
        if isinstance(v, int) or (isinstance(v, str) and v.isdigit()):
            return str(v)
    for k in ("url", "detailUrl", "propertyUrl", "hdpUrl", "link"):
        m = re.search(r"/(\d+)_zpid", str(x.get(k) or ""))
        if m:
            return m.group(1)
