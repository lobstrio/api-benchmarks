"""Helpers the adapters of one site share: an id read from a record's link, a Google Maps point."""
import re

ASIN = re.compile(r"^[A-Z0-9]{10}$")
DP = re.compile(r"/(?:dp|gp/product)/([A-Z0-9]{10})")
ITEM = re.compile(r"/itm/(?:[^/?\"']+/)?(\d{9,13})")


def asin(r):
    """An Amazon product's ASIN, from its record (or from its /dp/ link where the record has none)."""
    a = r.get("asin") or r.get("ASIN")
    if isinstance(a, str) and ASIN.match(a.upper()):
        return a.upper()
    for k in ("url", "link", "product_url"):
        m = DP.search(str(r.get(k) or ""))
        if m:
            return m.group(1)
    return None


def flag(v):
    return v is True or (isinstance(v, str) and v.lower() in ("true", "sponsored"))


def products(rows):
    """Amazon products as (asin, sponsored), from (record, its sponsored value) pairs; those without an ASIN left out."""
    return [{"id": asin(r), "sponsored": flag(s)} for r, s in rows if isinstance(r, dict) and asin(r)]


def inner(blocks):
    """The products held by blocks (a brand's carousel, a video)."""
    return [p for b in blocks or [] if isinstance(b, dict) for p in b.get("products") or [] if isinstance(p, dict)]


def ebay_item(url):
    """An eBay item number, from a listing's link."""
    m = ITEM.search(url or "")
    return m.group(1) if m else None


def listings(rows):
    """eBay listings as {id, price}, from (item number, price) pairs."""
    return [{"id": str(i) if i else None, "price": p} for i, p in rows]


def homes(rows):
    """Zillow homes as {id, record}, from (zpid, record) pairs; those without a zpid left out."""
    return [{"id": str(i), "record": r} for i, r in rows if i is not None]


def hours(v):
    return bool(v) and v not in ("", [], {}, None)


def d(x):
    return x if isinstance(x, dict) else {}


def l(x):
    return x if isinstance(x, list) else []


def ll(s):
    """A Google Maps point and zoom as the search APIs take it: @lat,lng,zoomz."""
    return f"@{s['lat']},{s['lng']},{s['zoom']}z"
