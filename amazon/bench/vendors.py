"""One class per API, each called as its own documentation says (read on 17 December 2026), with default settings
unless noted. Three jobs (inputs.json):
- search(q, page): a page of Amazon's results for q on amazon.com;
- product(asin, domain): one product whole, on amazon.com ("com") or amazon.de ("de");
- offers(asin, page): a page of the sellers' offers on amazon.com.
An API that reads several pages in one call says so with MULTI_PAGE (the run then makes that one call); an API whose
offers come in one call says so with ONE_OFFERS_CALL. A method returns None when the API has no such call."""
import base64, json, time
from common import ROOT, call, env

INPUTS = json.loads((ROOT / "inputs.json").read_text())
SITE = {"com": "https://www.amazon.com", "de": "https://www.amazon.de"}


def _j(a):
    j = a.get("json") if isinstance(a, dict) else None
    return j if isinstance(j, dict) else {}


# lobstr.io: POST /v2/run, amazon/products/search (query, country; its `next` for the following page), amazon/products/get (product, country),
# amazon/offers/list (product, country; each answer's `next` is the following page, as it is).
class lobstr:
    def _run(operation, options):
        return call("POST", "https://api.lobstr.io/v2/run", headers={"Authorization": f"Bearer {env()['LOBSTR_API_KEY']}"},
                    json={"source": "amazon", "operation": operation, "options": options})

    def search(q, page, prev=None):
        if prev is not None:
            n = _j(prev).get("next")
            return n and lobstr._run(n["operation"], n["options"])
        return lobstr._run("products/search", {"query": q, "country": "US"})

    def product(asin, domain):
        return lobstr._run("products/get", {"product": asin, "country": {"com": "US", "de": "DE"}[domain]})

    def offers(asin, page, prev=None):
        n = _j(prev).get("next") if prev else None
        if prev is not None:
            return n and lobstr._run(n["operation"], n["options"])
        return lobstr._run("offers/list", {"product": asin, "country": "US"})


# Rainforest API (Traject Data): GET api.rainforestapi.com/request, type search (search_term, page), product (asin),
# offers (asin, page: 10 offers a page); amazon_domain amazon.com or amazon.de; api_key.
class rainforest:
    def _get(q):
        return call("GET", "https://api.rainforestapi.com/request", params={**q, "api_key": env()["RAINFOREST_API_KEY"]})

    def search(q, page):
        return rainforest._get({"type": "search", "amazon_domain": "amazon.com", "search_term": q, "page": page})

    def product(asin, domain):
        return rainforest._get({"type": "product", "amazon_domain": f"amazon.{domain}", "asin": asin})

    def offers(asin, page, prev=None):
        return rainforest._get({"type": "offers", "amazon_domain": "amazon.com", "asin": asin, "page": page})


# ScraperAPI structured endpoints: /structured/amazon/search (query, page), /product (asin), /offers (asin, no
# pagination documented); tld com or de, country_code us or de; api_key. 5 credits an Amazon request.
class scraperapi:
    ONE_OFFERS_CALL = True

    def _get(path, q):
        return call("GET", f"https://api.scraperapi.com/structured/amazon/{path}", params={**q, "api_key": env()["SCRAPERAPI_API_KEY"]})

    def search(q, page):
        return scraperapi._get("search", {"query": q, "tld": "com", "country_code": "us", "page": page})

    def product(asin, domain):
        return scraperapi._get("product", {"asin": asin, "tld": domain, "country_code": {"com": "us", "de": "de"}[domain]})

    def offers(asin, page, prev=None):
        return scraperapi._get("offers", {"asin": asin, "tld": "com", "country_code": "us"})


# Scrapingdog: /amazon/search (query, page, domain, country), /amazon/product (asin), /amazon/offers (asin); api_key.
# 1 credit an Amazon call.
class scrapingdog:
    ONE_OFFERS_CALL = True

    def _get(path, q):
        return call("GET", f"https://api.scrapingdog.com/amazon/{path}", params={**q, "api_key": env()["SCRAPINGDOG_API_KEY"]})

    def search(q, page):
        return scrapingdog._get("search", {"query": q, "page": page, "domain": "com", "country": "us"})

    def product(asin, domain):
        return scrapingdog._get("product", {"asin": asin, "domain": domain, "country": {"com": "us", "de": "de"}[domain]})

    def offers(asin, page, prev=None):
        return scrapingdog._get("offers", {"asin": asin, "domain": "com", "country": "us"})


