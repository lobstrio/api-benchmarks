"""What each account has left, by the vendors' own account routes, to measure what a run consumed (before and
after). Writes raw/balances-<label>.json (never committed). No key is ever printed: a key is named, with the first 8
characters of its sha256 to tell two keys apart. Google (a daily quota) and TranscriptAPI have no such route.
Usage: python3 balances.py <label>"""
import datetime, hashlib, json, sys
import httpx
sys.path.insert(0, ".")
import common

k = common.env()


def fp(name):
    return hashlib.sha256(k[name].encode()).hexdigest()[:8] if k.get(name) else None


def get(url, **kw):
    try:
        return httpx.get(url, timeout=30, **kw).json()
    except Exception as e:
        return {"error": f"{type(e).__name__}"}


out = {"at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
s = get("https://serpapi.com/account.json", params={"api_key": k["SERPAPI_API_KEY"]})
out["serpapi"] = {"fp": fp("SERPAPI_API_KEY"), "searches_left": s.get("total_searches_left"), "plan": s.get("plan_name")}
a = get("https://www.searchapi.io/api/v1/me", params={"api_key": k["SEARCHAPI_API_KEY"]}).get("account") or {}
out["searchapi"] = {"fp": fp("SEARCHAPI_API_KEY"), "remaining_searches": a.get("remaining_searches")}
a = get("https://api.apify.com/v2/users/me/limits", params={"token": k["APIFY_TOKEN"]}).get("data") or {}
out["apify"] = {"fp": fp("APIFY_TOKEN"), "usd_used_this_cycle": (a.get("current") or {}).get("monthlyUsageUsd"),
                "usd_limit": (a.get("limits") or {}).get("maxMonthlyUsageUsd")}
s = get("https://api.supadata.ai/v1/me", headers={"x-api-key": k["SUPADATA_API_KEY"]})
out["supadata"] = {"fp": fp("SUPADATA_API_KEY"), "plan": s.get("plan"), "max_credits": s.get("maxCredits"),
                   "used_credits": s.get("usedCredits")}
l = get("https://api.lobstr.io/v2/balance", headers={"Authorization": f"Bearer {k['LOBSTR_API_KEY']}"})
out["lobstr"] = {"fp": fp("LOBSTR_API_KEY"), "credits": l.get("credits")}
label = sys.argv[1]
common.RAW.mkdir(exist_ok=True)
(common.RAW / f"balances-{label}.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
