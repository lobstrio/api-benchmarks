"""Apify: an Actor of Apify Store, run synchronously for a first page (POST /v2/acts/<actor>/run-sync-get-dataset-items:
one call, the run and its rows), by its id. An Actor takes no page: its depth is one run, started (POST
/v2/acts/<actor>/runs), waited for, and its rows read; its cost read from the run's charged events. Those calls follow
no redirect, whatever the operation's setting."""
import time
from engine.http import call, key
from engine import read
from engine.read import d, l

BASE = "https://api.apify.com/v2"
KEY = "APIFY_TOKEN"


def _token():
    return {"token": key(KEY)}


def sync(actor, body, timeout, **params):
    return call("POST", f"{BASE}/acts/{actor}/run-sync-get-dataset-items", params={**_token(), **params}, json=body,
                timeout=timeout)


def started(actor, body, timeout=60, every=10, wait=None, poll_timeout=60, most=None, items_timeout=120, items_params=None,
            **params):
    """A run started, waited for (read every `every` seconds, or held `wait` seconds by Apify, for `most` seconds at
    most), then its rows: (the start's answer, the run, its rows, the seconds it all took)."""
    t0 = time.perf_counter()
    a = call("POST", f"{BASE}/acts/{actor}/runs", params={**_token(), **params}, json=body, timeout=timeout,
             follow_redirects=False)
    run = d(d(a["json"]).get("data"))
    while run.get("status") in ("READY", "RUNNING") and (most is None or time.perf_counter() - t0 < most):
        time.sleep(every)
        r = call("GET", f"{BASE}/actor-runs/{run['id']}", params={**_token(), **({"waitForFinish": wait} if wait else {})},
                 timeout=poll_timeout, follow_redirects=False)
        run = d(d(r["json"]).get("data")) or run
    items = []
    if run.get("defaultDatasetId"):
        items = l(call("GET", f"{BASE}/datasets/{run['defaultDatasetId']}/items", params={**_token(), **(items_params or {})},
                       timeout=items_timeout, follow_redirects=False)["json"])
    return a, run, items, round(time.perf_counter() - t0, 3)


def again(run, timeout=60):
    """The run read again (its charged events can trail its rows for a few seconds after it ends)."""
    r = call("GET", f"{BASE}/actor-runs/{run['id']}", params=_token(), timeout=timeout, follow_redirects=False)
    return d(d(r["json"]).get("data")) or run


def usage():
    a = call("GET", f"{BASE}/users/me/limits", params=_token(), timeout=30, follow_redirects=False)
    return d(d(d(a["json"]).get("data")).get("current")).get("monthlyUsageUsd")


def balance():
    a = d(d(call("GET", f"{BASE}/users/me/limits", params=_token(), timeout=30)["json"]).get("data"))
    return {"usd_used_this_cycle": d(a.get("current")).get("monthlyUsageUsd"),
            "usd_limit": d(a.get("limits")).get("maxMonthlyUsageUsd")}


class google_maps_places_search:
    """compass/crawler-google-places (nwua9Gu5YrADL7ZDj): the search's words around the point (3 km), 20 places,
    language en. Its depth: one Google Maps search URL, no place cap: the Actor reads the search's list and stops at
    300 (its docs)."""
    ACTOR = "nwua9Gu5YrADL7ZDj"

    def search(s):
        return sync(google_maps_places_search.ACTOR, {
            "searchStringsArray": [s["query"]],
            "customGeolocation": {"type": "Point", "coordinates": [s["lng"], s["lat"]], "radiusKm": 3},
            "maxCrawledPlacesPerSearch": 20, "language": "en"}, timeout=300)

    def depth(s, left=None):
        url = f"https://www.google.com/maps/search/{s['query'].replace(' ', '+')}/@{s['lat']},{s['lng']},{s['zoom']}z?hl=en"
        a, run, items, seconds = started(google_maps_places_search.ACTOR, {"startUrls": [{"url": url}], "language": "en"})
        ids = [x.get("placeId") for x in items]
        return {"ids": ids, "calls": 1, "stop": f"run {str(run.get('status')).lower()}",
                "log": [{"page": 1, "status": run.get("status"), "seconds": seconds, "places": len(ids),
                         "usd": run.get("usageTotalUsd"), "stats": run.get("stats"), "url": url}]}

    def records(j):
        out = []
        for r in j or []:
            loc = r.get("location") or {}
            out.append({"id": r.get("placeId"), "data_id": r.get("fid"), "name": r.get("title"),
                        "categories": r.get("categories") or r.get("categoryName"), "address": r.get("address"),
                        "coordinates": loc.get("lat") is not None, "lat": loc.get("lat"), "lng": loc.get("lng"),
                        "rating_v": r.get("totalScore"), "count_v": r.get("reviewsCount"), "phone": r.get("phone"),
                        "website": r.get("website"),
                        "rating": r.get("totalScore") is not None and r.get("reviewsCount") is not None,
                        "hours": read.hours(r.get("openingHours"))})
        return out


