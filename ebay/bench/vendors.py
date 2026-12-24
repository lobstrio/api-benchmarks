"""One class per API, each called as its own documentation says (read on 23 December 2026), with default settings
unless noted. Jobs (inputs.json):
- A_com, A_de: search(job), the first page of "lego 75192" on ebay.com, then on ebay.de;
- B: listing(job), one listing on ebay.com (inputs.json `listing`, taken from lobstr.io's answer to A_com at run time);
- C: profile(job), then feedback(job), the seller omaha-bricks on ebay.com and the first page of its feedback;
- C_all: feedback_all(job[, prev]), every page of that feedback, for APIs where the whole crawl costs under $1;
- D: sold(job), the first page of "lego 75192" listings sold on ebay.com in the last 30 days.
Each method makes one call and returns its answer. A step an API does not offer is NOT_OFFERED (not attempted); a step
the answer of another step already holds is IN_PROFILE. eBay's own APIs are not called."""
import time, urllib.parse
from common import INPUTS, call, env

NOT_OFFERED = "not offered"
IN_PROFILE = "in the profile's call"
I = INPUTS
Q = I["query"]
SELLER = I["seller"]


def _j(a):
    j = a.get("json") if isinstance(a, dict) else None
    return j if isinstance(j, (dict, list)) else {}


def item_url(job):
    return f"https://www.{job['site']}/itm/{I['listing']}"


# lobstr.io: POST /v2/run, source ebay. listings/search 1.2.0 (query, country US or DE; status sold and sort
# ended_recently for D), listings/get 1.0.0 (listing), sellers/get 1.0.0 (seller), reviews/list 1.0.0 (seller; its
# `next` is the following page, followed as it is). 1 credit a call, stated in each answer (cost.credits).
class lobstr:
    def _run(operation, options):
        return call("POST", "https://api.lobstr.io/v2/run", headers={"Authorization": f"Bearer {env()['LOBSTR_API_KEY']}"},
                    json={"source": "ebay", "operation": operation, "options": options})

    def search(job):
        return lobstr._run("listings/search", {"query": Q, "country": job["country"]})

    def listing(job):
        return lobstr._run("listings/get", {"listing": I["listing"], "country": job["country"]})

    def profile(job):
        return lobstr._run("sellers/get", {"seller": SELLER, "country": job["country"]})

    def feedback(job):
        return lobstr._run("reviews/list", {"seller": SELLER, "country": job["country"]})

    def feedback_all(job, prev=None):
        """The first page, then each answer's `next` as it is; None when there is no next page."""
        if prev is None:
            return lobstr.feedback(job)
        n = _j(prev).get("next")
        if not n:
            return None
        if "operation" in n:
            return lobstr._run(n["operation"].split("/", 1)[-1] if n["operation"].startswith("ebay/") else n["operation"],
                               n.get("options") or {})
        return lobstr._run("reviews/list", n)

    def sold(job):
        return lobstr._run("listings/search", {"query": Q, "country": job["country"], "status": "sold",
                                                "sort": "ended_recently"})


# SerpApi: GET /search, engine ebay (_nkw, ebay_domain), ebay_product (product_id: the item number), ebay_seller
# (seller_id, type store, as omaha-bricks has an eBay store; its docs: feedback "Only available for 'user' sellers", so
# the feedback step is the same call with type user, whose answer holds a sample of feedback comments, no paging).
# Sold: "The Sold and Complete options are
# deprecated and no longer supported" (its docs, 02/10/2026): one call with show_only=Sold, its former value, to show
# what it answers. 1 search a call.
class serpapi:
    def _get(q):
        return call("GET", "https://serpapi.com/search", params={**q, "api_key": env()["SERPAPI_API_KEY"]})

    def search(job):
        return serpapi._get({"engine": "ebay", "_nkw": Q, "ebay_domain": job["site"]})

    def listing(job):
        return serpapi._get({"engine": "ebay_product", "product_id": I["listing"], "ebay_domain": job["site"]})

    def profile(job):
        return serpapi._get({"engine": "ebay_seller", "seller_id": SELLER, "type": "store", "ebay_domain": job["site"]})

    def feedback(job):
        return serpapi._get({"engine": "ebay_seller", "seller_id": SELLER, "type": "user", "ebay_domain": job["site"]})

    feedback_all = NOT_OFFERED

    def sold(job):
        return serpapi._get({"engine": "ebay", "_nkw": Q, "ebay_domain": job["site"], "show_only": "Sold"})


