"""Reads every raw search answer into the same basket of fields (README: basket A)."""
import json
import re
from common import RAW

BASKET = ["name", "categories", "address", "coordinates", "phone", "website", "rating", "hours"]


def _hours(v):
    return bool(v) and v not in ("", [], {}, None)


def places(vendor, search_id):
    p = RAW / vendor / "search" / f"{search_id}.json"
    if not p.exists():
        return None
    a = json.loads(p.read_text())
    j = a["json"]
    out = []
    try:
        if vendor in ("serpapi", "searchapi", "scrapingdog", "scrapebadger"):
            rows = j.get("local_results") or j.get("search_results") or j.get("results") or []
            for r in rows:
                g = r.get("gps_coordinates") or {}
                out.append({"place_id": r.get("place_id"), "data_id": r.get("data_id"), "name": r.get("title"),
                            "categories": r.get("types") or r.get("type"), "address": r.get("address"),
                            "coordinates": (g.get("latitude") if g.get("latitude") is not None else g.get("lat")) is not None,
                            "lat": g.get("latitude", g.get("lat")), "lng": g.get("longitude", g.get("lng")),
                            "phone": r.get("phone"), "website": r.get("website"),
                            "rating_v": r.get("rating"), "count_v": r.get("reviews") if r.get("reviews") is not None else r.get("reviews_count"),
                            "rating": r.get("rating") is not None and (r.get("reviews") or r.get("reviews_count")) is not None,
                            "hours": _hours(r.get("operating_hours") or r.get("open_hours"))})
        elif vendor == "serper":
            for r in j.get("places") or []:
                out.append({"place_id": r.get("placeId"), "data_id": r.get("fid"), "name": r.get("title"),
                            "categories": r.get("types") or r.get("type"), "address": r.get("address"),
                            "coordinates": r.get("latitude") is not None, "lat": r.get("latitude"), "lng": r.get("longitude"),
                            "rating_v": r.get("rating"), "count_v": r.get("ratingCount"), "phone": r.get("phoneNumber"),
                            "website": r.get("website"),
                            "rating": r.get("rating") is not None and r.get("ratingCount") is not None,
                            "hours": _hours(r.get("openingHours"))})
        elif vendor == "hasdata":
            for r in j.get("localResults") or []:
                g = r.get("gpsCoordinates") or {}
                out.append({"place_id": r.get("placeId"), "data_id": r.get("dataId"), "name": r.get("title"),
                            "categories": r.get("types") or r.get("type"), "address": r.get("address"),
                            "coordinates": g.get("latitude") is not None, "lat": g.get("latitude"), "lng": g.get("longitude"),
                            "rating_v": r.get("rating"), "count_v": r.get("reviews"), "phone": r.get("phone"),
                            "website": r.get("website"),
                            "rating": r.get("rating") is not None and r.get("reviews") is not None,
                            "hours": _hours(r.get("workingHours"))})
        elif vendor == "dataforseo":
            for r in (j["tasks"][0]["result"] or [{}])[0].get("items") or []:
                rt = r.get("rating") or {}
                out.append({"place_id": r.get("place_id"), "data_id": r.get("feature_id"), "name": r.get("title"),
                            "categories": r.get("category"), "address": r.get("address"),
                            "coordinates": r.get("latitude") is not None, "lat": r.get("latitude"), "lng": r.get("longitude"),
                            "rating_v": rt.get("value"), "count_v": rt.get("votes_count"), "phone": r.get("phone"),
                            "website": r.get("url") or r.get("domain"),
                            "rating": rt.get("value") is not None and rt.get("votes_count") is not None,
                            "hours": _hours(r.get("work_hours"))})
        elif vendor == "apify":
            for r in j or []:
                loc = r.get("location") or {}
                out.append({"place_id": r.get("placeId"), "data_id": r.get("fid"), "name": r.get("title"),
                            "categories": r.get("categories") or r.get("categoryName"), "address": r.get("address"),
                            "coordinates": loc.get("lat") is not None, "lat": loc.get("lat"), "lng": loc.get("lng"),
                            "rating_v": r.get("totalScore"), "count_v": r.get("reviewsCount"), "phone": r.get("phone"),
                            "website": r.get("website"),
                            "rating": r.get("totalScore") is not None and r.get("reviewsCount") is not None,
                            "hours": _hours(r.get("openingHours"))})
        elif vendor == "google":
            for r in j.get("places") or []:
                loc = r.get("location") or {}
                out.append({"place_id": r.get("id"), "data_id": None, "name": (r.get("displayName") or {}).get("text"),
                            "categories": r.get("types"), "address": r.get("formattedAddress"),
                            "coordinates": loc.get("latitude") is not None, "lat": loc.get("latitude"), "lng": loc.get("longitude"),
                            "rating_v": r.get("rating"), "count_v": r.get("userRatingCount"), "phone": r.get("nationalPhoneNumber"),
                            "website": r.get("websiteUri"),
                            "rating": r.get("rating") is not None and r.get("userRatingCount") is not None,
                            "hours": _hours(r.get("regularOpeningHours"))})
        elif vendor == "lobstr":
            for r in j.get("results") or []:
                loc = r.get("location") or {}
                rt = r.get("rating") or {}
                out.append({"place_id": r.get("id"), "data_id": (r.get("ids") or {}).get("feature_id"), "name": r.get("name"),
                            "categories": r.get("categories"), "address": (r.get("address") or {}).get("full"),
                            "coordinates": loc.get("latitude") is not None, "lat": loc.get("latitude"), "lng": loc.get("longitude"),
                            "rating_v": rt.get("value"), "count_v": rt.get("count"), "phone": r.get("phone"),
                            "website": r.get("website_url"),
                            "rating": rt.get("value") is not None and rt.get("count") is not None,
                            "hours": _hours(r.get("hours"))})
        elif vendor == "outscraper":
            d = j.get("data")
            rows = d[0] if d and isinstance(d[0], list) else (d or [])
            for r in rows:
                out.append({"place_id": r.get("place_id"), "data_id": r.get("google_id"), "name": r.get("name"),
                            "categories": r.get("subtypes") or r.get("type") or r.get("category"),
                            "address": r.get("address") or r.get("full_address"),
                            "coordinates": r.get("latitude") is not None, "lat": r.get("latitude"), "lng": r.get("longitude"),
                            "rating_v": r.get("rating"), "count_v": r.get("reviews"), "phone": r.get("phone"),
                            "website": r.get("website") or r.get("site"),
                            "rating": r.get("rating") is not None and r.get("reviews") is not None,
                            "hours": _hours(r.get("working_hours"))})
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}", "status": a["status"]}
    for o in out:
        o["phone_v"], o["website_v"] = digits(o["phone"]), domain(o["website"])
        for k in BASKET:
            o[k] = bool(o[k]) if not isinstance(o[k], bool) else o[k]
    return {"status": a["status"], "seconds": a["seconds"], "bytes": a["bytes"], "places": out}


def digits(v):
    d = re.sub(r"\D", "", v or "")
    return d[-10:] if len(d) >= 10 else None


def domain(v):
    m = re.match(r"^(?:https?://)?(?:www\.)?([^/?#]+)", (v or "").strip().lower())
    return m.group(1) if m and "." in m.group(1) else None
