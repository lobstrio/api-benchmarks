"""Reads each Apify run again once it is over (its charged events are counted after the run ends) and writes them to
results/apify_charges.json, which report.py prices:
    python3 bench/apify_charges.py"""
import json
from common import ROOT, call, env

out = {}
for p in sorted((ROOT / "raw").glob("apify_*/*/*.json")):
    run = (json.loads(p.read_text()).get("run") or {})
    if run.get("id"):
        r = call("GET", f"https://api.apify.com/v2/actor-runs/{run['id']}", params={"token": env()["APIFY_TOKEN"]})
        d = r["json"]["data"]
        out[f"{p.parts[-3]}/{p.parts[-2]}/{p.stem}"] = {"events": d.get("chargedEventCounts"),
                                                        "usageTotalUsd": d.get("usageTotalUsd"),
                                                        "status": d.get("status"), "statusMessage": d.get("statusMessage")}
(ROOT / "results" / "apify_charges.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
