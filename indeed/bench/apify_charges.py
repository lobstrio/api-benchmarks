"""Reads each Apify run again once it is over (its charged events are counted after the run ends) and writes them to
results/apify_charges.json:
    python3 bench/apify_charges.py"""
import json
from common import ROOT, RAW, call, env

out = {}
for api in ("apify_valig", "apify_misceres"):
    for p in sorted((RAW / api).glob("*/*.json")):
        rid = (json.loads(p.read_text()).get("run") or {}).get("id")
        if rid:
            r = call("GET", f"https://api.apify.com/v2/actor-runs/{rid}", params={"token": env()["APIFY_TOKEN_1228B"]})
            d = (r["json"] or {}).get("data") or {}
            out[f"{api}/{p.parent.name}/{p.stem}"] = {"status": d.get("status"),
                                                      "chargedEventCounts": d.get("chargedEventCounts"),
                                                      "usageTotalUsd": d.get("usageTotalUsd"),
                                                      "pricing": (d.get("pricingInfo") or {}).get("pricingModel")}
(ROOT / "results" / "apify_charges.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
