"""What each vendor's search gave: the homes of its first 80 (or all it returned), the calls it took, their time, and
the same basket of fields on each home's card: results/search.json and a table."""
import json, statistics
from collections import defaultdict
from common import ROOT, homes
from parse_get import filled, number

CARD = {
    "price": ("price", "listingPrice", "unformattedPrice"),
    "Zestimate": ("zestimate",),
    "rent Zestimate": ("rentZestimate", "rent_zestimate"),
    "beds": ("bedrooms", "beds"),
    "living area": ("livingArea", "area", "living_area_sqft"),
    "ZIP code": ("zipcode", "zipCode", "addressZipcode", "postal_code", "zip"),
    "coordinates": ("latitude", "coordinates", "latLong", "location"),
    "photos": ("photos", "listingPhotos", "carouselPhotosComposable", "image", "imgSrc", "media"),
    "days on Zillow": ("daysOnZillow", "days_on_zillow"),
    "brokerage": ("brokerName", "broker", "brokerage", "brokerageName"),
    "open house": ("openHouse", "open_houses", "openHouseStartDate", "open_house", "flexFieldText"),
    "tax assessed value": ("taxAssessedValue", "tax_assessed_value", "taxAssessment"),
}


def card_has(h, field):
    if field in ("Zestimate", "rent Zestimate"):
        return number(h, CARD[field]) or (field == "Zestimate" and isinstance(h.get("estimates"), dict) and
                                          number(h["estimates"], ("zestimate",)))
    if field == "open house":  # a card's open house: its dates, or Zillow's card line for it ("Open: Sat 1-4pm"), not a flag
        return filled(h, ("openHouse", "open_houses", "openHouseStartDate", "openHouseSchedule")) or \
            h.get("contentType") == "openHouse" or '"contentType": "openHouse"' in json.dumps(h)
    return filled(h, CARD[field])


if __name__ == "__main__":
    calls = [json.loads(l) for l in open(ROOT / "results" / "calls.jsonl")]
    out = {}
    for vdir in sorted((ROOT / "raw").iterdir()):
        v = vdir.name
        files = sorted((vdir / "search").glob("*.json"), key=lambda p: int(p.stem.rsplit("-", 1)[1])) \
            if (vdir / "search").exists() else []
        if not files:
            continue
        hs, secs, size, ok = [], [], 0, 0
        for f in files:
            a = json.loads(f.read_text())
            secs.append(a["seconds"])
            if a["status"] in (200, 201):
                ok += 1
                size += a["bytes"]
                hs += homes(a["json"])
        first = hs[:80]
        rows = defaultdict(int)
        for h in first:
            for k in CARD:
                rows[k] += card_has(h, k)
        out[v] = {"calls": len(files), "answered": ok, "homes": len(hs), "counted": len(first),
                  "median_seconds": round(statistics.median(secs), 1), "total_seconds": round(sum(secs), 1),
                  "kb_per_home": round(size / 1000 / len(hs), 1) if hs else None, "fields": {k: rows[k] for k in CARD}}
    (ROOT / "results" / "search.json").write_text(json.dumps(out, indent=1))
    vs = list(out)
    print("".ljust(20) + "".join(v[:11].rjust(13) for v in vs))
    for k in ("calls", "homes", "median_seconds", "total_seconds", "kb_per_home"):
        print(k.ljust(20) + "".join(str(out[v][k]).rjust(13) for v in vs))
    for k in CARD:
        print(k.ljust(20) + "".join(f"{out[v]['fields'][k]}/{out[v]['counted']}".rjust(13) for v in vs))
