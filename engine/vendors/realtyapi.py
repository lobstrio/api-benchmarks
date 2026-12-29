"""RealtyAPI: zillow.realtyapi.io, x-realtyapi-key, 1 request a call (realtyapi.io/api/zillow). No balance route: its
quota headers are kept with each answer."""
from engine.http import call, key
from engine import read
from engine.read import d

KEY = "REALTYAPI_API_KEY"


class zillow_homes_search:
    """/search/byaddress: location, listingStatus For_Sale, page; 200 homes a page."""
    def search(s):
        return zillow_homes_search.page(s, 1, None)

    def page(s, n, prev):
        if n > 1 and n > ((d(d(prev).get("json")).get("pagesInfo") or {}).get("totalPages") or 0):
            return None
        return call("GET", "https://zillow.realtyapi.io/search/byaddress",
                    params={"location": s["location"], "listingStatus": "For_Sale", "page": n},
                    headers={"x-realtyapi-key": key(KEY)})

    def records(j):
        return read.homes(((x.get("property") or {}).get("zpid"), x.get("property") or {}) for x in (j or {}).get("searchResults") or []) \
            if isinstance(j, dict) else []
