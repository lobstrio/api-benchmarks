"""Serper: POST google.serper.dev/<engine>, 3 credits a maps call (its playground)."""
from engine.http import call, key
from engine import read

KEY = "SERPER_API_KEY"


def _post(path, body, **kw):
    return call("POST", f"https://google.serper.dev/{path}", headers={"X-API-KEY": key(KEY)}, json=body, **kw)


class google_maps_places_search:
    """serper.dev maps: q, ll, gl us, hl en. The depth pages by page, 1, 2... until a page without place."""
    def search(s):
        return _post("maps", {"gl": "us", "hl": "en", "q": s["query"], "ll": read.ll(s)})

    def page(s, n, prev):
        return _post("maps", {"q": s["query"], "ll": read.ll(s), "hl": "en", "gl": "us", "page": n}, timeout=120)

    def records(j):
        out = []
        for r in j.get("places") or []:
            out.append({"id": r.get("placeId"), "data_id": r.get("fid"), "name": r.get("title"),
                        "categories": r.get("types") or r.get("type"), "address": r.get("address"),
                        "coordinates": r.get("latitude") is not None, "lat": r.get("latitude"), "lng": r.get("longitude"),
                        "rating_v": r.get("rating"), "count_v": r.get("ratingCount"), "phone": r.get("phoneNumber"),
                        "website": r.get("website"),
                        "rating": r.get("rating") is not None and r.get("ratingCount") is not None,
                        "hours": read.hours(r.get("openingHours"))})
        return out
