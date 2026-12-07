"""From the searches, the 20 homes of homes.json: the homes found by the most vendors in their first 80, ties broken by
their average position (as the Google Maps and Yelp tests did). Each home keeps its zpid and its page on Zillow, the
two identifiers the vendors' docs take."""
import json, re, statistics
from collections import defaultdict
from common import ROOT, homes
from vendors import zpid_of

URL_KEYS = ("url", "detailUrl", "propertyUrl", "hdpUrl", "link")


def page_of(x):
    for k in URL_KEYS:
        v = str(x.get(k) or "")
        if "/homedetails/" in v:
            return v if v.startswith("http") else "https://www.zillow.com" + v


def found(vendor):
    out = []
    files = sorted((ROOT / "raw" / vendor / "search").glob("*.json"), key=lambda p: int(p.stem.rsplit("-", 1)[1]))
    for f in files:
        a = json.loads(f.read_text())
        if a["status"] in (200, 201):
            out += homes(a["json"])
    return out[:80]


if __name__ == "__main__":
    seen, pos, pages = defaultdict(set), defaultdict(list), {}
    for vdir in sorted((ROOT / "raw").iterdir()):
        if vdir.name == "probe":
            continue
        for i, x in enumerate(found(vdir.name)):
            z = zpid_of(x)
            if not z:
                continue
            seen[z].add(vdir.name)
            pos[z].append(i + 1)
            if not pages.get(z):
                pages[z] = page_of(x)
    ranked = sorted(seen, key=lambda z: (-len(seen[z]), statistics.mean(pos[z])))
    top = [z for z in ranked if pages.get(z)][:20]
    out = [{"zpid": z, "url": pages[z], "vendors": len(seen[z]), "position": round(statistics.mean(pos[z]), 1)}
           for z in top]
    (ROOT / "homes.json").write_text(json.dumps(out, indent=1))
    for h in out:
        print(h)
