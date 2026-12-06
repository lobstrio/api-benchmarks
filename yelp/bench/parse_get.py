"""What each vendor's answer for a business holds, as the same basket of fields: results/get.json and a table.
A field counts as filled when the answer has a non-empty value under one of its names, at any depth (the names each
vendor uses, read on their answers of 06/12/2026). A website counts only when it is not a yelp.com address."""
import json, statistics
from collections import defaultdict
from common import ROOT

BASKET = {
    "phone": ("phone", "display_phone", "localized_phone", "dialable_phone", "phone_number", "phoneNumber"),
    "website": ("website", "website_url", "websiteUrl", "business_website", "BusinessUrl", "biz_website", "site"),
    "address": ("address1", "street_address", "streetAddress", "full_address", "address", "localized_address",
                "address_lines", "street"),
    "postal code": ("zip", "zip_code", "postal_code", "postalCode", "zipcode", "postcode"),
    "coordinates": ("latitude", "lat", "gps_coordinates", "coordinates"),
    "rating": ("rating", "avg_rating", "stars"),
    "review count": ("review_count", "reviewCount", "reviews_count", "reviews"),
    "hours": ("hours", "business_hours", "localized_hours", "operation_hours", "opening_hours", "openHours", "hours_of_operation"),
    "categories": ("categories", "category"),
    "price": ("price", "localized_price", "price_range", "priceRange"),
    "amenities": ("amenities", "attributes", "localized_attributes", "features", "highlights"),
    "photos": ("photos", "images", "photo_urls", "allImagesUrl"),
    "owner / history": ("from_this_business", "about", "history", "year_established", "specialties", "owner",
                        "business_owner", "about_the_business", "from_the_business"),
    "health inspection": ("health_score", "health_inspections", "health_inspection"),
    "popular dishes / menu": ("popular_dishes", "popularDishes", "menu", "menu_url", "menuUrl"),
}


def root(vendor, j):
    if j is None:
        return None
    if vendor == "serpapi":
        return j.get("place_results")
    if vendor == "searchapi":
        return j.get("place_result")
    if vendor == "hasdata":
        return j.get("placeResult")
    if vendor == "lobstr":
        return (j.get("results") or [None])[0]
    if vendor == "outscraper":
        d = j.get("data") or []
        d = d[0] if d else None
        d = d[0] if isinstance(d, list) and d else d
        return None if not isinstance(d, dict) or set(d) <= {"query"} else d  # the query alone: no business
    if isinstance(j, list):
        return j[0] if j and isinstance(j[0], dict) and not j[0].get("error") else None
    return j


def nonempty(v):
    """A value with something in it: an object counts only if one of its values does (an `about` of nulls is none)."""
    if isinstance(v, dict):
        return any(nonempty(x) for x in v.values())
    if isinstance(v, list):
        return any(nonempty(x) for x in v)
    if isinstance(v, str):
        return bool(v.strip()) and v.strip() not in ("[]", "{}")
    return v not in (None, 0, False)


def filled(o, names, depth=0, website=False):
    if depth > 5:
        return False
    if isinstance(o, dict):
        for k, v in o.items():
            if k in names and nonempty(v) and not (website and "yelp.com" in str(v)):
                if website and not isinstance(v, str):
                    continue
                return True
        return any(filled(v, names, depth + 1, website) for v in o.values() if isinstance(v, (dict, list)))
    if isinstance(o, list):
        return any(filled(v, names, depth + 1, website) for v in o[:50])
    return False


if __name__ == "__main__":
    calls = [json.loads(l) for l in open(ROOT / "results" / "calls.jsonl") if '"job": "get"' in l]
    last = {}
    for c in calls:  # the last attempt per vendor and business (a rerun after an adapter fix replaces the first)
        last[(c["vendor"], c["target"])] = c
    out = {}
    for vdir in sorted((ROOT / "raw").iterdir()):
        v = vdir.name
        files = sorted((vdir / "get").glob("*.json")) if (vdir / "get").exists() else []
        if not files:
            continue
        rows, secs = defaultdict(int), []
        ok = empty = 0
        for f in files:
            a = json.loads(f.read_text())
            r = root(v, a.get("json")) if a["status"] in (200, 201) else None
            if not r:
                empty += a["status"] in (200, 201)
                continue
            ok += 1
            secs.append(a["seconds"])
            for field, names in BASKET.items():
                rows[field] += filled(r, names, website=field == "website") or (
                    field == "review count" and isinstance(r.get("rating"), dict) and bool(r["rating"].get("count")))
        out[v] = {"asked": len(files), "answered": ok, "empty": empty, "median_seconds": round(statistics.median(secs), 1) if secs else None,
                  "fields": {k: rows[k] for k in BASKET}}
    (ROOT / "results" / "get.json").write_text(json.dumps(out, indent=1))
    vs = list(out)
    print("field".ljust(22) + "".join(v[:10].rjust(11) for v in vs))
    print("answered".ljust(22) + "".join(f"{out[v]['answered']}/{out[v]['asked']}".rjust(11) for v in vs))
    print("median s".ljust(22) + "".join(str(out[v]["median_seconds"]).rjust(11) for v in vs))
    for k in BASKET:
        print(k.ljust(22) + "".join(f"{out[v]['fields'][k]}".rjust(11) for v in vs))
