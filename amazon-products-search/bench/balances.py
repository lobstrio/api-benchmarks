"""What each account has left, by the vendors' own account routes, to measure what a run consumed (before and
after). Writes raw/balances-<label>.json (never committed). No key is ever printed.
Usage: python3 balances.py before|after"""
import datetime, json, sys
import httpx
sys.path.insert(0, ".")
import common

k = common.env()


def get(url, **kw):
    try:
        return httpx.get(url, timeout=30, **kw).json()
    except Exception as e:
        return {"error": f"{type(e).__name__}"}


out = {"at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
l = get("https://api.lobstr.io/v2/balance", headers={"Authorization": f"Bearer {k['LOBSTR_API_KEY']}"})
out["lobstr"] = {"credits": l.get("credits")}
r = (get("https://api.rainforestapi.com/account", params={"api_key": k["RAINFOREST_API_KEY"]}).get("account_info") or {})
out["rainforest"] = {"credits_used": r.get("credits_used"), "credits_remaining": r.get("credits_remaining")}
s = get("https://serpapi.com/account.json", params={"api_key": k["SERPAPI_API_KEY_2"]})
out["serpapi"] = {"searches_left": s.get("total_searches_left"), "used_this_month": s.get("this_month_usage")}
a = get("https://api.scraperapi.com/account", params={"api_key": k["SCRAPERAPI_API_KEY"]})
out["scraperapi"] = {"credits_used": a.get("requestCount"), "credits_limit": a.get("requestLimit")}
d = (get("https://api.hasdata.com/user/me/usage", headers={"x-api-key": k["HASDATA_API_KEY_2"]}).get("data") or {})
out["hasdata"] = {"available_credits": d.get("availableCredits"), "total_credits": d.get("totalCredits")}
p = (get("https://api.apify.com/v2/users/me/limits", params={"token": k["APIFY_TOKEN_2"]}).get("data") or {})
out["apify"] = {"usd_used_this_cycle": (p.get("current") or {}).get("monthlyUsageUsd"),
                "usd_limit": (p.get("limits") or {}).get("maxMonthlyUsageUsd")}
common.RAW.mkdir(exist_ok=True)
(common.RAW / f"balances-{sys.argv[1]}.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
