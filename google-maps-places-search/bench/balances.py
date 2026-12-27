"""What each account has left, by the vendors' own account routes, to measure what a run consumed (before and
after). Writes raw/balances-<label>.json (never committed). No key is ever printed."""
import base64, datetime, json, sys
import httpx
sys.path.insert(0, ".")
import common

k = common.env()


def get(url, **kw):
    try:
        r = httpx.get(url, timeout=30, **kw)
        return r.json()
    except Exception as e:
        return {"error": f"{type(e).__name__}"}


out = {"at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
s = get("https://serpapi.com/account.json", params={"api_key": k["SERPAPI_API_KEY"]})
out["serpapi"] = {"searches_left": s.get("total_searches_left"), "used_this_month": s.get("this_month_usage")}
for name in ("SEARCHAPI_API_KEY", "SEARCHAPI_API_KEY_NEXT"):
    a = (get("https://www.searchapi.io/api/v1/me", params={"api_key": k[name]}).get("account") or {})
    out[f"searchapi:{name}"] = {"remaining_searches": a.get("remaining_searches"), "remaining_credits": a.get("remaining_credits")}
for name in ("HASDATA_API_KEY", "HASDATA_API_KEY_NEXT"):
    d = (get("https://api.hasdata.com/user/me/usage", headers={"x-api-key": k[name]}).get("data") or {})
    out[f"hasdata:{name}"] = {"available_credits": d.get("availableCredits"), "total_credits": d.get("totalCredits")}
auth = base64.b64encode(f"{k['DATAFORSEO_LOGIN']}:{k['DATAFORSEO_PASSWORD']}".encode()).decode()
d = get("https://api.dataforseo.com/v3/appendix/user_data", headers={"Authorization": "Basic " + auth})
out["dataforseo"] = {"balance_usd": (((d.get("tasks") or [{}])[0].get("result") or [{}])[0].get("money") or {}).get("balance")}
o = get("https://api.app.outscraper.com/profile/balance", headers={"X-API-KEY": k["OUTSCRAPER_API_KEY"]})
out["outscraper"] = {"balance": o.get("balance"), "account_balance": o.get("account_balance"),
                     "upcoming_invoice_usd": (o.get("upcoming_invoice") or {}).get("total")}
a = (get("https://api.apify.com/v2/users/me/limits", params={"token": k["APIFY_TOKEN"]}).get("data") or {})
out["apify"] = {"usd_used_this_cycle": (a.get("current") or {}).get("monthlyUsageUsd"),
                "usd_limit": (a.get("limits") or {}).get("maxMonthlyUsageUsd")}
l = get("https://api.lobstr.io/v2/balance", headers={"Authorization": f"Bearer {k['LOBSTR_API_KEY']}"})
out["lobstr"] = {"credits": l.get("credits")}
label = sys.argv[1]
(common.RAW / f"balances-{label}.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
