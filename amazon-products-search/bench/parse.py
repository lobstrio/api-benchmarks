"""What a search answer holds, read the same way for every API: the products it lists, each once by its ASIN (a
product an API gives without an ASIN, but with its /dp/ link, is read from the link). A product counts whether it is a
result or an ad (a result marked Sponsored, a brand's carousel, a video's products): each API's answer is read where
that API puts them, and the ads are flagged."""
import json, re
from common import RAW

ASIN = re.compile(r"^[A-Z0-9]{10}$")
DP = re.compile(r"/(?:dp|gp/product)/([A-Z0-9]{10})")


def _asin(r):
    a = r.get("asin") or r.get("ASIN")
    if isinstance(a, str) and ASIN.match(a.upper()):
        return a.upper()
    for k in ("url", "link", "product_url"):
        m = DP.search(str(r.get(k) or ""))
        if m:
            return m.group(1)
    return None


def _flag(v):
    return v is True or (isinstance(v, str) and v.lower() in ("true", "sponsored"))


def _inner(blocks):
    return [p for b in blocks or [] if isinstance(b, dict) for p in b.get("products") or [] if isinstance(p, dict)]


def rows(vendor, a):
    """The products of one answer, in the API's order: (asin, sponsored)."""
    j = a.get("json") if isinstance(a, dict) else None
    d = j if isinstance(j, dict) else {}
    if vendor == "lobstr":
        out = [(r, r.get("is_sponsored")) for r in d.get("results") or []]
    elif vendor == "rainforest":
        out = [(r, r.get("sponsored")) for r in d.get("search_results") or []]
        out += [(r, True) for r in _inner(d.get("ad_blocks")) + _inner(d.get("video_blocks"))]
    elif vendor == "serpapi":
        out = [(r, r.get("sponsored")) for r in d.get("organic_results") or []]
        out += [(r, True) for r in _inner(d.get("featured_products")) + _inner(d.get("video_results"))]
    elif vendor == "scraperapi":
        out = [(r, r.get("is_sponsored")) for r in d.get("results") or []] + [(r, True) for r in d.get("ads") or []]
    elif vendor == "hasdata":
        out = [(r, r.get("isSponsored")) for r in d.get("productResults") or []] + [(r, True) for r in d.get("ads") or []]
    elif vendor == "rapidapi":
        out = [(r, r.get("is_sponsored")) for r in (d.get("data") or {}).get("products") or []]
    elif vendor == "apify":
        out = [(r, r.get("isSponsored")) for r in (j if isinstance(j, list) else [])]
    else:
        raise KeyError(vendor)
    return [(_asin(r), _flag(s)) for r, s in out if isinstance(r, dict) and _asin(r)]


def products(vendor, a):
    """Distinct products of one answer: all of them, and those it lists as results (not ads)."""
    rs = rows(vendor, a)
    every = list(dict.fromkeys(x for x, _ in rs))
    results = list(dict.fromkeys(x for x, s in rs if not s))
    return every, results


def answer(vendor, search_id):
    p = RAW / vendor / "search" / f"{search_id}.json"
    return json.loads(p.read_text()) if p.exists() else None
