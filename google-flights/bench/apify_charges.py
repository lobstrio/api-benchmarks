"""Reads each Apify run again once it is over (its charged events are counted after the run ends) and writes them to
results/apify_charges.json, which report.py prices:
    python3 bench/apify_charges.py"""
import json
from common import ROOT, RAW, call, env

out = {}
for job in ("A", "B", "C"):
    ps = sorted((RAW / "apify" / job).glob("search-*.json"), key=lambda p: p.name)
    if ps and (json.loads(ps[-1].read_text()).get("run") or {}).get("id"):
        rid = json.loads(ps[-1].read_text())["run"]["id"]
        r = call("GET", f"https://api.apify.com/v2/actor-runs/{rid}", params={"token": env()["APIFY_TOKEN"]})
        out[f"apify/{job}"] = r["json"]["data"]["chargedEventCounts"]
(ROOT / "results" / "apify_charges.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out))
