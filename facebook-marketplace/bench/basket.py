"""The fields we look for in a listing, the same basket for every API: a field counts when the record carries a
non-empty value under a key that names it. Keys are matched on the record flattened to dotted paths."""
import re

SEARCH = {
    "link": (r"(url|link|listingUrl)$", lambda v: "/marketplace/item/" in str(v)),
    "title": (r"(^|\.)(title|marketplace_listing_title|name)$", None),
    "price": (r"(price\.amount|extracted_price|^price$|priceAmount|final_price|initial_price)$", None),
    "city": (r"(city|location_text\.text|location_text|^location$|location\.name|location\.text)$", lambda v: not str(v).isdigit()),
    "date listed": (r"(creation_time|created_at|createdAt|iso_date|listed_at|date_listed|listing_date)$", None),
    "photo": (r"(photo|image|thumbnail|images)", lambda v: str(v).startswith("http")),
    "seller name": (r"seller\w*\.name$", None),
    "seller id": (r"(seller\w*\.(id|user_id)|^profile_id)$", None),
    "sold or pending": (r"(is_sold|isSold|is_pending|^status$|availability)$", lambda v: v is not None),
    "delivery": (r"deliver", None),
    "mileage": (r"(mileage|odometer|subtitle|details|custom_subtitles|car_miles)",
                lambda v: isinstance(v, (int, float)) or re.search(r"\d.*(miles|mi\b|km)", str(v), re.I)),
    "category": (r"(category_id|categoryId|category|category\.id)$", None),
}

GET = {  # the link is left out: a listing read whole is asked for by its link or its id
    **{k: v for k, v in SEARCH.items() if k != "link"},
    "description": (r"(description|redacted_description\.text)$", lambda v: len(str(v)) > 3),
    "condition": (r"condition", None),
    "all photos": (r"(listing_photos|images|photos)$", lambda v: str(v) not in ("list[0]", "list[1]") and ("list[" in str(v) or " | " in str(v))),
    "coordinates": (r"(latitude|lat)$", None),
    "car make": (r"(make|vehicle_make_display_name)", None),
    "car model": (r"(model|vehicle_model_display_name)$", None),
    "transmission": (r"transmission", None),
    "seller joined": (r"(join|joined)", None),
    "seller rating": (r"seller.*(rating\.value|rating_avg|\.rating|ratings_average)$",
                      lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0),
    "seller review text": (r"seller.*reviews.*\.text$", lambda v: len(str(v)) > 3),
}


def flat(o, p=""):
    out = {}
    if isinstance(o, dict) and o and all(str(k).isdigit() for k in o):
        o = list(o.values())
    if isinstance(o, dict):
        for k, v in o.items():
            out.update(flat(v, f"{p}.{k}" if p else str(k)))
    elif isinstance(o, list) and o and not any(isinstance(x, (dict, list)) for x in o):
        out[p] = " | ".join(map(str, o))  # a list of words: its words, so "82K miles" in a subtitles list counts
    elif isinstance(o, list):
        out[p] = f"list[{len(o)}]"
        for x in o:
            for k, v in flat(x, p).items():
                out.setdefault(k, v)
    else:
        out[p] = o
    return out


def has(record, basket):
    f = {k: v for k, v in flat(record).items() if v not in (None, "", "list[0]", {}, [])}
    got = []
    for name, (key, ok) in basket.items():
        if any(re.search(key, k) and (ok is None or ok(v)) for k, v in f.items()):
            got.append(name)
    return got
