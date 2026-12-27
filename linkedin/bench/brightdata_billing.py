"""Reads each Bright Data snapshot's progress once it is over (records it billed, errors it did not) and writes them
to results/brightdata_billing.json, which report.py prices:
    python3 bench/brightdata_billing.py"""
import json
from common import ROOT, RAW, call, env

out = {}
for p in sorted((RAW / "brightdata").glob("*/*.json")):
    snap = json.loads(p.read_text()).get("snapshot_id")
    if snap:
        r = call("GET", f"https://api.brightdata.com/datasets/v3/progress/{snap}",
                 headers={"Authorization": f"Bearer {env()['BRIGHTDATA_API_TOKEN']}"})
        j = r["json"] or {}
        out[f"{p.parent.name}/{p.stem}"] = {k: j.get(k) for k in ("status", "records", "errors", "error_codes",
                                                                   "collection_duration")}
(ROOT / "results" / "brightdata_billing.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out))
