"""Shared helpers: keys from .env, one timed HTTP call, raw answers kept locally (raw/, never committed)."""
import json, pathlib, time
import httpx

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"
INPUTS = json.loads((ROOT / "inputs.json").read_text())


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


def scrub(s):
    """No key is ever written: every value of .env is replaced, wherever it appears."""
    for v in env().values():
        if len(v) >= 8:
            s = s.replace(v, "<key>")
    return s


def save(vendor, job, key, answer):
    p = RAW / vendor / job / f"{key}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(scrub(json.dumps(answer, ensure_ascii=False, indent=1)))
    return p