# SearchApi.io: GET /api/v1/search, engine ebay_search (q, ebay_domain), ebay_product (item_id), ebay_seller
# (username); Bearer key. Its seller answer gives feedback counts, no feedback entries: feedback not offered. Sold:
# "the sold_listings and completed_listings filters are no longer supported" (its docs, since 23/07/2026): one call
# with filters=sold_listings to show what it answers. 1 search a call.
class searchapi:
    def _get(q):
        return call("GET", "https://www.searchapi.io/api/v1/search", params=q,
                    headers={"Authorization": f"Bearer {env()['SEARCHAPI_API_KEY']}"})

    def search(job):
        return searchapi._get({"engine": "ebay_search", "q": Q, "ebay_domain": job["site"]})

    def listing(job):
        return searchapi._get({"engine": "ebay_product", "item_id": I["listing"], "ebay_domain": job["site"]})

    def profile(job):
        return searchapi._get({"engine": "ebay_seller", "username": SELLER, "ebay_domain": job["site"]})

    feedback = NOT_OFFERED
    feedback_all = NOT_OFFERED

    def sold(job):
        return searchapi._get({"engine": "ebay_search", "q": Q, "ebay_domain": job["site"], "filters": "sold_listings"})


# ScraperAPI structured eBay endpoints: /structured/ebay/search/v2 (query, tld com or de, country_code us or de),
# /structured/ebay/product (product_id, tld, country_code); api_key. Sold: show_only=sold_items, still documented.
# No seller call (seller_id is a search filter). 5 credits an eBay call.
class scraperapi:
    CC = {"ebay.com": ("com", "us"), "ebay.de": ("de", "de")}

    def _get(path, q):
        return call("GET", f"https://api.scraperapi.com/structured/ebay/{path}", params={**q, "api_key": env()["SCRAPERAPI_API_KEY"]})

    def search(job):
        tld, cc = scraperapi.CC[job["site"]]
        return scraperapi._get("search/v2", {"query": Q, "tld": tld, "country_code": cc})

    def listing(job):
        tld, cc = scraperapi.CC[job["site"]]
        return scraperapi._get("product", {"product_id": I["listing"], "tld": tld, "country_code": cc})

    profile = NOT_OFFERED
    feedback = NOT_OFFERED
    feedback_all = NOT_OFFERED

    def sold(job):
        tld, cc = scraperapi.CC[job["site"]]
        return scraperapi._get("search/v2", {"query": Q, "tld": tld, "country_code": cc, "show_only": "sold_items"})


# Bright Data, eBay Scraper API (dataset gd_ltr9mjt81n0zzdk1fb): discover_by_keywords (keywords; country DE for
# ebay.de, left out for ebay.com), capped at 60 records (limit_per_input: a first page of eBay's 60; uncapped it reads
# the whole search, a record billed each), and collect_by_url (the listing's address). /datasets/v3/scrape, its
# snapshot polled every 10 s when it outlasts the synchronous window. Each record billed. Its records carry is_sold and
# sold_date fields, but it has no sold filter, no seller profile and no feedback call (seller fields sit inside a
# listing's record): those steps are not offered.
class brightdata:
    DS = "gd_ltr9mjt81n0zzdk1fb"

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
        a["snapshot_id"] = snap
        return a

    def search(job):
        i = {"keywords": Q}
        if job["site"] != "ebay.com":
            i["country"] = job["country"]
        return brightdata._scrape([i], type="discover_new", discover_by="keywords", limit_per_input=60)

    def listing(job):
        return brightdata._scrape([{"url": item_url(job)}])

    profile = NOT_OFFERED
    feedback = NOT_OFFERED
    feedback_all = NOT_OFFERED
    sold = NOT_OFFERED


def apify_run(actor, body, **opts):
    """An actor run started, waited for, then its dataset read: the time runs from the request to the data. The answer
    is the dataset's items, with the run's status and usage. maxTotalChargeUsd caps what one run may charge."""
    t0 = time.perf_counter()
    tok = {"token": env()["APIFY_TOKEN"]}
    a = call("POST", f"https://api.apify.com/v2/acts/{actor}/runs", params={**tok, "waitForFinish": 60,
             "maxTotalChargeUsd": 1.5, **opts}, json=body)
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


# Apify, caffein.dev/ebay-sold-listings (the most used eBay actor of the last 30 days, a sold specialist): keywords for
# D with its defaults (ebaySite ebay.com, daysToScrape 30, count 100, sortOrder endedRecently,
# includeCompletedListings true); itemUrls for B (one record per item). No active search, no seller profile, no
# feedback. It bills each result row.
class apify_caffein:
    A = "caffein.dev~ebay-sold-listings"

    search = NOT_OFFERED

    def listing(job):
        return apify_run(apify_caffein.A, {"itemUrls": [item_url(job)]})

    profile = NOT_OFFERED
    feedback = NOT_OFFERED
    feedback_all = NOT_OFFERED

    def sold(job):
        return apify_run(apify_caffein.A, {"keywords": [Q]})


