"""ZillAPI: api.zillapi.com/v1, Bearer key, 1 credit a home (zillapi.com/api/listings)."""
from engine.http import call, key
from engine import read
from engine.read import d

KEY = "ZILLAPI_API_KEY"


def balance():
    j = d(call("GET", "https://api.zillapi.com/v1/me", headers={"Authorization": f"Bearer {key(KEY)}"}, timeout=30)["json"])
    return {"credits": d(d(j.get("data")).get("credits")).get("balance")}


class zillow_homes_search:
    """/v1/listings: a search by map box, up to 50 homes; no page."""
    def search(s):
        b = s["bounds"]
        return call("GET", "https://api.zillapi.com/v1/listings", headers={"Authorization": f"Bearer {key(KEY)}"},
                    params={"status": "for_sale", "bbox": f"{b['west']},{b['south']},{b['east']},{b['north']}",
                            "location": s["location"], "max_items": 50})

    def page(s, n, prev):
        return zillow_homes_search.search(s) if n == 1 else None

    def records(j):
        return read.homes((x.get("zpid"), x) for x in (j or {}).get("data") or []) if isinstance(j, dict) else []
