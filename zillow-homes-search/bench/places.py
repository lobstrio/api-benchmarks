"""Writes inputs.json: the 10 places searched, from a large city to a small ZIP code. The APIs that take a place's name
get it as one types it in Zillow's search box; Apify, which takes a Zillow search URL, gets the URL a browser has for
that place: Zillow's own id for the place (from the suggestions of Zillow's search box) and a map box around it, wider
than the place, so that the place's outline, not the box, bounds the search."""
import json, re, sys
import httpx
sys.path.insert(0, ".")
import common

# (place as typed, half-height of the map box in degrees)
PLACES = [("Houston, TX", 0.45), ("Phoenix, AZ", 0.45), ("Chicago, IL", 0.4), ("Charlotte, NC", 0.3),
          ("Denver, CO", 0.3), ("Boise, ID", 0.2), ("Savannah, GA", 0.2), ("Bend, OR", 0.12), ("78704", 0.06),
          ("05401", 0.06)]
DEPTH = ["houston-tx", "boise-id", "78704"]  # large, medium, small
TYPES = {"city": 6, "zipcode": 7}
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"

out = []
for place, half in PLACES:
    r = httpx.get("https://www.zillowstatic.com/autocomplete/v3/suggestions", params={"q": place},
                  headers={"User-Agent": UA}, timeout=30).json()
    m = next(x["metaData"] for x in r["results"] if x.get("resultType") == "Region")
    lat, lng = m["lat"], m["lng"]
    out.append({"id": re.sub(r"[^a-z0-9]+", "-", place.lower()).strip("-"), "location": place,
                "kind": m["regionType"], "region": {"regionId": m["regionId"], "regionType": TYPES[m["regionType"]]},
                "bounds": {"west": round(lng - 1.3 * half, 6), "east": round(lng + 1.3 * half, 6),
                           "south": round(lat - half, 6), "north": round(lat + half, 6)}})
    print(place, m["regionType"], m["regionId"], m.get("city"), m.get("state"))
(common.ROOT / "inputs.json").write_text(json.dumps({"date": "2026-12-28", "operation": "zillow/homes/search",
                                                     "status": "for_sale", "depth": DEPTH, "searches": out}, indent=1))
