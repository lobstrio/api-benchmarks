"""From the searches, the 20 videos of videos.json: the videos found by the most APIs in their first page, ties broken
by their average position (as the Google Maps, Yelp and Zillow tests did)."""
import json, statistics
from collections import defaultdict
from common import ROOT
from parse_search import WHERE, ids

if __name__ == "__main__":
    seen, pos = defaultdict(set), defaultdict(list)
    for api in WHERE:
        for i, v in enumerate(ids(api)[:20]):
            seen[v].add(api)
            pos[v].append(i + 1)
    ranked = sorted(seen, key=lambda v: (-len(seen[v]), statistics.mean(pos[v])))
    want = json.loads((ROOT / "inputs.json").read_text())["videos"]
    out = [{"id": v, "apis": len(seen[v]), "position": round(statistics.mean(pos[v]), 1)} for v in ranked[:want]]
    (ROOT / "videos.json").write_text(json.dumps(out, indent=1))
    for v in out:
        print(v)
