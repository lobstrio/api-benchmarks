"""SerpApi: GET serpapi.com/search.json, an engine per site, 1 search a call (serpapi.com/pricing)."""
from engine.http import call, key
from engine import read
from engine.read import d, l

URL = "https://serpapi.com/search.json"
KEY = "SERPAPI_API_KEY"


def balance():
    j = d(call("GET", "https://serpapi.com/account.json", params={"api_key": key(KEY)}, timeout=30)["json"])
    return {"searches_left": j.get("total_searches_left"), "used_this_month": j.get("this_month_usage"),
            "plan": j.get("plan_name")}


def _more(prev):
    return bool((d(d(prev).get("json")).get("serpapi_pagination") or {}).get("next"))


def places(j):
    """Google Maps places where SerpApi puts them (SearchApi, Scrapingdog and ScrapeBadger answer the same way)."""
    out = []
    for r in j.get("local_results") or j.get("search_results") or j.get("results") or []:
        g = r.get("gps_coordinates") or {}
        out.append({"id": r.get("place_id"), "data_id": r.get("data_id"), "name": r.get("title"),
                    "categories": r.get("types") or r.get("type"), "address": r.get("address"),
                    "coordinates": (g.get("latitude") if g.get("latitude") is not None else g.get("lat")) is not None,
                    "lat": g.get("latitude", g.get("lat")), "lng": g.get("longitude", g.get("lng")),
                    "phone": r.get("phone"), "website": r.get("website"),
                    "rating_v": r.get("rating"), "count_v": r.get("reviews") if r.get("reviews") is not None else r.get("reviews_count"),
                    "rating": r.get("rating") is not None and (r.get("reviews") or r.get("reviews_count")) is not None,
                    "hours": read.hours(r.get("operating_hours") or r.get("open_hours"))})
    return out



class google_maps_places_search:
    """serpapi.com/google-maps-api: engine google_maps, type search, q and ll (the point and the zoom), hl en, gl us.
    The depth pages by start, 0, 20, 40... until a page without place (20 pages at most)."""
    def search(s):
        return call("GET", URL, params={"engine": "google_maps", "type": "search", "q": s["query"], "ll": read.ll(s), "hl": "en",
                                        "gl": "us", "api_key": key(KEY)})

    def page(s, n, prev):
        return call("GET", URL, timeout=120, params={
            "engine": "google_maps", "type": "search", "q": s["query"], "ll": read.ll(s), "hl": "en", "gl": "us",
            "start": 20 * (n - 1), "api_key": key(KEY)})

    records = places


class youtube_videos_search:
    """serpapi.com/youtube-search-api: engine youtube, search_query, gl us, hl en. The next page: the same request with
    sp set to the answer's next_page_token."""
    def search(s):
        return youtube_videos_search.page(s, 1, None)

    def page(s, n, prev):
        token = (d(d(prev).get("json")).get("serpapi_pagination") or {}).get("next_page_token")
        if n > 1 and not token:
            return None
        return call("GET", URL, params={"engine": "youtube", "search_query": s["query"], "gl": "us", "hl": "en",
                                        "api_key": key(KEY), **({"sp": token} if n > 1 else {})})

    def records(j):
        return [{"id": x.get("video_id")} for x in j.get("video_results") or [] if x.get("video_id")]

    def shorts(j):
        return sum(len(g.get("shorts") or []) for g in j.get("shorts_results") or [])


class amazon_products_search:
    """serpapi.com/amazon-search-api: GET serpapi.com/search, engine amazon (k, amazon_domain amazon.com, page)."""
    def search(s):
        return amazon_products_search.page(s, 1, None)

    def page(s, n, prev):
        if n > 1 and not _more(prev):
            return None
        return call("GET", "https://serpapi.com/search", params={
            "engine": "amazon", "k": s["query"], "amazon_domain": "amazon.com", "page": n, "api_key": key(KEY)})

    def records(j):
        j = d(j)
        return read.products([(r, r.get("sponsored")) for r in j.get("organic_results") or []] +
                             [(r, True) for r in read.inner(j.get("featured_products")) + read.inner(j.get("video_results"))])


class ebay_listings_search:
    """serpapi.com/ebay-search-api: engine ebay (_nkw, ebay_domain ebay.com; _ipg 60 and _pgn 1 by default)."""
    def search(s):
        return ebay_listings_search.page(s, 1, None)

    def page(s, n, prev):
        if n > 1 and not _more(prev):
            return None
        q = {"engine": "ebay", "_nkw": s["query"], "ebay_domain": "ebay.com", "api_key": key(KEY)}
        if n > 1:
            q["_pgn"] = n
        return call("GET", URL, params=q)

    def records(j):
        return read.listings((r.get("product_id") or read.ebay_item(r.get("link")),
                              d(r.get("price")).get("extracted") or d(d(r.get("price")).get("from")).get("extracted"))
                             for r in l(d(j).get("organic_results")))
