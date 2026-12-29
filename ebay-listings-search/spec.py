"""ebay/listings/search, 28 December 2026: 10 keyword searches on ebay.com (inputs.json), live listings, the first page
of results, each API's default settings. A listing: a record with an eBay item number, counted once (ScraperAPI's
answers also hold rows that link to other searches, and some listings twice); sponsored listings count where an API
returns them among its records. eBay's own Browse API is not called: its production use is for eBay partners. The
adapters of the article test (../ebay, 23 December 2026) are their base: the ebay_listings_search class of each module
of engine/vendors/."""
from engine.spec import API
from engine.summary import order
from engine.vendors import apify, lobstr, reefapi, scraperapi, scrapingdog, searchapi, serpapi

UNIT = "listings"

# Dollars for one search call on each API's best public plan: the lowest unit price one can buy without a quote,
# billed monthly where a plan offers both, read 2026-12-28 on each pricing page.
APIS = {
    "lobstr": API(lobstr.ebay_listings_search, "Team $500 a month for 1,000,000 credits, 1 credit a call",
                  "https://www.lobstr.io/pricing", call=0.0005, name="lobstr.io"),
    "serpapi": API(serpapi.ebay_listings_search, "Cloud 54M $106,050 a month for 54,000,000 searches, 1 search a call",
                   "https://serpapi.com/pricing", call=106050 / 54_000_000, name="SerpApi"),
    "searchapi": API(searchapi.ebay_listings_search, "Octo 5M $5,000 a month for 5,000,000 searches, 1 search a call",
                     "https://www.searchapi.io/pricing", call=5000 / 5_000_000, name="SearchApi"),
    "scraperapi": API(scraperapi.ebay_listings_search, "Advanced $1,975 a month for 21,500,000 credits, 5 credits an eBay call",
                      "https://www.scraperapi.com/pricing/", call=1975 / 21_500_000 * 5, name="ScraperAPI"),
    "reefapi": API(reefapi.ebay_listings_search, "Enterprise $200 a month for 300,000 credits, 1 credit a search",
                   "https://reefapi.com/pricing", call=200 / 300_000, name="ReefAPI"),
    # Its depth: one run a search, at most $1.82 (600 rows at $0.003, $0.02 a run), while a run leaves room under $4.80.
    "apify": API(apify.ebay_listings_search, "Business: $0.003 a listing (fast item), plus $0.02 a run (Actor start)",
                 "https://apify.com/memo23/ebay-search-scraper-ppe", record=0.003, run=0.02, name="Apify (memo23)",
                 depth_budget=(4.80, 600 * 0.003 + 0.02)),
}
# Left out of the run: its account's credits were used up (403, "Account Limit reached").
OTHERS = {"scrapingdog": scrapingdog.ebay_listings_search}

# As the files of 28 December 2026 were written.
P50 = "rank"
DEPTH_JSON = {"fields": ("unit", "rows", "calls", "pages"), "means": ("unit", "calls"), "first_page_failed": True,
              "order": "files"}

# Why an API's depth rests on fewer than the 3 searches, and how Apify's was read (summary.md).
DEPTH_WHY = {
    "searchapi": ", \"pokemon charizard card\": our free searches ran out.",
    "scraperapi": ": its first page failed (500) on \"honda civic brake pads\", its second page on the two others.",
    "apify": (": one run each, maxItems 600 (eBay's 10 pages of 60) and detailedItems off, as in the run; 600 distinct "
              "listings on both, the cap: its 600 rows hold no repeat. Its runs charged {usd}; a third would have passed "
              "this depth's $4.80 budget."),
}


def notes(res, ctx):
    lines = ["Depth: " + ", ".join(res["depth_searches"]) + ", each paged until the API stops or 10 pages; the mean "
             "of the distinct listings reached and of the calls it took, over the searches whose first page answered "
             "(results/depth.json):", ""]
    for v in order(res["vendors"]):
        d = ctx.depth.get(v)
        ok = [sid for sid in d["searches"] if sid not in d["first_page_failed"]] if d else []
        if not d or (len(ok) == len(res["depth_searches"]) and v != "apify"):
            continue
        note = f"- {ctx.op.name(v)}: {len(ok)} of {len(res['depth_searches'])} searches" + DEPTH_WHY.get(v, "")
        if v == "apify":
            usd = sum(x["pages"][0].get("usd") or 0 for x in d["searches"].values())
            note = note.replace("{usd}", f"${usd:.2f}")
        lines.append(note)
    return lines
