"""results/summary.md from results/*.json (written by parse_search.py, parse_get.py, parse_seller.py and costs.py)."""
import json, statistics
from common import ROOT

NAMES = {"lobstr": "lobstr.io", "apify": "Apify", "apify_cc": "Apify, curious_coder", "brightdata": "Bright Data",
         "scrapecreators": "ScrapeCreators", "sociavault": "SociaVault", "searchapi": "SearchApi", "serpapi": "SerpApi",
         "socialapis": "SocialAPIs", "captapi": "CaptAPI"}


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    return "\n".join(out + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])


R = ROOT / "results"
search, get, seller, costs = (json.loads((R / f"{n}.json").read_text()) for n in ("search", "get", "seller", "costs"))
md = ["# Results, 10 December 2026", "", '## A search: "honda civic" in New York, the first page', ""]
apis = list(search)
md.append(table(["", *[NAMES[a] for a in apis]],
                [["seconds", *[round(search[a]["seconds"], 1) for a in apis]],
                 ["listings", *[search[a]["listings"] for a in apis]],
                 *[[f, *[search[a]["fields"][f] for a in apis]] for f in next(iter(search.values()))["fields"]]]))
md += ["", "A field's row: how many of the page's listings hold it.", "",
       "## 3 search calls in a row (the APIs that page)", ""]
paged = [a for a in costs if costs[a]["pages_read"] == 3]
md.append(table(["", *[NAMES[a] for a in paged]],
                [["distinct listings in 3 calls", *[round(costs[a]["listings_per_call"] * 3) for a in paged]]]))
md += ["", "CaptAPI's first answer had no next page (14 listings). Apify and Bright Data are asked for a number of "
       "listings (24) and bill each one.", "", "## 20 listings read whole", ""]
apis = list(get)
md.append(table(["", *[NAMES[a] for a in apis]],
                [["read", *[f"{get[a]['read']}/{get[a]['calls']}" for a in apis]],
                 ["median seconds", *[round(get[a]["median_seconds"], 1) for a in apis]],
                 ["fields held, of 21", *[sum(v > 0 for v in get[a]["fields"].values()) for a in apis]],
                 *[[f, *[get[a]["fields"][f] for a in apis]] for f in next(iter(get.values()))["fields"]]]))
md += ["", "A field's row: how many of the listings read hold it. Seller rating: only sellers with public ratings have "
       "one (4 of the 20 listings).", "", "## The sellers of the 20 listings", ""]
L, S = seller["lobstr"], seller["socialapis"]
md += [f"- lobstr.io sellers/get (a connected Facebook account made outside the EU): {sum(x['profile_status'] == 200 for x in L)} "
       f"of {len(L)} (one listing failed on its read, so its seller was not asked); median "
       f"{statistics.median(x['seconds'] for x in L):.1f} seconds.",
       f"- lobstr.io reviews/list: {sum(x['reviews_status'] == 200 for x in L)} lists, "
       f"{sum(x['reviews'] for x in L)} ratings; {sum(x['reviews_error'] == 'reviews_private' for x in L)} answered "
       "reviews_private (a seller under 5 ratings, free).",
       f"- SocialAPIs /seller: {sum(x['status'] == 200 for x in S)} of {len(S)}, each FAILED_TO_FETCH_SELLER_DETAILS "
       f"(HTTP 203), {sum(x['charged'] or 0 for x in S)} credits billed.",
       "- The other APIs have no seller call.", "", "## Dollars per 1,000, entry paid plan", ""]
md.append(table(["", "plan", "listings a search call", "searched", "read whole", "sellers"],
                [[NAMES[a], c["plan"], c["listings_per_call"], f"${c['searched']:.2f}",
                  f"${c['read_whole']:.2f}" if c["read_whole"] else "-", f"${c['sellers']:.2f}" if c["sellers"] else "-"]
                 for a, c in costs.items()]))
(R / "summary.md").write_text("\n".join(md) + "\n")
print("\n".join(md))
