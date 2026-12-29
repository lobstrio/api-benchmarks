"""lobstr.io: POST api.lobstr.io/v2/run (source, operation, options), 1 credit a call on each operation here (its contract,
GET /v2/operations/<source>/<resource>/<verb>). An answer's `next` is the whole call for the following page, sent as it
is."""
from engine.http import call, key
from engine import read
from engine.read import d, l

URL = "https://api.lobstr.io/v2/run"
KEY = "LOBSTR_API_KEY"


def _post(body):
    return call("POST", URL, headers={"Authorization": f"Bearer {key(KEY)}"}, json=body)


def run(source, operation, options):
    return _post({"source": source, "operation": operation, "options": options})


def following(prev):
    """The page after `prev`: its `next`, sent as it is; None at the last page."""
    nxt = d(d(prev).get("json")).get("next")
    return _post(nxt) if nxt else None


def balance():
    j = d(call("GET", "https://api.lobstr.io/v2/balance", headers={"Authorization": f"Bearer {key(KEY)}"}, timeout=30)["json"])
    return {"credits": j.get("credits")}


class google_maps_places_search:
    """google_maps/places/search: query, a point and a zoom, language en, country us."""
    def search(s):
        return run("google_maps", "places/search", {"query": s["query"], "near": {"lat": s["lat"], "lng": s["lng"]},
                                                     "zoom": s["zoom"], "language": "en", "country": "us"})

    def page(s, n, prev):
        return google_maps_places_search.search(s) if n == 1 else following(prev)

    def records(j):
        out = []
        for r in j.get("results") or []:
            loc = r.get("location") or {}
            rt = r.get("rating") or {}
            out.append({"id": r.get("id"), "data_id": (r.get("ids") or {}).get("feature_id"), "name": r.get("name"),
                        "categories": r.get("categories"), "address": (r.get("address") or {}).get("full"),
                        "coordinates": loc.get("latitude") is not None, "lat": loc.get("latitude"), "lng": loc.get("longitude"),
                        "rating_v": rt.get("value"), "count_v": rt.get("count"), "phone": r.get("phone"),
                        "website": r.get("website_url"),
                        "rating": rt.get("value") is not None and rt.get("count") is not None,
                        "hours": read.hours(r.get("hours"))})
        return out


class youtube_videos_search:
    """youtube/videos/search: query (language en and country US by default). Since 1.2.0 (28/12/2026) its list holds
    the Shorts shelves' videos in their place (`shelf`): left apart, as the other APIs' shelves are."""
    def search(s):
        return run("youtube", "videos/search", {"query": s["query"]})

    def page(s, n, prev):
        return youtube_videos_search.search(s) if n == 1 else following(prev)

    def records(j):
        return [{"id": x.get("id")} for x in j.get("results") or [] if x.get("id") and not x.get("shelf")]

    def shorts(j):
        return sum(1 for x in j.get("results") or [] if x.get("shelf"))


class amazon_products_search:
    """amazon/products/search: query, country US (its default)."""
    def search(s):
        return run("amazon", "products/search", {"query": s["query"], "country": "US"})

    def page(s, n, prev):
        return amazon_products_search.search(s) if n == 1 else following(prev)

    def records(j):
        return read.products((r, r.get("is_sponsored")) for r in d(j).get("results") or [])


class zillow_homes_search:
    """zillow/homes/search: location, a page of up to 41 homes."""
    def search(s):
        return run("zillow", "homes/search", {"location": s["location"]})

    def page(s, n, prev):
        return zillow_homes_search.search(s) if n == 1 else following(prev)

    def records(j):
        return read.homes((x.get("id"), x) for x in (j or {}).get("results") or []) if isinstance(j, dict) else []


class ebay_listings_search:
    """ebay/listings/search 1.3.0: query (country US, status active, sort best_match by default), up to 200 listings."""
    def search(s):
        return run("ebay", "listings/search", {"query": s["query"], "country": "US"})

    def page(s, n, prev):
        return ebay_listings_search.search(s) if n == 1 else following(prev)

    def records(j):
        return read.listings((r.get("id"), d(r.get("price")).get("amount")) for r in l(d(j).get("results")))
