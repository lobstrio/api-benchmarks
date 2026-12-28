"""One adapter per API for one search of inputs.json on ebay.com: search(s) makes one call for the first page of live
listings, with the API's default settings unless noted, and returns its raw answer (common.call); page(s, n) asks
page n of the same search (depth.py). Each follows the API's own docs, read on 28 December 2026. The adapters of the
article test (api-benchmarks/ebay/bench/vendors.py, 23 December 2026) are their base. eBay's own Browse API is not
called: its production use is for eBay partners."""
import urllib.parse
from common import call, env


# lobstr.io: POST /v2/run, ebay/listings/search 1.3.0 (query; country US, status active, sort best_match by default),
# 1 credit a call, up to 200 listings. The next page is the answer's `next`, sent as it is (depth.py).
class lobstr:
    def _run(options):
        return call("POST", "https://api.lobstr.io/v2/run", headers={"Authorization": f"Bearer {env()['LOBSTR_API_KEY']}"},
                    json={"source": "ebay", "operation": "listings/search", "options": options})

    def search(s):
        return lobstr._run({"query": s["query"], "country": "US"})


# SerpApi: serpapi.com/ebay-search-api, engine ebay (_nkw, ebay_domain ebay.com; _ipg 60 and _pgn 1 by default).
# 1 search a call.
class serpapi:
    def page(s, n):
        q = {"engine": "ebay", "_nkw": s["query"], "ebay_domain": "ebay.com", "api_key": env()["SERPAPI_API_KEY"]}
        if n > 1:
            q["_pgn"] = n
        return call("GET", "https://serpapi.com/search.json", params=q)

    def search(s):
        return serpapi.page(s, 1)


# SearchApi: searchapi.io/docs/ebay-search, engine ebay_search (q, ebay_domain ebay.com; num 60 and page 1 by default).
# 1 search a call.
class searchapi:
    def page(s, n):
        q = {"engine": "ebay_search", "q": s["query"], "ebay_domain": "ebay.com"}
        if n > 1:
            q["page"] = n
        return call("GET", "https://www.searchapi.io/api/v1/search", params=q,
                    headers={"Authorization": f"Bearer {env()['SEARCHAPI_API_KEY']}"})

    def search(s):
        return searchapi.page(s, 1)


# ScraperAPI: docs.scraperapi.com, structured eBay Search API v2 (query, tld com, country_code us, as the article test
# called it; page for the next pages). 5 credits an eBay call (its credits page).
class scraperapi:
    def page(s, n):
        q = {"query": s["query"], "tld": "com", "country_code": "us", "api_key": env()["SCRAPERAPI_API_KEY"]}
        if n > 1:
            q["page"] = n
        return call("GET", "https://api.scraperapi.com/structured/ebay/search/v2", params=q)

    def search(s):
        return scraperapi.page(s, 1)


# ReefAPI: reefapi.com/docs/ebay, POST api.reefapi.com/ebay/v1/search (query; domain com, max_results 60, page 1 by
# default), x-api-key. The most subscribed eBay API on RapidAPI, called on its own host with its own key. 1 credit a
# call, stated in each answer (meta.charged_credits).
class reefapi:
    def page(s, n):
        body = {"query": s["query"]}
        if n > 1:
            body["page"] = n
        return call("POST", "https://api.reefapi.com/ebay/v1/search", headers={"x-api-key": env()["REEFAPI_API_KEY"]}, json=body)

    def search(s):
        return reefapi.page(s, 1)


# Apify, memo23/ebay-search-scraper-ppe (the most used eBay Actor of the last 30 days that searches live listings, 414
# users on 28 December 2026; caffein.dev/ebay-sold-listings, ahead, reads sold listings only): searchQuery with its
# defaults (marketplace ebay.com, mode active, sort best_match), two settings changed: maxItems 60, eBay's first page
# (its default, 1,000, reads the whole search), and detailedItems off, so that it returns the search's cards as the other
# APIs do (on by default, it also opens each listing's page: 63 s and $0.32 a search in the article test). Called in
# Apify's synchronous mode (run-sync-get-dataset-items: one call, the run and its rows). Billed per row and per run.
class apify:
    ACTOR = "gMpyLo1gOJVKTz8p5"  # memo23/ebay-search-scraper-ppe, by its id

    def search(s):
        return call("POST", f"https://api.apify.com/v2/acts/{apify.ACTOR}/run-sync-get-dataset-items",
                    params={"token": env()["APIFY_TOKEN"], "maxTotalChargeUsd": 0.5},
                    json={"searchQuery": s["query"], "maxItems": 60, "detailedItems": False}, timeout=320)


# Scrapingdog: api.scrapingdog.com/ebay/search (url: the eBay search's address), 5 credits a call. Left out of this run:
# the account's credits were used up (403, "Account Limit reached"), and buying more is out of this test's rules.
class scrapingdog:
    def search(s):
        return call("GET", "https://api.scrapingdog.com/ebay/search", params={
            "api_key": env()["SCRAPINGDOG_API_KEY"],
            "url": f"https://www.ebay.com/sch/i.html?_nkw={urllib.parse.quote_plus(s['query'])}"})


ALL = {c.__name__: c for c in (lobstr, serpapi, searchapi, scraperapi, reefapi, apify, scrapingdog)}
