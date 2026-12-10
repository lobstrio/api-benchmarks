"""Dollars per 1,000 listings searched, per 1,000 listings read whole and per 1,000 sellers, on each API's entry paid
plan (list prices read on 10 December 2026, research notes in the article's repo), with the listings a search call
returned in this test: the distinct listings of 3 pages in a row, divided by 3. Writes results/costs.json."""
import json, sys
from common import ROOT, listing_id
from parse_search import page

# Price of one call (APIs billed per call) or of one listing (APIs billed per record), entry paid plan.
PLAN = {
    "lobstr": ("Starter, $2 per 1,000 credits; 1 credit a call", 0.002, "call"),
    "apify": ("Starter $19/mo; $0.005 a listing, $0.005 more with details", 0.005, "listing"),
    "apify_cc": ("any plan; $0.0005 a listing, $0.001 more with details", 0.0005, "listing"),
    "brightdata": ("pay as you go, $1.50 per 1,000 records", 0.0015, "listing"),
    "scrapecreators": ("Freelance $47 for 25,000 credits; 1 credit a call", 47 / 25000, "call"),
    "sociavault": ("Starter $29 for 6,000 credits; 1 credit a call", 29 / 6000, "call"),
    "searchapi": ("Developer $40/mo for 10,000 searches", 40 / 10000, "call"),
    "serpapi": ("Starter $25/mo for 1,000 searches", 25 / 1000, "call"),
    "socialapis": ("Pro $4.99/mo for 1,500 credits; 1 credit a call", 4.99 / 1500, "call"),
    "captapi": ("Basic $9/mo for 2,000 credits; 2 credits a call", 2 * 9 / 2000, "call"),
}
DETAILS = {"apify": 0.005, "apify_cc": 0.001}  # the details add-on, per listing read whole
WHOLE = {"lobstr", "apify", "apify_cc", "brightdata", "scrapecreators", "sociavault", "searchapi", "socialapis", "captapi"}
SELLER = {"lobstr": 1, "socialapis": 1}  # calls per seller profile; the others read none (a seller's name and id sit in the listing)


def per_call(api):
    """Distinct listings of 3 pages in a row, a third of them; the first page alone for APIs without pages."""
    seen, calls = set(), 0
    for p in (1, 2, 3):
        try:
            a, ls = page(api, "pages", f"page-{p}")
        except FileNotFoundError:
            break
        calls += 1
        seen |= {listing_id(x) for x in ls}
    if not calls:
        a, ls = page(api)
        return len(ls), 1
    return len(seen) / calls, calls


def main():
    out = {}
    for api, (plan, price, unit) in PLAN.items():
        n, calls = per_call(api)
        searched = price * 1000 / n if unit == "call" else price * 1000
        if api == "apify_cc":
            searched = (price + DETAILS[api]) * 1000  # its search answer carried each listing's details, billed as such
        whole = (price + DETAILS.get(api, 0)) * 1000 if api in WHOLE else None
        seller = price * SELLER[api] * 1000 if api in SELLER else None
        out[api] = {"plan": plan, "listings_per_call": round(n, 1), "pages_read": calls,
                    "searched": round(searched, 2), "read_whole": whole and round(whole, 2), "sellers": seller and round(seller, 2)}
        print(f"{api:15} {n:5.1f}/call ({calls} p)  searched ${searched:6.2f}  whole {('$%.2f' % whole) if whole else '-':>7}  sellers {('$%.2f' % seller) if seller else '-':>7}   {plan}")
    (ROOT / "results" / "costs.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
