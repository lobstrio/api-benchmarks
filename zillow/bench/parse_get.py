"""What each vendor's answer for a home holds, as the same basket of fields: results/get.json and a table.
A field counts as filled when the answer has a non-empty value under one of its names, at any depth (the names each
vendor uses, read on their answers of 07/12/2026). A flag alone (isOpenHouse) is not an open house's dates."""
import json, statistics
from collections import defaultdict
from common import ROOT

BASKET = {
    "price": ("price", "listingPrice", "unformattedPrice"),
    "Zestimate": ("zestimate",),
    "rent Zestimate": ("rentZestimate", "rent_zestimate"),
    "beds": ("bedrooms", "beds"),
    "living area": ("livingArea", "living_area", "livingAreaValue"),
    "year built": ("yearBuilt", "year_built"),
    "ZIP code": ("zipcode", "zipCode", "zip", "postal_code", "postalCode"),
    "coordinates": ("latitude", "lat", "coordinates"),
    "description": ("description",),
    "photos": ("photos", "originalPhotos", "responsivePhotos", "listingPhotos"),
    "price history": ("priceHistory", "listingPriceHistory", "price_history"),
    "tax history": ("taxHistory", "listingTaxHistory", "tax_history"),
    "schools": ("schools", "nearbySchools"),
    "agent's phone": ("agentPhoneNumber",),
    "brokerage": ("brokerName", "brokerageName", "brokerage", "broker"),
    "MLS number": ("mlsId", "mlsid", "mls_id"),
    "page views": ("pageViewCount", "page_views"),
    "HOA fee": ("monthlyHoaFee", "hoa_fee_monthly", "hoaFee", "hoa_fee_value"),
    "open house dates": ("openHouseSchedule", "open_houses", "open_house_details"),
    "home value history": ("home_value_history", "homeValueChartData", "zestimateHistory", "zestimate_history"),
}


def root(vendor, j):
    if j is None:
        return None
    if vendor == "lobstr":
        return (j.get("results") or [None])[0]
    if vendor in ("zillapi", "openwebninja"):
        return j.get("data") if isinstance(j, dict) else None
    if vendor == "realtyapi":
        return j.get("propertyDetails") if isinstance(j, dict) else None
    if isinstance(j, list):
        return j[0] if j and isinstance(j[0], dict) and not j[0].get("error") else None
    return j


def nonempty(v):
    if isinstance(v, dict):
        return any(nonempty(x) for x in v.values())
    if isinstance(v, list):
        return any(nonempty(x) for x in v)
    if isinstance(v, str):
        return bool(v.strip()) and v.strip() not in ("[]", "{}")
    return v not in (None, 0, False)


def filled(o, names, depth=0):
    if depth > 5:
        return False
    if isinstance(o, dict):
        if any(k in names and nonempty(v) for k, v in o.items()):
            return True
        return any(filled(v, names, depth + 1) for v in o.values() if isinstance(v, (dict, list)))
    if isinstance(o, list):
        return any(filled(v, names, depth + 1) for v in o[:50])
    return False


def number(o, names, depth=0):
    """A Zestimate is a number: under its name, or as an object's value (lobstr.io's zestimate.value). HasData's
    `zestimate` object holding only a link to Zillow's rent page is not one."""
    if depth > 5:
        return False
    if isinstance(o, dict):
        for k, v in o.items():
            if k in names and (isinstance(v, (int, float)) and v > 0 or isinstance(v, dict) and
                               isinstance(v.get("value"), (int, float)) and v["value"] > 0):
                return True
        return any(number(v, names, depth + 1) for v in o.values() if isinstance(v, (dict, list)))
    if isinstance(o, list):
        return any(number(v, names, depth + 1) for v in o[:50])
    return False


def has(r, field):
    if field in ("Zestimate", "rent Zestimate"):
        return number(r, BASKET[field])
    if filled(r, BASKET[field]):
        return True
    # A person's or an MLS's object carrying the value under its own short name (lobstr.io's agent.phone, mls.id).
    if field == "agent's phone":
        return any(isinstance(r.get(k), dict) and nonempty(r[k].get("phone") or r[k].get("phoneNumber"))
                   for k in ("agent", "listing_agent"))
    if field == "MLS number":
        return isinstance(r.get("mls"), dict) and nonempty(r["mls"].get("id"))
    return False


if __name__ == "__main__":
    out = {}
    for vdir in sorted((ROOT / "raw").iterdir()):
        v = vdir.name
        files = sorted((vdir / "get").glob("*.json")) if (vdir / "get").exists() else []
        if not files:
            continue
        rows, secs, sizes = defaultdict(int), [], []
        ok = 0
        for f in files:
            a = json.loads(f.read_text())
            r = root(v, a.get("json")) if a["status"] in (200, 201) else None
            if not r:
                continue
            ok += 1
            secs.append(a["seconds"])
            sizes.append(a["bytes"])
            for field in BASKET:
                rows[field] += has(r, field)
        out[v] = {"asked": len(files), "answered": ok,
                  "median_seconds": round(statistics.median(secs), 1) if secs else None,
                  "median_kb": round(statistics.median(sizes) / 1000) if sizes else None,
                  "fields": {k: rows[k] for k in BASKET}}
    (ROOT / "results" / "get.json").write_text(json.dumps(out, indent=1))
    vs = list(out)
    print("field".ljust(20) + "".join(v[:11].rjust(13) for v in vs))
    print("answered".ljust(20) + "".join(f"{out[v]['answered']}/{out[v]['asked']}".rjust(13) for v in vs))
    print("median s".ljust(20) + "".join(str(out[v]["median_seconds"]).rjust(13) for v in vs))
    print("median KB".ljust(20) + "".join(str(out[v]["median_kb"]).rjust(13) for v in vs))
    for k in BASKET:
        print(k.ljust(20) + "".join(f"{out[v]['fields'][k]}/{out[v]['answered']}".rjust(13) for v in vs))