# Apify, memo23/ebay-search-scraper-ppe: searchQuery with marketplace and maxItems 60 (a first page; its default is
# 1,000), mode active, detailedItems left on (its default: each listing's page read, billed as a detail row); startUrls
# with the listing's address for B; feedbackProfiles for C (maxItems 25, eBay's feedback page) and C_all (its default
# maxItems, 1,000); mode sold with soldWithinDays 30 and maxItems 60 for D. Its proxy setting applies on Apify's free
# plan only (this account's): RESIDENTIAL, the marketplace's country, as its input says (US is its default, DE set for
# ebay.de). No seller-profile call. It bills each row by kind (detail, fast or sold, feedback review, sold summary).
class apify_memo23:
    A = "memo23~ebay-search-scraper-ppe"

    def _proxy(country):
        return {"useApifyProxy": True, "apifyProxyGroups": ["RESIDENTIAL"], "apifyProxyCountry": country}

    def search(job):
        b = {"searchQuery": Q, "marketplace": job["site"], "maxItems": 60}
        if job["country"] != "US":
            b["proxy"] = apify_memo23._proxy(job["country"])
        return apify_run(apify_memo23.A, b)

    def listing(job):
        return apify_run(apify_memo23.A, {"startUrls": [{"url": item_url(job)}]})

    profile = NOT_OFFERED

    def feedback(job):
        return apify_run(apify_memo23.A, {"feedbackProfiles": [SELLER], "maxItems": 25})

    def feedback_all(job):
        return apify_run(apify_memo23.A, {"feedbackProfiles": [SELLER]})

    def sold(job):
        return apify_run(apify_memo23.A, {"searchQuery": Q, "marketplace": job["site"], "mode": "sold",
                                          "soldWithinDays": I["sold_within_days"], "maxItems": 60})


# ReefAPI, "eBay Product & Listings Data API" (the most subscribed eBay API on RapidAPI), called on its own host with
# its own key, as the Vinted test did: POST api.reefapi.com/ebay/v1/search (query, domain com or de; 1 credit),
# item_detail (item_id; 2 credits), seller_profile (seller; 3 credits); x-api-key. Each answer states its credits.
# Its seller profile gives feedback counts, no entries: feedback not offered. "eBay shows sold and completed listings
# only to signed-in users, so this API does not return them": sold not offered.
class reefapi:
    def _post(action, body):
        return call("POST", f"https://api.reefapi.com/ebay/v1/{action}", headers={"x-api-key": env()["REEFAPI_API_KEY"]},
                    json=body)

    def search(job):
        return reefapi._post("search", {"query": Q, "domain": job["site"].split("ebay.", 1)[1]})

    def listing(job):
        return reefapi._post("item_detail", {"item_id": I["listing"]})

    def profile(job):
        return reefapi._post("seller_profile", {"seller": SELLER})

    feedback = NOT_OFFERED
    feedback_all = NOT_OFFERED
    sold = NOT_OFFERED


# Oxylabs Web Scraper API: POST webapi.oxylabs.io/v1/scrape/ebay/search (query, domain com or de), /ebay/product
# (query = the item number, domain com); Bearer key. Output left at its default, html: the first attempts sent output
# json, which its reference lists as "parsed fields", and were refused (400, "Json output is only supported with
# /json/prompt or /json/schema", its AI parsing); its eBay page says "Raw HTML", "Parsing available with Oxy Parser"
# (selectors one writes). No sold option, no seller call documented.
class oxylabs:
    def _post(path, body):
        return call("POST", f"https://webapi.oxylabs.io/v1/scrape/ebay/{path}", json=body,
                    headers={"Authorization": f"Bearer {env()['OXYLABS_API_KEY']}"})

    def search(job):
        return oxylabs._post("search", {"query": Q, "domain": job["site"].split("ebay.", 1)[1]})

    def listing(job):
        return oxylabs._post("product", {"query": I["listing"], "domain": job["site"].split("ebay.", 1)[1]})

    profile = NOT_OFFERED
    feedback = NOT_OFFERED
    feedback_all = NOT_OFFERED
    sold = NOT_OFFERED


# Scrapingdog: GET /ebay/search (url: the eBay search's address), /ebay/product (url: the listing's address);
# api_key. 5 credits an eBay call. No sold option, no seller call documented.
class scrapingdog:
    def _get(path, url):
        return call("GET", f"https://api.scrapingdog.com/ebay/{path}", params={"api_key": env()["SCRAPINGDOG_API_KEY"], "url": url})

    def search(job):
        return scrapingdog._get("search", f"https://www.{job['site']}/sch/i.html?_nkw={urllib.parse.quote_plus(Q)}")

    def listing(job):
        return scrapingdog._get("product", item_url(job))

    profile = NOT_OFFERED
    feedback = NOT_OFFERED
    feedback_all = NOT_OFFERED
    sold = NOT_OFFERED


ALL = {c.__name__: c for c in (lobstr, serpapi, searchapi, scraperapi, brightdata, apify_caffein, apify_memo23, reefapi,
                               oxylabs, scrapingdog)}