class youtube_videos_search:
    """streamers/youtube-scraper (h7sDV53CddomktSi5), the YouTube Actor with the most users (233,849, 20,170 in the last
    30 days on 28 December 2026): searchQueries with maxResults 20 (a page). Its depth: one run with maxResults 80, the
    most a $1 depth budget buys at its price on our plan ($0.004 a video, 3 searches), a floor. Pay per video."""
    ACTOR = "h7sDV53CddomktSi5"

    def search(s):
        return sync(youtube_videos_search.ACTOR, {"searchQueries": [s["query"]], "maxResults": 20}, timeout=600)

    def depth(s, left=None):
        a = sync(youtube_videos_search.ACTOR, {"searchQueries": [s["query"]], "maxResults": 80}, timeout=900)
        ids = [r["id"] for r in youtube_videos_search.records(a["json"])] if a["status"] in (200, 201) else []
        return {"ids": ids, "calls": 1, "stop": "maxResults 80" if len(ids) >= 80 else f"status {a['status']}",
                "log": [{"page": 1, "status": a["status"], "seconds": a["seconds"], "videos": len(ids)}]}

    def records(j):
        items = j if isinstance(j, list) else []
        return [{"id": x.get("id")} for x in items if isinstance(x, dict) and x.get("id") and x.get("type", "video") == "video"]

    def shorts(j):
        return sum(1 for x in j if isinstance(x, dict) and x.get("type") == "shorts") if isinstance(j, list) else 0


class amazon_products_search:
    """junglee/amazon-crawler (BG3WDrGdteHgZgbPK), "Amazon Product Scraper", the most used Amazon Actor of Apify Store
    (39,366 users on 28 December 2026): the search's link, its first page (maxSearchPagesPerStartUrl 1), the search's
    own records (scrapeProductDetails off). Charged per result."""
    ACTOR = "BG3WDrGdteHgZgbPK"

    def search(s):
        return sync(amazon_products_search.ACTOR, {
            "categoryOrProductUrls": [{"url": "https://www.amazon.com/s?k=" + s["query"].replace(" ", "+")}],
            "maxSearchPagesPerStartUrl": 1, "maxItemsPerStartUrl": 100, "scrapeProductDetails": False}, timeout=320)

    def records(j):
        return read.products((r, r.get("isSponsored")) for r in (j if isinstance(j, list) else []))


