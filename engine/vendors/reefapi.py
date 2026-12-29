"""ReefAPI: api.reefapi.com, x-api-key, 1 credit a call, stated in each answer (meta.charged_credits); no balance route
in its docs."""
from engine.http import call, key
from engine import read
from engine.read import d, l

KEY = "REEFAPI_API_KEY"


class ebay_listings_search:
    """reefapi.com/docs/ebay, POST /ebay/v1/search (query; domain com, max_results 60, page 1 by default). The most
    subscribed eBay API on RapidAPI, called on its own host with its own key."""
    def search(s):
        return ebay_listings_search.page(s, 1, None)

    def page(s, n, prev):
        if n > 1 and not ((d(d(prev).get("json")).get("meta") or {}).get("pagination") or {}).get("has_more"):
            return None
        body = {"query": s["query"]}
        if n > 1:
            body["page"] = n
        return call("POST", "https://api.reefapi.com/ebay/v1/search", headers={"x-api-key": key(KEY)}, json=body)

    def records(j):
        return read.listings((r.get("item_id") or read.ebay_item(r.get("url")), d(r.get("price")).get("value"))
                             for r in l(d(d(j).get("data")).get("results")))
