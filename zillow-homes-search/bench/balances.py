"""What each account has left, by the vendors' own account routes, to measure what a run consumed (before and
after). Writes raw/balances-<label>.json (never committed). No key is ever printed. RealtyAPI and OpenWeb Ninja have
no account route: their quota headers are kept with each answer (common.call).
Usage: python3 balances.py before|after"""
import datetime, json, sys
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
l = get("https://api.lobstr.io/v2/balance", headers={"Authorization": f"Bearer {k['LOBSTR_API_KEY']}"})
out["lobstr"] = {"credits": l.get("credits")}
a = (get("https://api.apify.com/v2/users/me/limits", params={"token": k["APIFY_TOKEN"]}).get("data") or {})
out["apify"] = {"usd_used_this_cycle": (a.get("current") or {}).get("monthlyUsageUsd"),
                "usd_limit": (a.get("limits") or {}).get("maxMonthlyUsageUsd")}
d = (get("https://api.hasdata.com/user/me/usage", headers={"x-api-key": k["HASDATA_API_KEY"]}).get("data") or {})
out["hasdata"] = {"available_credits": d.get("availableCredits"), "total_credits": d.get("totalCredits")}
z = ((get("https://api.zillapi.com/v1/me", headers={"Authorization": f"Bearer {k['ZILLAPI_API_KEY']}"}).get("data") or {})
     .get("credits") or {})
out["zillapi"] = {"credits": z.get("balance")}
label = sys.argv[1] if len(sys.argv) > 1 else "now"
common.RAW.mkdir(exist_ok=True)
(common.RAW / f"balances-{label}.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
