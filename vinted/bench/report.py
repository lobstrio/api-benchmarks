"""Reads raw/ and results/calls.jsonl, prints the three tables of the README and writes results/summary.json:
    python3 bench/report.py
Prices: the list price of each API's entry paid plan, read on 20 December 2026 (PRICE below), applied to what each
call is billed (its credits, requests or events)."""
import json
from common import ROOT

# Dollars a credit, request or event on the entry paid plan.
PRICE = {
    "lobstr": 0.002,            # Starter: 1 credit a Vinted call
    "reefapi": 15 / 10_000,     # Pro, $15 a month for 10,000 credits; the answer states its charged_credits
    "sellercomps": 9.99 / 3000, # Starter, $9.99 a month for 3,000 requests; 1 request a call
    "rapidapi": 14.79 / 5500,   # vinted-api3 Pro, $14.79 a month for 5,500 requests
    "brightdata": 1.5 / 1000,   # pay as you go, $1.50 per 1,000 records
    "scrappa": 10 / 33_000,     # Starter pack, $10 for 33,000 requests
}
# Apify actors, pay per event, Starter (BRONZE) prices: each run's charged events are priced.
EVENTS = {
    "apify_epic": {"apify-default-dataset-item": 0.001, "item-details": 0.0012, "apify-actor-start": 0.00005,
                   "tracked-search": 0.004},
    "apify_topapi": {"item": 0.00018, "item-details": 0.00022, "seller-details": 0.00056, "seller-review": 0.0009},
}
NAME = {"lobstr": "lobstr.io", "reefapi": "ReefAPI", "sellercomps": "SellerComps", "rapidapi": "RapidAPI (vinted-api3)",
        "apify_epic": "Apify (epicscrapers)", "apify_topapi": "Apify (topapi)", "brightdata": "Bright Data",
        "scrappa": "Scrappa"}
FACTS = ["title", "description", "price", "buyer protection fee", "brand", "size", "condition", "colour", "category",
         "every photo (9)", "favourites", "uploaded", "postage"]


def raw(api, job):
    p = ROOT / "raw" / api / job / "1.json"
    return json.loads(p.read_text()) if p.exists() else None


def calls():
    rows = [json.loads(l) for l in (ROOT / "results" / "calls.jsonl").read_text().splitlines()]
    return {(r["api"], r["job"]): r for r in rows}  # the last call of each job


def records(api, job, j):
    if api == "lobstr":
        return j.get("results") or []
    if api == "reefapi":
        d = j.get("data") or {}
        return d.get("items") or d.get("feedback") or ([d["item"]] if d.get("item") else [])
    if api == "sellercomps":
        return j.get("items") or ([j] if j.get("itemId") else [])
    if api == "rapidapi":
        d = j.get("data") or j
        return d.get("items") or d.get("user_feedbacks") or ([d.get("item") or d] if d.get("id") or d.get("item") else [])
    if api == "apify_epic" and job == "reviews":
        return (j[0].get("seller_reviews_list") or []) if j else []
    if api == "apify_topapi" and job == "reviews":
        return [r for r in j if r.get("record_type") == "review"]
    return j if isinstance(j, list) else []


def cost(api, job, a, n):
    if api in EVENTS:
        counts = json.loads((ROOT / "results" / "apify_charges.json").read_text())[f"{api}/{job}"]
        return sum(EVENTS[api].get(k, 0) * v for k, v in counts.items())
    if api == "reefapi":
        return a["json"]["meta"]["charged_credits"] * PRICE[api]
    if api == "brightdata":
        return n * PRICE[api]
    return PRICE[api]


