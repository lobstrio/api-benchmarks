"""Scores the get job: for each API, how many of the 20 listings it read, in how many seconds, and which fields of
the GET basket (basket.py) each record carries. Writes results/get.json."""
import json, statistics
from common import ROOT, RAW
from basket import GET, has
from vendors import ALL


def record(api, j):
    """The listing record inside an API's answer."""
    if not j:
        return None
    if api == "lobstr":
        return (j.get("results") or [None])[0]
    if api in ("apify_cc", "brightdata"):
        return j[0] if isinstance(j, list) and j and not j[0].get("error") else None
    if api == "scrapecreators":
        return j if j.get("id") else None
    if api in ("sociavault", "captapi"):
        d = j.get("data")
        return d if isinstance(d, dict) and d.get("id") else None
    if api == "searchapi":
        return j.get("item") if not j.get("error") else None
    if api == "socialapis":
        d = j.get("data") or {}
        return {**(d.get("item_details") or {}), "attachments": d.get("item_attachements")} if d.get("item_details") else None


def main():
    ids = [x["id"] for x in json.loads((ROOT / "listings.json").read_text())]
    out = {}
    for api in ALL:
        rows = []
        for i in ids:
            f = RAW / api / "get" / f"{i}-0.json"
            if not f.exists():
                continue
            a = json.loads(f.read_text())
            r = record(api, a.get("json")) if a["status"] in (200, 201) else None
            rows.append({"id": i, "status": a["status"], "seconds": a["seconds"], "fields": has(r, GET) if r else []})
        if not rows:
            continue
        good = [r for r in rows if r["fields"]]
        out[api] = {"calls": len(rows), "read": len(good), "median_seconds": statistics.median(r["seconds"] for r in rows),
                    "fields_per_listing": round(statistics.mean(len(r["fields"]) for r in good), 1) if good else 0,
                    "fields": {k: sum(k in r["fields"] for r in good) for k in GET}}
        print(f"{api:15} read {len(good):2}/{len(rows):2}  median {out[api]['median_seconds']:6.1f}s  fields {out[api]['fields_per_listing']:5}/{len(GET)}",
              " ".join(f"{k.replace(' ', '_')}:{v}" for k, v in out[api]["fields"].items()))
    (ROOT / "results" / "get.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
