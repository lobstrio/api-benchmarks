"""RapidAPI: an API of its marketplace, called on RapidAPI's host with x-rapidapi-key."""
from engine.http import call, key
from engine import read
from engine.read import d

KEY = "RAPIDAPI_KEY"


class amazon_products_search:
    """"Real-Time Amazon Data" by OpenWeb Ninja (letscrape): GET /search (query, page, country US), 1 request a call.
    Its answer has no next link: the depth stops on an empty page."""
    HOST = "real-time-amazon-data.p.rapidapi.com"

    def search(s):
        return amazon_products_search.page(s, 1, None)

    def page(s, n, prev):
        h = amazon_products_search.HOST
        return call("GET", f"https://{h}/search", params={"query": s["query"], "page": n, "country": "US"},
                    headers={"x-rapidapi-key": key(KEY), "x-rapidapi-host": h})

    def records(j):
        return read.products((r, r.get("is_sponsored")) for r in d(d(j).get("data")).get("products") or [])
