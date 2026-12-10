"""Shared helpers: keys from .env, one timed HTTP call, raw answers kept locally (raw/, never committed)."""
import json, pathlib, re, time
import httpx

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"


def env():
    keys = {}
    for line in (ROOT / ".env").read_text().splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            keys[k.strip()] = v.strip()
    return keys


def call(method, url, **kw):
    """One attempt, no retry: what a single call returns is what is measured."""
    t0 = time.perf_counter()
    try:
        r = httpx.request(method, url, timeout=kw.pop("timeout", 180), follow_redirects=True, **kw)
        j = _json(r)
        return {"status": r.status_code, "seconds": round(time.perf_counter() - t0, 3), "bytes": len(r.content),
                "json": j, "text": None if j is not None else r.text[:2000]}
    except Exception as e:  # a network error is the vendor's failure for this call
        return {"status": None, "seconds": round(time.perf_counter() - t0, 3), "bytes": 0, "json": None,
                "text": f"{type(e).__name__}: {str(e)[:300]}"}


def _json(r):
    try:
        return r.json()
    except Exception:
        return None


def save(vendor, job, key, answer):
    p = RAW / vendor / job / f"{key}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(answer, ensure_ascii=False, indent=1))
    return p


ITEM = re.compile(r"/marketplace/item/(\d{8,20})")
ID_KEYS = ("id", "listing_id", "item_id", "itemId", "product_id", "listingId")
URL_KEYS = ("url", "link", "listingUrl", "listing_url", "itemUrl", "item_url", "href", "marketplace_listing_url")


def listing_id(x):
    """A listing's id, whatever the vendor calls it: a digits-only id field, or the id in its link."""
    if not isinstance(x, dict):
        return None
    for k in URL_KEYS:
        m = ITEM.search(str(x.get(k) or ""))
        if m:
            return m.group(1)
    for k in ID_KEYS:
        v = x.get(k)
        if isinstance(v, (str, int)) and re.fullmatch(r"\d{8,20}", str(v)):
            return str(v)


def listings(obj):
    """The listings of a search answer: the longest list of dicts each naming a listing (its id or its link). A rough
    count, for picking; the parse scripts read each vendor properly."""
    best = []

    def walk(o):
        nonlocal best
        if isinstance(o, dict) and o and all(str(k).isdigit() for k in o):
            o = list(o.values())  # SociaVault sends its lists as {"0": ..., "1": ...}
        if isinstance(o, list):
            ls = [x for x in o if listing_id(x)]
            if len(ls) > len(best):
                best = ls
            for x in o:
                walk(x)
        elif isinstance(o, dict):
            for v in o.values():
                walk(v)
    walk(obj)
    return best
