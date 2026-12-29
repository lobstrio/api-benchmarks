"""Outscraper: api.app.outscraper.com, X-API-KEY (app.outscraper.com/api-docs)."""
from engine.http import call, key
from engine import read
from engine.read import d

KEY = "OUTSCRAPER_API_KEY"


def balance():
    j = d(call("GET", "https://api.app.outscraper.com/profile/balance", headers={"X-API-KEY": key(KEY)}, timeout=30)["json"])
    return {"balance": j.get("balance"), "account_balance": j.get("account_balance"),
            "upcoming_invoice_usd": d(j.get("upcoming_invoice")).get("total")}


class google_maps_places_search:
    """/google-maps-search: the words, 20 places, language en, region US, the point; synchronous."""
    def search(s):
        return call("POST", "https://api.app.outscraper.com/google-maps-search", headers={"X-API-KEY": key(KEY)},
                    json={"query": [s["query"]], "limit": 20, "language": "en", "region": "US",
                          "coordinates": f"{s['lat']},{s['lng']}", "async": False}, timeout=300)

    def records(j):
        dd = j.get("data")
        out = []
        for r in dd[0] if dd and isinstance(dd[0], list) else (dd or []):
            out.append({"id": r.get("place_id"), "data_id": r.get("google_id"), "name": r.get("name"),
                        "categories": r.get("subtypes") or r.get("type") or r.get("category"),
                        "address": r.get("address") or r.get("full_address"),
                        "coordinates": r.get("latitude") is not None, "lat": r.get("latitude"), "lng": r.get("longitude"),
                        "rating_v": r.get("rating"), "count_v": r.get("reviews"), "phone": r.get("phone"),
                        "website": r.get("website") or r.get("site"),
                        "rating": r.get("rating") is not None and r.get("reviews") is not None,
                        "hours": read.hours(r.get("working_hours"))})
        return out
