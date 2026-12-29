"""Scrapingdog: api.scrapingdog.com, api_key, 5 credits a Google Maps or an eBay call."""
import urllib.parse
from engine.http import call, key
from engine import read
from engine.read import d, l
from engine.vendors import serpapi

KEY = "SCRAPINGDOG_API_KEY"


def balance():
    j = d(call("GET", "https://api.scrapingdog.com/account", params={"api_key": key(KEY)}, timeout=30)["json"])
    return {"request_limit": j.get("requestLimit"), "request_used": j.get("requestUsed"), "pack": j.get("pack")}


class google_maps_places_search:
    """scrapingdog.com/documentation/google-maps-api: query, ll."""
    def search(s):
        return call("GET", "https://api.scrapingdog.com/google_maps", params={"api_key": key(KEY), "query": s["query"],
                                                                             "ll": read.ll(s)})

    records = serpapi.places


class ebay_listings_search:
    """/ebay/search: url, the eBay search's address."""
    def search(s):
        return call("GET", "https://api.scrapingdog.com/ebay/search", params={
            "api_key": key(KEY), "url": f"https://www.ebay.com/sch/i.html?_nkw={urllib.parse.quote_plus(s['query'])}"})

    def records(j):
        return read.listings((r.get("itemId") or read.ebay_item(r.get("link")), r.get("extracted_price"))
                             for r in l(d(j).get("search_results")))