# SerpApi: engine amazon (k, page, amazon_domain), engine amazon_product (asin, amazon_domain; other_sellers for the
# other sellers, its only offers call); api_key. 1 search a call.
class serpapi:
    ONE_OFFERS_CALL = True

    def _get(q):
        return call("GET", "https://serpapi.com/search", params={**q, "api_key": env()["SERPAPI_API_KEY_2"]})

    def search(q, page):
        return serpapi._get({"engine": "amazon", "k": q, "page": page, "amazon_domain": "amazon.com"})

    def product(asin, domain):
        return serpapi._get({"engine": "amazon_product", "asin": asin, "amazon_domain": f"amazon.{domain}"})

    def offers(asin, page, prev=None):
        return serpapi._get({"engine": "amazon_product", "asin": asin, "amazon_domain": "amazon.com", "other_sellers": "true"})


# ScrapingBee: /api/v1/amazon/search (query, start_page, pages 1, domain), /amazon/product (query = the ASIN,
# domain), /amazon/pricing (asin: its offers call); Bearer key. 5 credits a light call.
class scrapingbee:
    ONE_OFFERS_CALL = True

    def _get(path, q):
        return call("GET", f"https://app.scrapingbee.com/api/v1/amazon/{path}", params=q,
                    headers={"Authorization": f"Bearer {env()['SCRAPINGBEE_API_KEY']}"})

    def search(q, page):
        return scrapingbee._get("search", {"query": q, "start_page": page, "pages": 1, "domain": "com"})

    def product(asin, domain):
        return scrapingbee._get("product", {"query": asin, "domain": domain})

    def offers(asin, page, prev=None):
        return scrapingbee._get("pricing", {"asin": asin, "domain": "com"})


# Oxylabs Web Scraper API (a "Web API" instance): POST webapi.oxylabs.io/v1/scrape/amazon/search (query, domain,
# start_page, pages 1), /amazon/product (query = the ASIN), /amazon/pricing (query = the ASIN, start_page: every
# offer, page by page); output json; Bearer key.
class oxylabs:
    def _post(path, body):
        return call("POST", f"https://webapi.oxylabs.io/v1/scrape/amazon/{path}", json={**body, "output": ["json"]},
                    headers={"Authorization": f"Bearer {env()['OXYLABS_API_KEY']}"})

    def search(q, page):
        return oxylabs._post("search", {"query": q, "domain": "com", "start_page": page, "pages": 1})

    def product(asin, domain):
        return oxylabs._post("product", {"query": asin, "domain": domain})

    def offers(asin, page, prev=None):
        return oxylabs._post("pricing", {"query": asin, "domain": "com", "start_page": page, "pages": 1})


# DataForSEO Merchant API, live mode: amazon/products/live/advanced (keyword, depth 150 over max_crawl_pages 3: three
# Amazon pages in one call), amazon/asin/live/advanced (asin), amazon/sellers/live/advanced (asin); location_code 2840
# en_US, or 2276 de_DE on amazon.de; Basic auth.
class dataforseo:
    MULTI_PAGE = True
    ONE_OFFERS_CALL = True
    WHERE = {"com": {"location_code": 2840, "language_code": "en_US", "se_domain": "amazon.com"},
             "de": {"location_code": 2276, "language_code": "de_DE", "se_domain": "amazon.de"}}

    def _post(path, task):
        k = env()
        auth = "Basic " + base64.b64encode(f"{k['DATAFORSEO_LOGIN']}:{k['DATAFORSEO_PASSWORD']}".encode()).decode()
        return call("POST", f"https://api.dataforseo.com/v3/merchant/amazon/{path}/live/advanced", headers={"Authorization": auth},
                    json=[task])

    def search(q, page):
        return dataforseo._post("products", {"keyword": q, "depth": 150, "max_crawl_pages": 3, **dataforseo.WHERE["com"]})

    def product(asin, domain):
        return dataforseo._post("asin", {"asin": asin, **dataforseo.WHERE[domain]})

    def offers(asin, page, prev=None):
        return dataforseo._post("sellers", {"asin": asin, **dataforseo.WHERE["com"]})


