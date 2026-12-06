"""The search (inputs.json) per vendor: calls, time, the businesses it gave in its first 50 organic results, the
sponsored results it returned (marked in the list, or apart in an `ads` list), and how many of the 20 consensus businesses (businesses.json) it found:
results/search.json and a table."""
import json
from common import ROOT, items
from pick import KEYS, alias_of, sponsored

if __name__ == "__main__":
    want = {b["alias"] for b in json.loads((ROOT / "businesses.json").read_text())}
    calls = [json.loads(l) for l in open(ROOT / "results" / "calls.jsonl") if '"job": "search"' in l]
    out = {}
    for vdir in sorted((ROOT / "raw").iterdir()):
        v = vdir.name
        if not (vdir / "search").exists():
            continue
        files = sorted((vdir / "search").glob("*.json"), key=lambda p: int(p.stem.rsplit("-", 1)[1]))
        org, ads, secs, status = [], [], 0, []
        for f in files:
            a = json.loads(f.read_text())
            status.append(a["status"])
            secs += a["seconds"]
            if a["status"] in (200, 201):
                for x in items(a["json"], KEYS):
                    (ads if sponsored(x) else org).append(x)
                # SearchApi and HasData return the sponsored results apart, in an `ads` list (06/12/2026).
                j = a["json"]
                if isinstance(j, dict) and isinstance(j.get("ads"), list):
                    ads += j["ads"]
        aliases = {alias_of(x) for x in org[:50]}
        out[v] = {"calls": len(files), "statuses": status, "seconds": round(secs, 1), "organic": len(org[:50]),
                  "sponsored": len(ads), "found_of_20": len(want & aliases)}
    (ROOT / "results" / "search.json").write_text(json.dumps(out, indent=1))
    vs = list(out)
    print("".ljust(14) + "".join(v[:10].rjust(11) for v in vs))
    for row in ("calls", "seconds", "organic", "sponsored", "found_of_20"):
        print(row.ljust(14) + "".join(str(out[v][row]).rjust(11) for v in vs))
