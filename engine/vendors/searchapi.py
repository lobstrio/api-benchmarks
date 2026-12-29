"""SearchApi: GET www.searchapi.io/api/v1/search, an engine per site, 1 search a call (searchapi.io/pricing)."""
from engine.http import call, key
from engine import read
from engine.read import d, l
from engine.vendors import serpapi

URL = "https://www.searchapi.io/api/v1/search"
KEY = "SEARCHAPI_API_KEY"


def balance():
    a = d(d(call("GET", "https://www.searchapi.io/api/v1/me", params={"api_key": key(KEY)}, timeout=30)["json"]).get("account"))
    return {"remaining_searches": a.get("remaining_searches"), "remaining_credits": a.get("remaining_credits")}


def _auth():
    return {"Authorization": f"Bearer {key(KEY)}"}


class google_maps_places_search:
    """searchapi.io/docs/google-maps: engine google_maps, q, ll, hl en, gl us. The depth pages by page, 1, 2... until a
    page without place."""
    def search(s):
        return call("GET", URL, params={"engine": "google_maps", "q": s["query"], "ll": read.ll(s), "hl": "en", "gl": "us",
                                        "api_key": key(KEY)})

    def page(s, n, prev):
        return call("GET", URL, timeout=120, params={
            "engine": "google_maps", "q": s["query"], "ll": read.ll(s), "hl": "en", "gl": "us", "page": n,
            "api_key": key(KEY)})

    records = serpapi.places


class youtube_videos_search:
    """searchapi.io/docs/youtube: engine youtube, q, gl us, hl en (its defaults). The next page: the same request with
    sp set to the answer's next_page_token."""
    def search(s):
        return youtube_videos_search.page(s, 1, None)

    def page(s, n, prev):
        token = (d(d(prev).get("json")).get("pagination") or {}).get("next_page_token")
        if n > 1 and not token:
            return None
        return call("GET", URL, params={"engine": "youtube", "q": s["query"], "gl": "us", "hl": "en",
                                        **({"sp": token} if n > 1 else {})}, headers=_auth())

    def records(j):
        return [{"id": x.get("id")} for x in j.get("videos") or [] if x.get("id")]

    def shorts(j):
        return sum(len(g.get("items") or []) for g in j.get("shorts") or [])


class ebay_listings_search:
    """searchapi.io/docs/ebay-search: engine ebay_search (q, ebay_domain ebay.com; num 60 and page 1 by default)."""
    def search(s):
        return ebay_listings_search.page(s, 1, None)

    def page(s, n, prev):
        if n > 1 and not (d(d(prev).get("json")).get("pagination") or {}).get("next"):
            return None
        q = {"engine": "ebay_search", "q": s["query"], "ebay_domain": "ebay.com"}
        if n > 1:
            q["page"] = n
        return call("GET", URL, params=q, headers=_auth())

    def records(j):
        return read.listings((r.get("item_id") or read.ebay_item(r.get("link")), r.get("extracted_price"))
                             for r in l(d(j).get("organic_results")))
