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


VID = re.compile(r"(?:v=|youtu\.be/|/shorts/|/embed/)([A-Za-z0-9_-]{11})")
ID_KEYS = ("videoId", "video_id", "id", "vid")
URL_KEYS = ("url", "link", "videoUrl", "video_url", "href")


def video_id(x):
    """A video's id, whatever the vendor calls it: an 11-character id field, or the id in its link."""
    if not isinstance(x, dict):
        return None
    for k in ID_KEYS:
        v = x.get(k)
        if isinstance(v, dict):
            v = v.get("videoId")
        if isinstance(v, str) and re.fullmatch(r"[A-Za-z0-9_-]{11}", v):
            return v
    for k in URL_KEYS:
        m = VID.search(str(x.get(k) or ""))
        if m:
            return m.group(1)


def videos(obj):
    """The videos of a search answer: the longest list of dicts each naming a video (its id or its link). A rough
    count, for picking; the parse scripts read each vendor properly."""
    best = []

    def walk(o):
        nonlocal best
        if isinstance(o, list):
            vs = [x for x in o if video_id(x)]
            if len(vs) > len(best):
                best = vs
            for x in o:
                walk(x)
        elif isinstance(o, dict):
            for v in o.values():
                walk(v)
    walk(obj)
    return best
