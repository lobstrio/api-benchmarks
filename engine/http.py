"""Calling an API: keys from .env, one timed call, the raw answers kept on disk (raw/, never committed), and a dry mode
that sends nothing: it shows each request and answers it from the raw answers on disk."""
import json, pathlib, time
import httpx

REPO = pathlib.Path(__file__).resolve().parents[1]

# Set by engine.spec.load() for the operation at hand.
ROOT = REPO     # the operation's folder: its .env, its raw/
KEYS = {}       # a key name an adapter asks for -> the name it has in .env (another account, for this operation)
TIMEOUT = 120   # seconds, unless the adapter says otherwise
FOLLOW = False  # follow redirects

# Dry mode: DRY is a list that receives each request (with TAG: the API and the search it is for); QUEUE holds the
# answers to give, in order; past them, a request gets an empty object (an empty page), or a finished run for an Apify
# Actor. No key is read: an adapter gets "<KEY_NAME>" in its place.
DRY, TAG, QUEUE = None, {}, []

_env = None


def env():
    """The keys: .env at the root of the repo, then the operation's own .env, which wins."""
    global _env
    if _env is None:
        _env = {}
        for p in (REPO / ".env", ROOT / ".env"):
            if p.exists():
                for line in p.read_text().splitlines():
                    if "=" in line and not line.startswith("#"):
                        k, v = line.split("=", 1)
                        _env[k.strip()] = v.strip()
    return _env


def key(name):
    name = KEYS.get(name, name)
    return f"<{name}>" if DRY is not None else env()[name]


def call(method, url, **kw):
    """One attempt, no retry: what a single call returns is what is measured."""
    t0 = time.perf_counter()
    try:
        r = send(method, url, timeout=kw.pop("timeout", TIMEOUT), follow_redirects=kw.pop("follow_redirects", FOLLOW), **kw)
        try:
            j = r.json()
        except Exception:
            j = None
        return {"status": r.status_code, "seconds": round(time.perf_counter() - t0, 3), "bytes": len(r.content),
                "json": j, "text": None if j is not None else r.text[:2000],
                "quota": {h: r.headers[h] for h in r.headers if "ratelimit" in h.lower() or "remaining" in h.lower()}}
    except Exception as e:  # a network error is the API's failure for this call
        return {"status": None, "seconds": round(time.perf_counter() - t0, 3), "bytes": 0, "json": None,
                "text": f"{type(e).__name__}: {e}"[:500]}


def send(method, url, **kw):
    if DRY is None:
        return httpx.request(method, url, **kw)
    DRY.append({**TAG, "request": request(method, url, **kw)})
    return Canned(QUEUE.pop(0) if QUEUE else finished(url))


def request(method, url, **kw):
    """A request as it is given to httpx, its defaults left out: what the dry mode shows."""
    out = {"method": method, "url": url}
    for k in ("params", "headers", "json", "content", "data", "timeout", "follow_redirects"):
        v = kw.get(k)
        if v is None or (k == "follow_redirects" and v is False):
            continue
        out[k] = [list(x) for x in v.items()] if k in ("params", "headers") and isinstance(v, dict) else v
    return out


def finished(url):
    if "/actor-runs/" in url or url.endswith("/runs"):
        return {"status": 201, "json": {"data": {"id": "dry-run", "status": "SUCCEEDED", "defaultDatasetId": "dry-dataset",
                                                 "usageTotalUsd": 0, "chargedEventCounts": {}}}}
    if url.endswith("/users/me/limits"):
        return {"status": 200, "json": {"data": {"current": {"monthlyUsageUsd": 0}, "limits": {}}}}
    return {"status": 200, "json": {}}


class Canned:
    """An answer from disk, shaped as httpx's response."""
    def __init__(self, a):
        self.status_code = a.get("status") or 200
        self._json = a.get("json")
        self.text = a.get("text") or json.dumps(self._json)
        self.content = self.text.encode()
        self.headers = {}

    def json(self):
        if self._json is None:
            raise ValueError("no JSON")
        return self._json


def save(path, answer):
    """Writes an answer under the operation's raw/ (nothing in dry mode)."""
    p = ROOT / "raw" / path
    if DRY is None:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(answer, ensure_ascii=False, indent=1))
    return p


VOID_WORDS = ("account limit", "credits", "searches for the month", "usage hard limit", "monthly usage", "quota",
              "exhausted", "not-enough-usage", "concurrency_limit", "calls at a time", "limit-exceeded", "quotaexceeded",
              "run out of searches", "not subscribed", "exceeded", "upgrade your plan", "insufficient")


def void(answer):
    """A call refused for our own account (no credits left, plan limit, the plan's calls at a time, not subscribed): ours,
    not the API's; kept out of the counts. An answer marked "void" (or "void_reason") by hand says why (an Actor run its
    log shows stopped by our account's limit)."""
    if not isinstance(answer, dict):
        return False
    if answer.get("void") or answer.get("void_reason"):
        return True
    j = answer.get("json")
    text = (str(j) if j is not None else (answer.get("text") or "")).lower()
    return answer.get("status") == 402 or (answer.get("status") in (401, 403, 429) and any(w in text for w in VOID_WORDS))


def busy(answer):
    """Refused because the plan's calls at a time were all in progress (a key shared with other runs): asked again."""
    return isinstance(answer, dict) and answer.get("status") == 429 and \
        "concurren" in str(answer.get("json") or answer.get("text") or "").lower()


def ok(answer):
    return isinstance(answer, dict) and answer.get("status") in (200, 201)
