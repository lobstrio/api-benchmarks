"""One class per API, each called as its own documentation says (read on 21 December 2026), with default settings
unless noted. Three jobs (inputs.json):
- first(): the first page of the hotel's reviews, newest first: each API's own page where it pages (lobstr.io 50,
  Wextractor 10, StayAPI 5), 10 reviews asked (the page of Expedia's own site) where it takes a number;
- every(): every review of the hotel, page after page (a generator of answers), where what the account already holds
  covers it; None otherwise (its cost is then estimated in report.py from the API's public price);
- activity(): the first page of the activity's reviews, None when the API has no call for an activity.
A method returns None when the API has no such call."""
import time
from common import INPUTS, call, env

ASKED = INPUTS["asked"]


def _j(a):
    j = a.get("json") if isinstance(a, dict) else None
    return j if isinstance(j, (dict, list)) else {}


def apify_run(actor, body, cap):
    """An actor run started, waited for, then its dataset read: the time runs from the request to the data. Each run
    is capped at `cap` dollars (Apify's maxTotalChargeUsd), so that no run can spend past what the free plan had left.
    The answer is the dataset's items, with the run's status and usage."""
    t0 = time.perf_counter()
    tok = {"token": env()["APIFY_TOKEN"]}
    a = call("POST", f"https://api.apify.com/v2/acts/{actor}/runs", params={**tok, "waitForFinish": 60,
                                                                             "maxTotalChargeUsd": cap}, json=body)
    run = _j(a).get("data") or {}
    while run.get("status") in ("READY", "RUNNING") and time.perf_counter() - t0 < 1800:
        r = call("GET", f"https://api.apify.com/v2/actor-runs/{run['id']}", params={**tok, "waitForFinish": 60})
        run = _j(r).get("data") or run
    if not run.get("defaultDatasetId"):
        a["seconds"] = round(time.perf_counter() - t0, 3)
        return a
    d = call("GET", f"https://api.apify.com/v2/datasets/{run['defaultDatasetId']}/items", params={**tok, "format": "json"})
    d["seconds"] = round(time.perf_counter() - t0, 3)
    d["run"] = {k: run.get(k) for k in ("id", "status", "statusMessage", "usageTotalUsd", "stats", "chargedEventCounts",
                                        "pricingInfo", "options")}
    return d


# lobstr.io: POST /v2/run, expedia/reviews/list 3.0.0 (place h15236 or a183589, sort newest), 50 reviews a page set by
# the operation; every review by following `next` until it is null. 5 credits a call since 3.1.0 (1 before).
class lobstr:
    def _run(options):
        return call("POST", "https://api.lobstr.io/v2/run", headers={"Authorization": f"Bearer {env()['LOBSTR_API_KEY']}"},
                    json={"source": "expedia", "operation": "reviews/list", "options": options})

    def first():
        return lobstr._run({"place": INPUTS["hotel"], "sort": "newest"})

    def every():
        options = {"place": INPUTS["hotel"], "sort": "newest"}
        while options:
            a = lobstr._run(options)
            yield a
            nxt = _j(a).get("next") if a["status"] == 200 else None
            options = nxt["options"] if nxt else None

    def activity():
        return lobstr._run({"place": INPUTS["activity"], "sort": "newest"})


# Outscraper: GET /expedia-reviews (docs.outscraper.com/endpoints/expedia-reviews): query (the hotel's address), limit
# 10, sort NEWEST_TO_OLDEST (its default, NEWEST_TO_OLDEST_BY_LANGUAGE, puts the reader's language first), run
# asynchronously as the docs default: 202 with a results_location, polled every 5 s. Every review: not run (the first
# 500 reviews of a month are free, the rest $3 per 1,000 on the card; the account held $0.20).
class outscraper:
    def _get(q):
        t0 = time.perf_counter()
        h = {"X-API-KEY": env()["OUTSCRAPER_API_KEY"]}
        a = call("GET", "https://api.app.outscraper.com/expedia-reviews", headers=h, params={**q, "async": "true"})
        where = _j(a).get("results_location") if isinstance(_j(a), dict) else None
        polls = 0
        while where and time.perf_counter() - t0 < 1800:
            time.sleep(5)
            polls += 1
            r = call("GET", where, headers=h)
            if _j(r).get("status") != "Pending":
                a = r
                break
        a["seconds"] = round(time.perf_counter() - t0, 3)
        a["polls"] = polls
        return a

    def first():
        return outscraper._get({"query": INPUTS["hotel_url"], "limit": ASKED, "sort": "NEWEST_TO_OLDEST"})

    def every():
        return None

    def activity():
        return outscraper._get({"query": INPUTS["activity_url"], "limit": ASKED, "sort": "NEWEST_TO_OLDEST"})