# Bright Data Web Scraper API: Amazon products search dataset gd_lwdb4vjm1ehb499uxs (keyword, url, pages_to_search 3:
# three pages in one call), Amazon products dataset gd_l7q7dkf244hwjntr0 (url of the product: its record holds
# other_sellers_prices, its only offers); /datasets/v3/scrape, its snapshot polled when it outlasts the synchronous
# window.
class brightdata:
    MULTI_PAGE = True
    ONE_OFFERS_CALL = True
    SEARCH, PRODUCTS = "gd_lwdb4vjm1ehb499uxs", "gd_l7q7dkf244hwjntr0"

    def _scrape(dataset, inputs, **params):
        t0 = time.perf_counter()
        auth = {"Authorization": f"Bearer {env()['BRIGHTDATA_API_TOKEN']}"}
        a = call("POST", "https://api.brightdata.com/datasets/v3/scrape", timeout=600, headers=auth, json={"input": inputs},
                 params={"dataset_id": dataset, "notify": "false", "include_errors": "true", "format": "json", **params})
        snap = _j(a).get("snapshot_id") if a["status"] == 202 else None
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

    def search(q, page):
        return brightdata._scrape(brightdata.SEARCH, [{"keyword": q, "url": SITE["com"], "pages_to_search": 3}])

    def product(asin, domain):
        return brightdata._scrape(brightdata.PRODUCTS, [{"url": f"{SITE[domain]}/dp/{asin}"}])

    def offers(asin, page, prev=None):
        return brightdata._scrape(brightdata.PRODUCTS, [{"url": f"{SITE['com']}/dp/{asin}"}])


# Apify, junglee/amazon-crawler ("Amazon Product Scraper", the most used Amazon actor: 37,982 users): a search's
# link with maxSearchPagesPerStartUrl 3 and scrapeProductDetails off (the search's own records), a product's link,
# the same link with maxOffers 200 for its offers. Run, waited for, then its dataset read.
class apify:
    MULTI_PAGE = True
    ONE_OFFERS_CALL = True

    def _run(body):
        t0 = time.perf_counter()
        tok = {"token": env()["APIFY_TOKEN"]}
        a = call("POST", "https://api.apify.com/v2/acts/junglee~amazon-crawler/runs", params={**tok, "waitForFinish": 60}, json=body)
        run = _j(a).get("data") or {}
        while run.get("status") in ("READY", "RUNNING") and time.perf_counter() - t0 < 1800:
            r = call("GET", f"https://api.apify.com/v2/actor-runs/{run['id']}", params={**tok, "waitForFinish": 60})
            run = _j(r).get("data") or run
        if not run.get("defaultDatasetId"):
            a["seconds"] = round(time.perf_counter() - t0, 3)
            return a
        d = call("GET", f"https://api.apify.com/v2/datasets/{run['defaultDatasetId']}/items", params={**tok, "format": "json"})
        d["seconds"] = round(time.perf_counter() - t0, 3)
        d["run"] = {k: run.get(k) for k in ("id", "status", "statusMessage", "usageTotalUsd", "stats")}
        return d

    def search(q, page):
        return apify._run({"categoryOrProductUrls": [{"url": f"{SITE['com']}/s?k={q.replace(' ', '+')}"}],
                           "maxSearchPagesPerStartUrl": 3, "maxItemsPerStartUrl": 200, "scrapeProductDetails": False})

    def product(asin, domain):
        return apify._run({"categoryOrProductUrls": [{"url": f"{SITE[domain]}/dp/{asin}"}], "maxItemsPerStartUrl": 1})

    def offers(asin, page, prev=None):
        return apify._run({"categoryOrProductUrls": [{"url": f"{SITE['com']}/dp/{asin}"}], "maxItemsPerStartUrl": 1,
                           "maxOffers": 200})


# RapidAPI, "Real-Time Amazon Data" by letscrape (OpenWeb Ninja): /search (query, page, country), /product-details
# (asin, country), /product-offers (asin, country, limit 100, page); x-rapidapi-key.
class rapidapi:
    HOST = "real-time-amazon-data.p.rapidapi.com"

    def _get(path, q):
        return call("GET", f"https://{rapidapi.HOST}/{path}", params=q,
                    headers={"x-rapidapi-key": env()["RAPIDAPI_KEY"], "x-rapidapi-host": rapidapi.HOST})

    def search(q, page):
        return rapidapi._get("search", {"query": q, "page": page, "country": "US"})

    def product(asin, domain):
        return rapidapi._get("product-details", {"asin": asin, "country": {"com": "US", "de": "DE"}[domain]})

    def offers(asin, page, prev=None):
        return rapidapi._get("product-offers", {"asin": asin, "country": "US", "limit": 100, "page": page})


ALL = {c.__name__: c for c in (lobstr, rainforest, scraperapi, scrapingdog, serpapi, scrapingbee, oxylabs, dataforseo,
                               brightdata, apify, rapidapi)}
