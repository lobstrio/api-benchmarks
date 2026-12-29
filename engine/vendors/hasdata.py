"""HasData: GET api.hasdata.com/scrape/<site>/<route>, x-api-key, 10 credits a call (hasdata.com/prices)."""
from engine.http import call, key
from engine import read
from engine.read import d

KEY = "HASDATA_API_KEY"


def _get(url, params, **kw):
    return call("GET", url, params=params, headers={"x-api-key": key(KEY), "Content-Type": "application/json"}, **kw)


def balance():
    j = d(d(call("GET", "https://api.hasdata.com/user/me/usage", headers={"x-api-key": key(KEY)}, timeout=30)["json"]).get("data"))
    return {"available_credits": j.get("availableCredits"), "total_credits": j.get("totalCredits")}


class google_maps_places_search:
    """docs.hasdata.com/apis/google-maps: q and ll. The depth pages by start, 0, 20, 40... until a page without place."""
    URL = "https://api.hasdata.com/scrape/google-maps/search"

    def search(s):
        return _get(google_maps_places_search.URL, {"q": s["query"], "ll": read.ll(s)})

    def page(s, n, prev):
        return _get(google_maps_places_search.URL, {"q": s["query"], "ll": read.ll(s), "start": 20 * (n - 1)}, timeout=120)

    def records(j):
        out = []
        for r in j.get("localResults") or []:
            g = r.get("gpsCoordinates") or {}
            out.append({"id": r.get("placeId"), "data_id": r.get("dataId"), "name": r.get("title"),
                        "categories": r.get("types") or r.get("type"), "address": r.get("address"),
                        "coordinates": g.get("latitude") is not None, "lat": g.get("latitude"), "lng": g.get("longitude"),
                        "rating_v": r.get("rating"), "count_v": r.get("reviews"), "phone": r.get("phone"),
                        "website": r.get("website"),
                        "rating": r.get("rating") is not None and r.get("reviews") is not None,
                        "hours": read.hours(r.get("workingHours"))})
        return out


class amazon_products_search:
    """docs.hasdata.com/apis/amazon/search: q, domain www.amazon.com, page (from the second)."""
    def search(s):
        return amazon_products_search.page(s, 1, None)

    def page(s, n, prev):
        if n > 1 and not (d(d(prev).get("json")).get("pagination") or {}).get("nextPageUrl"):
            return None
        q = {"q": s["query"], "domain": "www.amazon.com"}
        if n > 1:
            q["page"] = n
        return _get("https://api.hasdata.com/scrape/amazon/search", q)

    def records(j):
        j = d(j)
        return read.products([(r, r.get("isSponsored")) for r in j.get("productResults") or []] +
                             [(r, True) for r in j.get("ads") or []])


class zillow_homes_search:
    """docs.hasdata.com/apis/zillow/listing: keyword, type forSale, page."""
    def search(s):
        return zillow_homes_search.page(s, 1, None)

    def page(s, n, prev):
        if n > 1 and not (d(d(prev).get("json")).get("pagination") or {}).get("nextPage"):
            return None
        return _get("https://api.hasdata.com/scrape/zillow/listing", {"keyword": s["location"], "type": "forSale", "page": n})

    def records(j):
        return read.homes((x.get("id"), x) for x in (j or {}).get("properties") or []) if isinstance(j, dict) else []
