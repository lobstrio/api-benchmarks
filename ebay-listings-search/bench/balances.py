"""What each account has left, by the APIs' own account routes, to measure what a run consumed (before and after).
Writes raw/balances-<label>.json (never committed). No key is ever printed.
Usage: python3 balances.py before|after|<label>"""
import datetime, json, sys
import httpx
sys.path.insert(0, ".")
import common

k = common.env()


def get(url, **kw):
    try:
        return httpx.get(url, timeout=30, **kw).json()
    except Exception as e:
        return {"error": type(e).__name__}


out = {"at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
s = get("https://serpapi.com/account.json", params={"api_key": k["SERPAPI_API_KEY"]})
out["serpapi"] = {"searches_left": s.get("total_searches_left"), "plan": s.get("plan_name")}
a = get("https://www.searchapi.io/api/v1/me", params={"api_key": k["SEARCHAPI_API_KEY"]}).get("account") or {}
out["searchapi"] = {"remaining_searches": a.get("remaining_searches"), "remaining_credits": a.get("remaining_credits")}
c = get("https://api.scraperapi.com/account", params={"api_key": k["SCRAPERAPI_API_KEY"]})
out["scraperapi"] = {"credits_left": c.get("creditsLeft"), "plan": c.get("planName")}
d = get("https://api.apify.com/v2/users/me/limits", params={"token": k["APIFY_TOKEN"]}).get("data") or {}
out["apify"] = {"usd_used_this_cycle": (d.get("current") or {}).get("monthlyUsageUsd"),
                "usd_limit": (d.get("limits") or {}).get("maxMonthlyUsageUsd")}
g = get("https://api.scrapingdog.com/account", params={"api_key": k["SCRAPINGDOG_API_KEY"]})
out["scrapingdog"] = {"request_limit": g.get("requestLimit"), "request_used": g.get("requestUsed"), "pack": g.get("pack")}
l = get("https://api.lobstr.io/v2/balance", headers={"Authorization": f"Bearer {k['LOBSTR_API_KEY']}"})
out["lobstr"] = {"credits": l.get("credits")}
# ReefAPI has no balance route in its docs: each answer states the credits it charged (meta.charged_credits).
label = sys.argv[1] if len(sys.argv) > 1 else "now"
common.RAW.mkdir(parents=True, exist_ok=True)
(common.RAW / f"balances-{label}.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
