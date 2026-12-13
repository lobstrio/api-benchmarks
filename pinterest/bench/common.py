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


PIN = re.compile(r"pinterest\.[a-z.]+/pin/(\d{6,25})")
NUM_KEYS = ("pin_id", "pinId", "id", "entityId", "pin_number")
URL_KEYS = ("url", "pin_link", "pin_url", "pinUrl", "pinLink", "share_url", "input_url", "URL")


def pin_number(x):
    """A pin's number, whatever the vendor calls it: a digits-only id field, or the number in its pinterest.com/pin/
    address. None for a pin known only by an encrypted id (e1_...), as Pinterest's signed-out search lists them."""
    if not isinstance(x, dict):
        return None
    for k in URL_KEYS:
        m = PIN.search(str(x.get(k) or ""))
        if m:
            return m.group(1)
    for k in NUM_KEYS:
        v = x.get(k)
        if isinstance(v, (str, int)) and re.fullmatch(r"\d{6,25}", str(v)):
            return str(v)


def pin_key(x):
    """Any id of a pin, its number or an encrypted one, to count and de-duplicate a page's pins."""
    if not isinstance(x, dict):
        return None
    n = pin_number(x)
    if n:
        return n
    for k in ("id", "pin_id", "pinId", "node_id"):
        v = x.get(k)
        if isinstance(v, str) and len(v) >= 6 and any(i in json.dumps(x)[:4000] for i in ("pinimg", "image", "images")):
            return v


def pins(obj):
    """The pins of a search answer: the longest list of dicts each holding a pin id. A rough count, for picking; the
    parse scripts read each vendor properly."""
    best = []

    def walk(o):
        nonlocal best
        if isinstance(o, dict) and o and all(str(k).isdigit() for k in o):
            o = list(o.values())  # lists sent as {"0": ..., "1": ...}
        if isinstance(o, list):
            ls = [x for x in o if pin_key(x)]
            if len(ls) > len(best):
                best = ls
            for x in o:
                walk(x)
        elif isinstance(o, dict):
            for v in o.values():
                walk(v)
    walk(obj)
    return best
