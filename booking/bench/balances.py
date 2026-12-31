"""Each account's balance from its free account route (no paid call), before and after the run, appended to
raw/balances.json (private: account figures), and what the run spent, the difference, in results/spent.json:
    python3 bench/balances.py before|after"""
import json, sys, time
from common import ROOT, RAW, call, env


def read():
    e = env()
    out = {}
    j = call("GET", "https://serpapi.com/account.json", params={"api_key": e["SERPAPI_API_KEY"]})["json"] or {}
    out["serpapi"] = {"searches_left": j.get("total_searches_left"), "this_month_usage": j.get("this_month_usage")}
    j = call("GET", "https://api.hasdata.com/user/me/usage", headers={"x-api-key": e["HASDATA_API_KEY"]})["json"] or {}
    out["hasdata"] = {"credits_left": (j.get("data") or {}).get("availableCredits")}
    j = call("GET", "https://www.searchapi.io/api/v1/me", headers={"Authorization": f"Bearer {e['SEARCHAPI_API_KEY']}"})["json"] or {}
    a = j.get("account") or {}
    out["searchapi"] = {"remaining_searches": a.get("remaining_searches"), "remaining_credits": a.get("remaining_credits")}
    j = call("GET", "https://api.stayapi.com/v1/account/usage", headers={"x-api-key": e["STAYAPI_API_KEY"]})["json"] or {}
    out["stayapi"] = {"used": j.get("used"), "remaining": j.get("remaining"), "reset_at": j.get("reset_at")}
    j = call("GET", "https://api.apify.com/v2/users/me/limits", params={"token": e["APIFY_TOKEN"]})["json"] or {}
    d = j.get("data") or {}
    out["apify"] = {"month_usage_usd": (d.get("current") or {}).get("monthlyUsageUsd"),
                    "max_usd": (d.get("limits") or {}).get("maxMonthlyUsageUsd")}
    j = call("GET", "https://api.brightdata.com/customer/balance",
             headers={"Authorization": f"Bearer {e['BRIGHTDATA_API_TOKEN']}"})["json"] or {}
    out["brightdata"] = {"balance_usd": j.get("balance"), "pending_costs_usd": j.get("pending_costs")}
    j = call("GET", "https://api.lobstr.io/v2/balance", headers={"Authorization": f"Bearer {e['LOBSTR_API_KEY']}"})["json"] or {}
    out["lobstr"] = {"credits": j.get("credits")}
    return out


def diff(x, y, nd=5):
    return None if x is None or y is None else round(x - y, nd)


if __name__ == "__main__":
    p = RAW / "balances.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    rows = json.loads(p.read_text()) if p.exists() else []
    rows.append({"label": sys.argv[1] if sys.argv[1:] else "now", "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                 **read()})
    p.write_text(json.dumps(rows, indent=1))
    b, a = next((r for r in rows if r["label"] == "before"), None), rows[-1]
    print(json.dumps(a))
    if b and a["label"] == "after":
        spent = {"from": b["at"], "to": a["at"],
                 "serpapi_searches": diff(b["serpapi"]["searches_left"], a["serpapi"]["searches_left"]),
                 "hasdata_credits": diff(b["hasdata"]["credits_left"], a["hasdata"]["credits_left"]),
                 "searchapi_searches": diff(b["searchapi"]["remaining_searches"], a["searchapi"]["remaining_searches"]),
                 "stayapi_requests": diff(a["stayapi"]["used"], b["stayapi"]["used"]),
                 "apify_usd": diff(a["apify"]["month_usage_usd"], b["apify"]["month_usage_usd"]),
                 "brightdata_balance_usd": diff(b["brightdata"]["balance_usd"], a["brightdata"]["balance_usd"]),
                 "brightdata_pending_costs_usd": diff(a["brightdata"]["pending_costs_usd"],
                                                      b["brightdata"]["pending_costs_usd"]),
                 "lobstr_credits": diff(b["lobstr"]["credits"], a["lobstr"]["credits"])}
        (ROOT / "results" / "spent.json").write_text(json.dumps(spent, indent=1))
        print(json.dumps(spent))
