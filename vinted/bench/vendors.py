"""One class per API, each called as its own documentation says (read on 20 December 2026), with default settings
unless noted. Three jobs (inputs.json), all on vinted.co.uk:
- search(q): the first page of a search for q, in Vinted's default order (relevance) where the API takes an order,
  96 items asked for (Vinted's own page) where the API takes a page size;
- item(id, url): one item whole;
- reviews(member): the first answer for a member's reviews, 20 asked for where the API takes a number.
A method returns None when the API has no such call on vinted.co.uk."""
import json, time
from common import ROOT, call, env

INPUTS = json.loads((ROOT / "inputs.json").read_text())


def _j(a):
    j = a.get("json") if isinstance(a, dict) else None
    return j if isinstance(j, (dict, list)) else {}


def apify_run(actor, body):
    """An actor run started, waited for, then its dataset read: the time runs from the request to the data. The answer
    is the dataset's items, with the run's status and usage."""
    t0 = time.perf_counter()
    tok = {"token": env()["APIFY_TOKEN"]}
    a = call("POST", f"https://api.apify.com/v2/acts/{actor}/runs", params={**tok, "waitForFinish": 60}, json=body)
    run = (_j(a) or {}).get("data") or {}
    while run.get("status") in ("READY", "RUNNING") and time.perf_counter() - t0 < 1800:
        r = call("GET", f"https://api.apify.com/v2/actor-runs/{run['id']}", params={**tok, "waitForFinish": 60})
        run = (_j(r) or {}).get("data") or run
    if not run.get("defaultDatasetId"):
        a["seconds"] = round(time.perf_counter() - t0, 3)
        return a
    d = call("GET", f"https://api.apify.com/v2/datasets/{run['defaultDatasetId']}/items", params={**tok, "format": "json"})
    d["seconds"] = round(time.perf_counter() - t0, 3)
    d["run"] = {k: run.get(k) for k in ("id", "status", "statusMessage", "usageTotalUsd", "stats", "chargedEventCounts")}
    return d


# lobstr.io: POST /v2/run, vinted/items/search (query, country GB), vinted/items/get (item, country GB),
# vinted/reviews/list (member, country GB). 96 items and 20 reviews a page, set by the operations.
class lobstr:
    def _run(operation, options):
        return call("POST", "https://api.lobstr.io/v2/run", headers={"Authorization": f"Bearer {env()['LOBSTR_API_KEY']}"},
                    json={"source": "vinted", "operation": operation, "options": options})

    def search(q):
        return lobstr._run("items/search", {"query": q, "country": "GB"})

    def item(id, url):
        return lobstr._run("items/get", {"item": id, "country": "GB"})

    def reviews(member):
        return lobstr._run("reviews/list", {"member": member, "country": "GB"})


# Scrappa: GET /api/vinted/item-details (item_id, country GB); X-API-KEY. Its search takes no GB (its own docs: the
# United Kingdom is "currently unsupported"), and it has no reviews call.
class scrappa:
    def search(q):
        return None

    def item(id, url):
        return call("GET", "https://scrappa.co/api/vinted/item-details", headers={"X-API-KEY": env()["SCRAPPA_API_KEY"]},
                    params={"item_id": id, "country": "GB"})

    def reviews(member):
        return None


# ReefAPI: POST /vinted/v1/catalog_search (query, tld co.uk, order relevance, per_page 96), /item_detail (id, tld
# co.uk), /seller_feedback (id, tld co.uk, per_page 20); x-api-key. Logins are left out unless include_pii (default).
class reefapi:
    def _post(action, body):
        return call("POST", f"https://api.reefapi.com/vinted/v1/{action}", headers={"x-api-key": env()["REEFAPI_API_KEY"]},
                    json={**body, "tld": "co.uk"})

    def search(q):
        return reefapi._post("catalog_search", {"query": q, "order": "relevance", "per_page": 96, "page": 1})

    def item(id, url):
        return reefapi._post("item_detail", {"id": id})

    def reviews(member):
        return reefapi._post("seller_feedback", {"id": member, "per_page": 20, "page": 1})


# SellerComps: GET /vinted/listings (keyword, market uk, sortBy relevance, page 1: 96 listings a page), /vinted/item
# (itemId, market uk); Bearer key. No reviews call.
class sellercomps:
    def _get(path, q):
        return call("GET", f"https://api.sellercomps.com/vinted/{path}", params=q,
                    headers={"Authorization": f"Bearer {env()['SELLERCOMPS_API_KEY']}"})

    def search(q):
        return sellercomps._get("listings", {"keyword": q, "market": "uk", "sortBy": "relevance", "page": 1})

    def item(id, url):
        return sellercomps._get("item", {"itemId": id, "market": "uk"})

    def reviews(member):
        return None