# Wextractor: GET /api/v1/reviews/expedia (wextractor.com/expedia): id (the hotel's number), offset (0, 10, 20...),
# auth_token; 10 reviews a request, newest first. An activity: no call (it takes a hotel's number, and an activity's
# number is another hotel's).
class wextractor:
    def _get(offset):
        return call("GET", "https://wextractor.com/api/v1/reviews/expedia",
                    params={"id": INPUTS["hotel_id"], "offset": offset, "auth_token": env()["WEXTRACTOR_API_KEY"]})

    def first():
        return wextractor._get(0)

    def every():
        offset = 0
        while True:
            a = wextractor._get(offset)
            yield a
            rs = _j(a).get("reviews") if a["status"] == 200 else None
            if not rs:
                return
            offset += 10

    def activity():
        return None


# StayAPI: GET /v1/expedia/hotel/reviews (api.stayapi.com/openapi.json): property_id, page (from 0), per_page 5 (its
# documented maximum and default), sort recent_desc (newest first; its default keeps Expedia's order); x-api-key.
# Every review: not run (5 reviews a request: 536 requests, past the 50 free ones). No activity call.
class stayapi:
    def _get(page, per_page=5):
        return call("GET", "https://api.stayapi.com/v1/expedia/hotel/reviews", headers={"x-api-key": env()["STAYAPI_API_KEY"]},
                    params={"property_id": INPUTS["hotel_id"], "page": page, "per_page": per_page, "sort": "recent_desc"})

    def first():
        return stayapi._get(0)

    def every():
        return None

    def activity():
        return None


# Apify, memo23/expedia-scraper (the most users of the Expedia review actors, in all and over 30 days): startUrls,
# maxItems 10, reviewSort newest (its default). includePropertyImages off: on by default, it bills $0.001 for each
# image of the hotel's gallery (100 to 300), which are not reviews. Activities: their pages, by its docs.
class apify_memo23:
    A = "memo23~expedia-scraper"

    def first():
        return apify_run(apify_memo23.A, {"startUrls": [INPUTS["hotel_url"]], "maxItems": ASKED, "reviewSort": "newest",
                                          "includePropertyImages": False}, cap=0.06)

    def every():
        return None

    def activity():
        return apify_run(apify_memo23.A, {"startUrls": [INPUTS["activity_url"]], "maxItems": ASKED,
                                          "reviewSort": "newest", "includePropertyImages": False}, cap=0.06)


# Apify, h_reviews/expedia-hotels-com-reviews-scraper (the old tri_angle actor, the most runs): startUrls,
# maxReviewsPerHotel 10, sortBy Most recent (its default is Most relevant). Activities: not in its docs, tried.
class apify_hreviews:
    A = "h_reviews~expedia-hotels-com-reviews-scraper"

    def first():
        return apify_run(apify_hreviews.A, {"startUrls": [{"url": INPUTS["hotel_url"]}], "maxReviewsPerHotel": ASKED,
                                            "sortBy": "Most recent"}, cap=0.03)

    def every():
        return None

    def activity():
        return apify_run(apify_hreviews.A, {"startUrls": [{"url": INPUTS["activity_url"]}], "maxReviewsPerHotel": ASKED,
                                            "sortBy": "Most recent"}, cap=0.03)


# Apify, factden/expedia-hotel-reviews-scraper: mode reviews, hotelUrls, maxReviewsPerHotel 10, sortBy newest (its
# default). Activities: not in its docs (hotels of Expedia Group's sites), tried.
class apify_factden:
    A = "factden~expedia-hotel-reviews-scraper"

    def first():
        return apify_run(apify_factden.A, {"mode": "reviews", "hotelUrls": [INPUTS["hotel_url"]],
                                           "maxReviewsPerHotel": ASKED, "sortBy": "newest"}, cap=0.05)

    def every():
        return None

    def activity():
        return apify_run(apify_factden.A, {"mode": "reviews", "hotelUrls": [INPUTS["activity_url"]],
                                           "maxReviewsPerHotel": ASKED, "sortBy": "newest"}, cap=0.05)


ALL = {c.__name__: c for c in (lobstr, outscraper, wextractor, stayapi, apify_memo23, apify_hreviews, apify_factden)}
