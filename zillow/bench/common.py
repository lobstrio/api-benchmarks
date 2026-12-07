"""Shared helpers: keys from the .env files, one timed HTTP call, raw answers kept locally (raw/, never committed)."""
import json, pathlib, time
import httpx

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"
# The keys of the Google Maps test (1 December 2026, ../google-maps/.env), then this test's own (ZillAPI, RealtyAPI, OpenWeb Ninja).
ENVS = [p for p in (ROOT.parent / "google-maps" / ".env", ROOT / ".env") if p.exists()]


def env():
    keys = {}
    for f in ENVS:
        for line in f.read_text().splitlines():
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


NAMES = ("name", "title", "business_name", "businessName")


def items(obj, want=NAMES, least=1):
    """The longest list of dicts in an answer whose items carry one of `want` keys: the businesses of a search page,
    the reviews of a reviews page. A rough count, for paging; parse.py reads each vendor properly."""
    best = []

    def walk(o):
        nonlocal best
        if isinstance(o, list):
            ds = [x for x in o if isinstance(x, dict) and any(k in x for k in want)]
            if len(ds) >= least and len(ds) > len(best):
                best = ds
            for x in o:
                walk(x)
        elif isinstance(o, dict):
            for v in o.values():
                walk(v)
    walk(obj)
    return best


def homes(obj):
    """The homes of an answer: the longest list of dicts each holding a zpid, directly or in a child dict (RealtyAPI's
    searchResults[].property). A rough count, for paging and picking; the parse scripts read each vendor properly."""
    best = []

    def home(x):
        if not isinstance(x, dict):
            return None
        if "zpid" in x or ("id" in x and "url" in x and "zillow.com" in str(x.get("url"))):
            return x
        for v in x.values():
            if isinstance(v, dict) and "zpid" in v:
                return v

    def walk(o):
        nonlocal best
        if isinstance(o, list):
            hs = [h for h in (home(x) for x in o) if h is not None]
            if len(hs) > len(best):
                best = hs
            for x in o:
                walk(x)
        elif isinstance(o, dict):
            for v in o.values():
                walk(v)
    walk(obj)
    return best
