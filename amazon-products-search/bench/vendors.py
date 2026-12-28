"""One adapter per API, each called as its own documentation says (read on 28 December 2026), with default settings
unless noted. search(s) asks the first page of a search of inputs.json on amazon.com; page(s, n, prev) asks its page
n, for depth.py (prev: the answer before, for an API that pages by a cursor). Each returns the raw answer of one call
(common.call); parse.py reads them. Adapted from the article benchmark ../amazon/bench/vendors.py."""
from common import call, env


def _j(a):
    j = a.get("json") if isinstance(a, dict) else None
    return j if isinstance(j, dict) else {}


# lobstr.io: POST /v2/run, amazon/products/search (query, country US, its default); `next` is the whole call for the
# following page, sent as it is. 1 credit a call (docs.lobstr.io, the operation's contract, version 1.3.3).
class lobstr:
    def _run(operation, options):
        return call("POST", "https://api.lobstr.io/v2/run", headers={"Authorization": f"Bearer {env()['LOBSTR_API_KEY']}"},
                    json={"source": "amazon", "operation": operation, "options": options})

    def search(s):
        return lobstr._run("products/search", {"query": s["query"], "country": "US"})

    def page(s, n, prev=None):
        if n == 1:
            return lobstr.search(s)
        nxt = _j(prev).get("next")
        return nxt and lobstr._run(nxt["operation"], nxt["options"])


# Rainforest API (Traject Data): GET api.rainforestapi.com/request, type search, amazon_domain amazon.com,
# search_term, page; api_key. 1 credit a request (docs.trajectdata.com/rainforestapi).
class rainforest:
    def page(s, n, prev=None):
        return call("GET", "https://api.rainforestapi.com/request", params={
            "type": "search", "amazon_domain": "amazon.com", "search_term": s["query"], "page": n,
            "api_key": env()["RAINFOREST_API_KEY"]})

    def search(s):
        return rainforest.page(s, 1)


# SerpApi: GET serpapi.com/search, engine amazon (k, amazon_domain amazon.com, page); api_key. 1 search a call
# (serpapi.com/amazon-search-api).
class serpapi:
    def page(s, n, prev=None):
        return call("GET", "https://serpapi.com/search", params={
            "engine": "amazon", "k": s["query"], "amazon_domain": "amazon.com", "page": n,
            "api_key": env()["SERPAPI_API_KEY_2"]})

    def search(s):
        return serpapi.page(s, 1)


# ScraperAPI, structured data endpoint: GET api.scraperapi.com/structured/amazon/search (query, tld com,
# country_code us, page); api_key. 5 credits an Amazon request (scraperapi.com/pricing, FAQ).
class scraperapi:
    def page(s, n, prev=None):
        return call("GET", "https://api.scraperapi.com/structured/amazon/search", params={
            "query": s["query"], "tld": "com", "country_code": "us", "page": n, "api_key": env()["SCRAPERAPI_API_KEY"]})

    def search(s):
        return scraperapi.page(s, 1)


# HasData, Amazon Search API: GET api.hasdata.com/scrape/amazon/search (q, domain www.amazon.com, page); x-api-key.
# 10 credits a successful request (docs.hasdata.com/apis/amazon/search).
class hasdata:
    def page(s, n, prev=None):
        q = {"q": s["query"], "domain": "www.amazon.com"}
        if n > 1:
            q["page"] = n
        return call("GET", "https://api.hasdata.com/scrape/amazon/search", params=q,
                    headers={"x-api-key": env()["HASDATA_API_KEY_2"], "Content-Type": "application/json"})

    def search(s):
        return hasdata.page(s, 1)


# RapidAPI, "Real-Time Amazon Data" by OpenWeb Ninja (letscrape): GET /search (query, page, country US);
# x-rapidapi-key. 1 request a call.
class rapidapi:
    HOST = "real-time-amazon-data.p.rapidapi.com"

    def page(s, n, prev=None):
        return call("GET", f"https://{rapidapi.HOST}/search", params={"query": s["query"], "page": n, "country": "US"},
                    headers={"x-rapidapi-key": env()["RAPIDAPI_KEY"], "x-rapidapi-host": rapidapi.HOST})

    def search(s):
        return rapidapi.page(s, 1)


# Apify, junglee/amazon-crawler ("Amazon Product Scraper", the most used Amazon Actor of Apify Store: 39,366 users on
# 28 December 2026): the search's link, its first page (maxSearchPagesPerStartUrl 1), the search's own records
# (scrapeProductDetails off), run synchronously (run-sync-get-dataset-items), by the Actor's id. Charged per result.
class apify:
    def run(s, pages, items):
        return call("POST", "https://api.apify.com/v2/acts/BG3WDrGdteHgZgbPK/run-sync-get-dataset-items",
                    params={"token": env()["APIFY_TOKEN_2"]}, timeout=320,
                    json={"categoryOrProductUrls": [{"url": "https://www.amazon.com/s?k=" + s["query"].replace(" ", "+")}],
                          "maxSearchPagesPerStartUrl": pages, "maxItemsPerStartUrl": items, "scrapeProductDetails": False})

    def search(s):
        return apify.run(s, 1, 100)


ALL = {c.__name__: c for c in (lobstr, rainforest, serpapi, scraperapi, hasdata, rapidapi, apify)}
