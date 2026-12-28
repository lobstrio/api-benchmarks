"""Reads each API's answer where it puts its listings: listings(vendor, json) gives them in the answer's order, each
{id, price}, the eBay item number taken from the record (or from its link where the record has no id field).
Sponsored listings count as listings where an API returns them among its records."""
import re

ITEM = re.compile(r"/itm/(?:[^/?\"']+/)?(\d{9,13})")


def _id(url):
    m = ITEM.search(url or "")
    return m.group(1) if m else None


def _l(x):
    return x if isinstance(x, list) else []


def _d(x):
    return x if isinstance(x, dict) else {}


def listings(vendor, j):
    if vendor == "lobstr":
        rows = [(r.get("id"), _d(r.get("price")).get("amount")) for r in _l(_d(j).get("results"))]
    elif vendor == "serpapi":
        rows = [(r.get("product_id") or _id(r.get("link")),
                 _d(r.get("price")).get("extracted") or _d(_d(r.get("price")).get("from")).get("extracted"))
                for r in _l(_d(j).get("organic_results"))]
    elif vendor == "searchapi":
        rows = [(r.get("item_id") or _id(r.get("link")), r.get("extracted_price")) for r in _l(_d(j).get("organic_results"))]
    elif vendor == "scraperapi":
        rows = [(_id(r.get("product_url")), _d(r.get("item_price")).get("value")) for r in _l(_d(j).get("results"))]
    elif vendor == "reefapi":
        rows = [(r.get("item_id") or _id(r.get("url")), _d(r.get("price")).get("value"))
                for r in _l(_d(_d(j).get("data")).get("results"))]
    elif vendor == "apify":
        rows = [(str(r.get("itemId") or "") or _id(r.get("url")), r.get("priceValue") or r.get("price"))
                for r in _l(j) if isinstance(r, dict) and (r.get("itemId") or _id(r.get("url")))]
    elif vendor == "scrapingdog":
        rows = [(r.get("itemId") or _id(r.get("link")), r.get("extracted_price")) for r in _l(_d(j).get("search_results"))]
    else:
        rows = []
    return [{"id": str(i) if i else None, "price": p} for i, p in rows]