# RapidAPI, "Vinted API" by Pinto Studio (vinted-api3, the most subscribed Vinted API there with a working service
# level): GET /search (query, country uk, perPage 96; no order), /description (productId, country uk),
# /seller-feedback (sellerId, country uk, perPage 20); x-rapidapi-key and -host.
class rapidapi:
    HOST = "vinted-api3.p.rapidapi.com"

    def _get(path, q):
        return call("GET", f"https://{rapidapi.HOST}/{path}", params={**q, "country": "uk"},
                    headers={"x-rapidapi-key": env()["RAPIDAPI_KEY"], "x-rapidapi-host": rapidapi.HOST})

    def search(q):
        return rapidapi._get("search", {"query": q, "page": 1, "perPage": 96})

    def item(id, url):
        return rapidapi._get("description", {"productId": id})

    def reviews(member):
        return rapidapi._get("seller-feedback", {"sellerId": member, "page": 1, "perPage": 20})


# Apify, epicscrapers/vinted-search-scraper (the most used Vinted actor, in all and over the last 30 days): keywords,
# country gb, sortBy relevance (its default is newest_first), maxProducts 96; an item by its address; a member's
# address with includeSellerReviews (maxSellerReviews 20, its default), one product.
class apify_epic:
    A = "epicscrapers~vinted-search-scraper"

    def search(q):
        return apify_run(apify_epic.A, {"keywords": [q], "country": "gb", "sortBy": "relevance", "maxProducts": 96})

    def item(id, url):
        return apify_run(apify_epic.A, {"startUrls": [{"url": url}], "country": "gb", "maxProducts": 1})

    def reviews(member):
        return apify_run(apify_epic.A, {"startUrls": [{"url": INPUTS["member_url"]}], "country": "gb", "maxProducts": 1,
                                        "includeSellerReviews": True, "maxSellerReviews": 20})


# Apify, topapi/vinted-scraper (the most runs of the last 30 days, and the other actor that reads reviews one by
# one): searchQueries, country uk, order relevance (its default), maxItems 96; itemIds; sellerIds with
# includeSellerReviews (maxReviewsPerSeller 20, its default), one closet listing.
class apify_topapi:
    A = "topapi~vinted-scraper"

    def search(q):
        return apify_run(apify_topapi.A, {"searchQueries": [q], "country": "uk", "maxItems": 96})

    def item(id, url):
        return apify_run(apify_topapi.A, {"itemIds": [id], "country": "uk", "maxItems": 1})

    def reviews(member):
        return apify_run(apify_topapi.A, {"sellerIds": [member], "country": "uk", "maxSellerItems": 1, "maxItems": 1,
                                          "includeSellerReviews": True, "maxReviewsPerSeller": 20})


# Bright Data: Scraper API, dataset "Vinted - Global" (gd_mk25b4rw17kwn6eb9p), collect by an item's address;
# /datasets/v3/scrape, its snapshot polled when the collection outlasts the synchronous window. Its "Discovery by
# search" publishes no inputs: its API asks for keyword and domain (its validation error of 20 December 2026). No reviews.
class brightdata:
    DS = "gd_mk25b4rw17kwn6eb9p"

    def _scrape(inputs, **params):
        t0 = time.perf_counter()
        auth = {"Authorization": f"Bearer {env()['BRIGHTDATA_API_TOKEN']}"}
        a = call("POST", "https://api.brightdata.com/datasets/v3/scrape", timeout=600, headers=auth, json={"input": inputs},
                 params={"dataset_id": brightdata.DS, "notify": "false", "include_errors": "true", "format": "json", **params})
        snap = (_j(a) or {}).get("snapshot_id") if a["status"] == 202 else None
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
        return brightdata._scrape([{"keyword": q, "domain": INPUTS["site"]}], type="discover_new", discover_by="keyword",
                                  limit_per_input=96)

    def item(id, url):
        return brightdata._scrape([{"url": url}])

    def reviews(member):
        return None


ALL = {c.__name__: c for c in (lobstr, scrappa, reefapi, sellercomps, rapidapi, apify_epic, apify_topapi,
                               brightdata)}
