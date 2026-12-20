"""Reads each Apify run again once it is over (its charged events are counted after the run ends) and writes them to
results/apify_charges.json, which report.py prices:
    python3 bench/apify_charges.py"""
import json
from common import ROOT, call, env

out = {}
for api in ("apify_epic", "apify_topapi"):
    for job in ("search", "item", "reviews"):
        p = ROOT / "raw" / api / job / "1.json"
        if p.exists():
            rid = json.loads(p.read_text())["run"]["id"]
            r = call("GET", f"https://api.apify.com/v2/actor-runs/{rid}", params={"token": env()["APIFY_TOKEN"]})
            out[f"{api}/{job}"] = r["json"]["data"]["chargedEventCounts"]
(ROOT / "results" / "apify_charges.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out))
