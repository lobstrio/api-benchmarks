"""DataForSEO: api.dataforseo.com/v3, Basic auth with a login and a password (docs.dataforseo.com/v3)."""
import base64
from engine.http import call, key
from engine import read
from engine.read import d


def _auth():
    return {"Authorization": "Basic " + base64.b64encode(f"{key('DATAFORSEO_LOGIN')}:{key('DATAFORSEO_PASSWORD')}".encode()).decode()}


def balance():
    j = d(call("GET", "https://api.dataforseo.com/v3/appendix/user_data", headers=_auth(), timeout=30)["json"])
    return {"balance_usd": d(d(((j.get("tasks") or [{}])[0].get("result") or [{}])[0]).get("money")).get("balance")}


class google_maps_places_search:
    """Maps SERP, live mode (serp/google/maps/live/advanced): keyword, the point and zoom, language en, depth 20."""
    def search(s):
        return call("POST", "https://api.dataforseo.com/v3/serp/google/maps/live/advanced", headers=_auth(),
                    json=[{"keyword": s["query"], "location_coordinate": f"{s['lat']},{s['lng']},{s['zoom']}z",
                           "language_code": "en", "depth": 20}])

    def records(j):
        out = []
        for r in (j["tasks"][0]["result"] or [{}])[0].get("items") or []:
            rt = r.get("rating") or {}
            out.append({"id": r.get("place_id"), "data_id": r.get("feature_id"), "name": r.get("title"),
                        "categories": r.get("category"), "address": r.get("address"),
                        "coordinates": r.get("latitude") is not None, "lat": r.get("latitude"), "lng": r.get("longitude"),
                        "rating_v": rt.get("value"), "count_v": rt.get("votes_count"), "phone": r.get("phone"),
                        "website": r.get("url") or r.get("domain"),
                        "rating": rt.get("value") is not None and rt.get("votes_count") is not None,
                        "hours": read.hours(r.get("work_hours"))})
        return out
