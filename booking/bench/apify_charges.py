"""Reads each Apify run again once it is over (its charged events are counted after the run ends) and writes them to
results/apify_charges.json:
    python3 bench/apify_charges.py"""
import json
from common import ROOT, RAW, call, env
from run import apify_best_usd

out = {}
for p in sorted((RAW / "apify").glob("[0-9]/*.json")):
    rid = (json.loads(p.read_text()).get("run") or {}).get("id")
    if rid:
        r = call("GET", f"https://api.apify.com/v2/actor-runs/{rid}", params={"token": env()["APIFY_TOKEN"]})
        d = (r["json"] or {}).get("data") or {}
        out[f"apify/{p.parent.name}/{p.stem}"] = {
            "run": rid, "status": d.get("status"), "startedAt": d.get("startedAt"), "finishedAt": d.get("finishedAt"),
            "chargedEventCounts": d.get("chargedEventCounts"), "usageTotalUsd": d.get("usageTotalUsd"),
            "usd_best": apify_best_usd(d.get("chargedEventCounts")),
            "maxTotalChargeUsd": (d.get("options") or {}).get("maxTotalChargeUsd"),
            "pricing": (d.get("pricingInfo") or {}).get("pricingModel")}
out["total_usd_free_tier"] = round(sum(v["usageTotalUsd"] or 0 for v in out.values() if isinstance(v, dict)), 5)
(ROOT / "results" / "apify_charges.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