def item_facts(api, r):
    """Which of the 13 facts the item's record holds (a value, not a key with null)."""
    def has(*keys):
        for k in keys:
            v = r
            for part in k.split("."):
                v = v.get(part) if isinstance(v, dict) else None
            if v not in (None, "", [], {}):
                return True
        return False
    attrs = {str(a.get("key", a.get("code", ""))).lower(): a.get("value") for a in r.get("attributes") or []
             if isinstance(a, dict)} if isinstance(r.get("attributes"), list) else (r.get("attributes") or {})
    photos = r.get("photos") or r.get("images") or r.get("image_urls") or []
    found = {
        "title": has("title", "name"),
        "description": has("description"),
        "price": has("price", "price_amount"),
        "buyer protection fee": has("buyer_protection_fee", "service_fee", "protection_price", "buyerProtectionFee"),
        "brand": has("brand", "brand_title"),
        "size": has("size", "size_title") or "size" in attrs,
        "condition": has("condition", "status") or "condition" in attrs or "status" in attrs,
        "colour": has("colors", "color", "colours") or "colour" in attrs or "color" in attrs,
        "category": has("category", "category_path", "categoryPath"),
        "every photo (9)": len(photos) >= 9 or (r.get("photo_count") or 0) >= 9 and len(photos) >= 9,
        "favourites": has("favourite_count", "favourites", "number_of_favorites"),
        "uploaded": has("uploaded_ago", "uploaded", "listedAt") or "upload_date" in attrs or "uploaded" in attrs,
        "postage": has("shipping.price", "shipping_price"),
    }
    return [f for f in FACTS if found[f]]


def main():
    C = calls()
    S = {api: {} for api in NAME}
    apis = list(NAME)
    print("## Search: \"levis 501\" on vinted.co.uk, the first page\n")
    print("| API | Items | Shared with the others' 96 | Seconds | Cost | Per 1,000 items |\n|---|---|---|---|---|---|")
    base = {str(r["id"]) for r in records("lobstr", "search", raw("lobstr", "search")["json"])}
    for api in apis:
        c = C.get((api, "search"), {})
        a = raw(api, "search")
        if c.get("status") == "no call":
            print(f"| {NAME[api]} | no search on vinted.co.uk | | | | |")
            continue
        if not a or a["status"] != 200:
            print(f"| {NAME[api]} | failed ({c.get('status')}) | | {c.get('seconds')} | | |")
            continue
        rs = records(api, "search", a["json"])
        ids = {str(r.get("id") or r.get("itemId") or r.get("sku")) for r in rs}
        k = cost(api, "search", a, len(rs))
        print(f"| {NAME[api]} | {len(rs)} | {len(ids & base)} | {a['seconds']:.1f} | ${k:.4f} | ${k / len(rs) * 1000:.3f} |")
        S[api]["search"] = {"items": len(rs), "shared": len(ids & base), "seconds": a["seconds"], "cost": k,
                            "per_1000": k / len(rs) * 1000}

    print("\n## Item: one item whole (13 facts)\n")
    print("| API | Facts (of 13) | Missing | Seconds | Cost |\n|---|---|---|---|---|")
    for api in apis:
        c = C.get((api, "item"), {})
        a = raw(api, "item")
        if not a or a["status"] != 200:
            print(f"| {NAME[api]} | failed ({c.get('status')}) | | {c.get('seconds')} | |")
            continue
        r = records(api, "item", a["json"])[0]
        f = item_facts(api, r)
        S[api]["item"] = {"facts": len(f), "missing": [x for x in FACTS if x not in f], "seconds": a["seconds"],
                          "cost": cost(api, "item", a, 1)}
        print(f"| {NAME[api]} | {len(f)} | {', '.join(x for x in FACTS if x not in f) or 'none'} | {a['seconds']:.1f} | "
              f"${cost(api, 'item', a, 1):.5f} |")

    print("\n## Reviews: a seller's reviews, the first answer\n")
    print("| API | Reviews | Seconds | Cost | Per 1,000 reviews |\n|---|---|---|---|---|")
    for api in apis:
        c = C.get((api, "reviews"), {})
        if c.get("status") == "no call":
            print(f"| {NAME[api]} | no reviews call | | | |")
            continue
        a = raw(api, "reviews")
        rs = records(api, "reviews", a["json"])
        k = cost(api, "reviews", a, len(rs))
        print(f"| {NAME[api]} | {len(rs)} | {a['seconds']:.1f} | ${k:.5f} | ${k / len(rs) * 1000:.3f} |")
        S[api]["reviews"] = {"reviews": len(rs), "seconds": a["seconds"], "cost": k, "per_1000": k / len(rs) * 1000}
    (ROOT / "results" / "summary.json").write_text(json.dumps(S, indent=1))


if __name__ == "__main__":
    main()
