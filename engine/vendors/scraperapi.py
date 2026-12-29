"""ScraperAPI, its structured data endpoints: GET api.scraperapi.com/structured/<site>/search, 5 credits an Amazon or an
eBay call (scraperapi.com/pricing)."""
from engine.http import call, key
from engine import read
from engine.read import d, l

KEY = "SCRAPERAPI_API_KEY"


def balance():
    j = d(call("GET", "https://api.scraperapi.com/account", params={"api_key": key(KEY)}, timeout=30)["json"])
    return {"credits_used": j.get("requestCount"), "credits_limit": j.get("requestLimit"), "credits_left": j.get("creditsLeft"),
            "plan": j.get("planName")}


def _more(prev):
    return bool(d(d(prev).get("json")).get("next_pages"))


class amazon_products_search:
    """structured/amazon/search: query, tld com, country_code us, page."""
    def search(s):
        return amazon_products_search.page(s, 1, None)

    def page(s, n, prev):
        if n > 1 and not _more(prev):
            return None
        return call("GET", "https://api.scraperapi.com/structured/amazon/search", params={
            "query": s["query"], "tld": "com", "country_code": "us", "page": n, "api_key": key(KEY)})

    def records(j):
        j = d(j)
        return read.products([(r, r.get("is_sponsored")) for r in j.get("results") or []] + [(r, True) for r in j.get("ads") or []])


class ebay_listings_search:
    """structured eBay Search API v2: query, tld com, country_code us (as the article test called it), page."""
    def search(s):
        return ebay_listings_search.page(s, 1, None)

    def page(s, n, prev):
        if n > 1 and not _more(prev):
            return None
        q = {"query": s["query"], "tld": "com", "country_code": "us", "api_key": key(KEY)}
        if n > 1:
            q["page"] = n
        return call("GET", "https://api.scraperapi.com/structured/ebay/search/v2", params=q)

    def records(j):
        return read.listings((read.ebay_item(r.get("product_url")), d(r.get("item_price")).get("value"))
                             for r in l(d(j).get("results")))
