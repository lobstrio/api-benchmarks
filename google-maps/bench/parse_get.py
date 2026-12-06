"""Reads every raw `get` answer into basket A (README), with values for the cross-checks."""
import json
from common import RAW, void
from parse import digits, domain, BASKET


def first(*vals):
    return next((v for v in vals if v not in (None, "", [], {})), None)


def record(vendor, j):
    """The place object of one answer, whatever the vendor wraps it in."""
    if vendor in ("serpapi", "scrapingdog"):
        return j.get("place_results")
    if vendor == "searchapi":
        return j.get("place_result")
    if vendor == "hasdata":
        return j.get("placeResults")
    if vendor == "serper":
        return (j.get("places") or [None])[0]
    if vendor == "scrapebadger":
        return j.get("place")
    if vendor == "dataforseo":
        return (((j.get("tasks") or [{}])[0].get("result") or [{}])[0].get("items") or [None])[0]
    if vendor == "outscraper":
        d = j.get("data") or [[]]
        d = d[0] if isinstance(d[0], list) else d
        return d[0] if d else None
    if vendor in ("apify", "brightdata"):
        return j[0] if isinstance(j, list) and j and not j[0].get("error") else None
    if vendor == "lobstr":
        return (j.get("results") or [None])[0]
    if vendor == "google":
        if not j.get("id"):
            return None
        r = dict(j)
        r["place_id"], r["title"] = j.get("id"), (j.get("displayName") or {}).get("text")
        r["address"], r["phone"], r["website"] = j.get("formattedAddress"), j.get("nationalPhoneNumber"), j.get("websiteUri")
        r["ratingCount"], r["openingHours"], r["gps_coordinates"] = j.get("userRatingCount"), j.get("regularOpeningHours"), j.get("location")
        return r


def place(vendor, place_id):
    p = RAW / vendor / "get" / f"{place_id}.json"
    if not p.exists():
        return None
    a = json.loads(p.read_text())
    if void(a):
        return None
    r = record(vendor, a["json"]) if a["json"] is not None and a["status"] in (200, 201) else None
    out = {"status": a["status"], "seconds": a["seconds"], "found": bool(r)}
    if not r:
        return out
    g = first(r.get("gps_coordinates"), r.get("gpsCoordinates"), r.get("location")) or {}
    rating = r.get("rating")
    rating_v, count_v = (rating.get("value"), first(rating.get("votes_count"), rating.get("count"))) if isinstance(rating, dict) else (
        first(rating, r.get("totalScore")), first(r.get("reviews") if isinstance(r.get("reviews"), (int, float)) else None,
                                                  r.get("reviews_count"), r.get("ratingCount"), r.get("reviewsCount")))
    out.update({
        "place_id": first(r.get("place_id"), r.get("placeId"), r.get("id")),
        "name": bool(first(r.get("title"), r.get("name"))),
        "categories": bool(first(r.get("types"), r.get("type"), r.get("categories"), r.get("category"), r.get("subtypes"), r.get("all_categories"))),
        "address": bool(first((r.get("address") or {}).get("full") if isinstance(r.get("address"), dict) else r.get("address"), r.get("full_address"))),
        "coordinates": first(g.get("latitude"), g.get("lat"), r.get("latitude"), r.get("lat")) is not None,
        "phone_v": digits(first(r.get("phone"), r.get("phoneNumber"), r.get("phone_number"))),
        "website_v": domain(first(r.get("website"), r.get("website_url"), r.get("open_website"), r.get("url") if vendor == "dataforseo" else None, r.get("domain"))),
        "rating_v": rating_v, "count_v": count_v,
        "hours": bool(first(r.get("operating_hours"), r.get("open_hours"), r.get("hours"), r.get("workingHours"),
                            r.get("openingHours"), r.get("working_hours"), r.get("work_time"), r.get("open_hours"))),
        "fields": len([k for k, v in r.items() if v not in (None, "", [], {})]),
        "values": leaves(r),
    })
    out["phone"], out["website"] = bool(out["phone_v"]), bool(out["website_v"])
    out["rating"] = rating_v is not None and count_v is not None
    return out


def leaves(v):
    """Filled values at every depth: an address as one object (street, city, postal code) counts as its parts,
    so nested and flat schemas compare. A list counts its items' values."""
    if isinstance(v, dict):
        return sum(leaves(x) for x in v.values())
    if isinstance(v, list):
        return sum(leaves(x) for x in v)
    return 0 if v in (None, "", False) else 1
