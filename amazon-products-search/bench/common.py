"""Shared helpers: keys from .env, one timed HTTP call, raw answers kept locally (raw/, never committed)."""
import json, pathlib, time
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


def save(vendor, op, key, answer):
    p = RAW / vendor / op / f"{key}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(answer, ensure_ascii=False, indent=1))
    return p


def inputs():
    return json.loads((ROOT / "inputs.json").read_text())


VOID_WORDS = ("account limit", "credits", "searches for the month", "usage hard limit", "monthly usage", "quota",
              "exhausted", "not-enough-usage", "concurrency_limit", "calls at a time")


def void(answer):
    """A call refused for our own account (no credits left, plan limit, the plan's calls at a time): ours, not the
    vendor's; kept out of the counts. An answer marked "void" by hand says why (an Actor run its log shows stopped by
    our account's limit)."""
    if isinstance(answer, dict) and answer.get("void"):
        return True
    j = answer.get("json") if isinstance(answer, dict) else None
    text = (str(j) if j is not None else (answer.get("text") or "")).lower()
    return answer.get("status") == 402 or (answer.get("status") in (401, 403, 429) and any(w in text for w in VOID_WORDS))