class zillow_homes_search:
    """maxcopell/zillow-scraper (X46xKaa20oUA1fRiP), the most used Zillow search Actor of Apify Store (9,001 users,
    28/12/2026). It takes a Zillow search URL (`searchUrls`, "must contain ?searchQueryState=") and returns every home
    of the search unless `resultsLimit` is set: 41, Zillow's first page. Its depth: one run up to 410 homes (the others'
    10 pages of 41), its charge capped by maxTotalChargeUsd at what is left of the budget, at the $0.0023 a home the
    Actor charges on Apify's free plan (its runs' chargedEventCounts)."""
    ACTOR = "X46xKaa20oUA1fRiP"
    LIMIT, USD_A_HOME = 410, 0.0023

    def search_url(s):
        """The Zillow search page of a place, as a browser has it: its `searchQueryState` holds Zillow's id for the
        place, a map box around it, and Zillow's default order (the article test's search_url)."""
        import json
        from urllib.parse import quote
        state = {"pagination": {}, "isMapVisible": True, "mapBounds": s["bounds"], "regionSelection": [s["region"]],
                 "filterState": {"sort": {"value": "globalrelevanceex"}}, "isListVisible": True,
                 "usersSearchTerm": s["location"]}
        return "https://www.zillow.com/homes/for_sale/?searchQueryState=" + quote(json.dumps(state, separators=(",", ":")))

    def search(s):
        return sync(zillow_homes_search.ACTOR, {"searchUrls": [{"url": zillow_homes_search.search_url(s)}],
                                                 "resultsLimit": 41}, timeout=300)

    def depth(s, left):
        z = zillow_homes_search
        before = usage()
        a, run, items, seconds = started(z.ACTOR, {"searchUrls": [{"url": z.search_url(s)}], "resultsLimit": z.LIMIT}, every=5,
                                         maxTotalChargeUsd=round(left, 2))
        ids = [str(x["zpid"]) for x in items if isinstance(x, dict) and x.get("zpid")]
        stop = f"resultsLimit {z.LIMIT}" if len(ids) >= z.LIMIT else \
            ("end of the search" if run.get("status") == "SUCCEEDED" else f"run {str(run.get('status')).lower()}")
        return {"ids": ids, "calls": 1, "stop": stop,
                "log": [{"page": 1, "status": run.get("status"), "seconds": seconds, "homes": len(ids), "items": len(items),
                         "run_usd": run.get("usageTotalUsd"), "charged": run.get("chargedEventCounts"),
                         "account_usd_before": before, "account_usd_after": usage(),
                         "usd": round(len(ids) * z.USD_A_HOME, 4)}]}

    def records(j):
        return read.homes((x.get("zpid"), x) for x in j if isinstance(x, dict) and x.get("zpid")) if isinstance(j, list) else []


class ebay_listings_search:
    """memo23/ebay-search-scraper-ppe (gMpyLo1gOJVKTz8p5), the most used eBay Actor of the last 30 days that searches
    live listings (414 users on 28 December 2026): searchQuery with its defaults (marketplace ebay.com, mode active,
    sort best_match), two settings changed: maxItems 60, eBay's first page (its default, 1,000, reads the whole
    search), and detailedItems off, so that it returns the search's cards as the other APIs do. Billed per row (fast
    item, $0.003) and per run (Actor start, $0.02). Its depth: one run, maxItems 600 (eBay's 10 pages of 60), at most
    $1.85 a run."""
    ACTOR = "gMpyLo1gOJVKTz8p5"
    PRICES = {"fast-item": 0.003, "apify-actor-start": 0.02}  # the Actor's events, the free plan's prices

    def search(s):
        return sync(ebay_listings_search.ACTOR, {"searchQuery": s["query"], "maxItems": 60, "detailedItems": False},
                    timeout=320, maxTotalChargeUsd=0.5)

    def cost(charged):
        return round(sum(ebay_listings_search.PRICES.get(e, 0) * n for e, n in (charged or {}).items()), 4)

    def depth(s, left=None):
        e = ebay_listings_search
        t0 = time.perf_counter()
        a, run, items, _ = started(e.ACTOR, {"searchQuery": s["query"], "maxItems": 600, "detailedItems": False},
                                         timeout=120, every=0, wait=60, poll_timeout=120, most=1800, items_timeout=300,
                                         items_params={"format": "json"}, maxTotalChargeUsd=1.85, waitForFinish=60)
        got = e.records(items)
        # A run's charged events can trail its rows for a few seconds after it ends (417 of 600 on the first read
        # here): the run read again until they count its rows.
        for _ in range(12):
            if (run.get("chargedEventCounts") or {}).get("fast-item", 0) >= len(items) or not run.get("id"):
                break
            time.sleep(5)
            run = again(run)
        log = {"page": 1, "status": 200 if run.get("status") == "SUCCEEDED" and got else run.get("status") or a["status"],
               "seconds": round(time.perf_counter() - t0, 3), "listings": len(got), "run_id": run.get("id"), "run_status": run.get("status"),
               "charged": run.get("chargedEventCounts"), "usd": e.cost(run.get("chargedEventCounts"))}
        if not got:
            log["error"] = (run.get("statusMessage") or a["text"] or str(a["json"]))[:200]
        ids = [r["id"] for r in got if r["id"]]
        return {"ids": ids, "calls": 1, "stop": "maxItems 600" if len(ids) >= 600 else f"run {str(run.get('status')).lower()}",
                "log": [log]}

    def records(j):
        return read.listings((str(r.get("itemId") or "") or read.ebay_item(r.get("url")), r.get("priceValue") or r.get("price"))
                             for r in l(j) if isinstance(r, dict) and (r.get("itemId") or read.ebay_item(r.get("url"))))
