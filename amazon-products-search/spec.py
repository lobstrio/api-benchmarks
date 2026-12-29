"""amazon/products/search, 28 December 2026 (lobstr.io again on 29 December): 10 searches on amazon.com (inputs.json),
the first page, default settings. A product: each distinct ASIN an answer lists, a result or an ad (a result marked
Sponsored, a brand's carousel, a video's products), read where each API puts them (engine/read.py: an ASIN, or a
record's /dp/ link); results, the products it lists as Amazon's results, ads left out, are shown apart. Adapted from
the article benchmark ../amazon: the amazon_products_search class of each module of engine/vendors/."""
import statistics
from engine.spec import API
from engine.summary import order, prices, table, title
from engine.vendors import apify, hasdata, lobstr, rainforest, rapidapi, scraperapi, serpapi

UNIT = "products"
# This run's accounts (.env): a second SerpApi, HasData and Apify key.
KEYS = {"SERPAPI_API_KEY": "SERPAPI_API_KEY_2", "HASDATA_API_KEY": "HASDATA_API_KEY_2", "APIFY_TOKEN": "APIFY_TOKEN_2"}
TIMEOUT = 180
FOLLOW_REDIRECTS = True
# Paged until no product, no next page, or a page that brings no new product.
DEPTH_STOP_ON_REPEAT = True

# Dollars for one search call (one Amazon page) on each API's best public plan: the lowest unit price one can buy
# without a quote, billed monthly where a plan offers both, read 2026-12-28 on each pricing page.
APIS = {
    "lobstr": API(lobstr.amazon_products_search, "Team $500 a month for 1,000,000 credits, 1 credit a call",
                  "https://www.lobstr.io/pricing", call=500 / 1_000_000, name="lobstr.io"),
    "rainforest": API(rainforest.amazon_products_search, "Volume $9,000 a month billed monthly for 20,000,000 credits, 1 "
                      "credit a search", "https://trajectdata.com/pricing/rainforest-api", call=9000 / 20_000_000,
                      name="Rainforest API"),
    "serpapi": API(serpapi.amazon_products_search, "Cloud 54M $106,050 a month for 54,000,000 searches, 1 search a call",
                   "https://serpapi.com/pricing", call=106050 / 54_000_000, name="SerpApi"),
    "scraperapi": API(scraperapi.amazon_products_search, "Advanced $1,975 a month billed monthly for 21,500,000 credits, "
                      "5 credits an Amazon call", "https://www.scraperapi.com/pricing/", call=5 * 1975 / 21_500_000,
                      name="ScraperAPI"),
    "hasdata": API(hasdata.amazon_products_search, "Growth $249 a month billed monthly for 3,000,000 credits (the same "
                   "rate up to 20,000,000), 10 credits a call", "https://hasdata.com/prices", call=10 * 249 / 3_000_000,
                   name="HasData"),
    "rapidapi": API(rapidapi.amazon_products_search, "Real-Time Amazon Data (Mega) on RapidAPI, MEGA $2,000 a month for "
                    "5,000,000 requests, 1 request a call",
                    "https://rapidapi.com/letscrape-6bRBa3QguO5/api/real-time-amazon-data-mega/pricing",
                    call=2000 / 5_000_000, name="Real-Time Amazon Data (RapidAPI)"),
    "apify": API(apify.amazon_products_search, "Business: $0.003 a result (pay per event, no fee per run)",
                 "https://apify.com/junglee/amazon-crawler", record=0.003, name="Apify (junglee/amazon-crawler)"),
}

# What the tables need to say about how the run went (the calls themselves are in results/calls.ndjson).
NOTES = ["Apify's first account ran out of free credit after 8 searches: its last 2 (office chair, dog food) ran at "
         "16:51 UTC on a second account, about 35 minutes after the other APIs' calls."]
NO_DEPTH = {"apify": "not measured: our free Apify credit ran out"}

# As the files of 28 December 2026 were written.
P50 = "rank"
FINAL_NEWLINE = False
DEPTH_JSON = {"fields": ("unit", "calls", "pages"), "means": ("unit", "calls"), "first_page_failed": False,
              "order": "files"}


def call_fields(v, answer, records):
    return {"results": len(list(dict.fromkeys(r["id"] for r in records if not r["sponsored"])))}


def mean(xs):
    return round(statistics.mean(xs), 1) if xs else None


def summary(res, ctx):
    op, vs, ds = ctx.op, res["vendors"], res["depth_searches"]
    rows = []
    for v in order(vs):
        m, api = vs[v], op.apis[v]
        results = [c["results"] for c in ctx.calls if c["vendor"] == v and c["products"]]
        usd = round(1000 * api.record if api.record else 1000 * api.call / mean(results), 4) if results else None
        rows.append([op.name(v), m["calls"], f"{m['availability']}%", m["records_per_call"], mean(results), f"{m['p50_s']} s",
                     f"{m['p95_s']} s", m["usd_per_1000_records"], usd])
    lines = [title(res), "", "Products: every distinct ASIN a first page lists, a result or an ad. Results: the products "
             "it lists as Amazon's results, ads left out.", "", "## Availability, speed, price", ""]
    lines += table(["API", "Calls", "Returned products", "Products a call", "Results a call", "p50", "p95",
                    "$ per 1,000 products", "$ per 1,000 results"], rows)
    voids = [f"{op.name(v)} {ctx.voids[v]}" for v in order(vs) if ctx.voids[v]]
    if voids:
        lines += ["", "Calls refused for our own account, left out: " + ", ".join(voids) + "."]
    lines += [""] + NOTES
    lines += ["", "## Depth: " + ", ".join(ds) + ", paged until the API stops or 10 pages", "",
              "| API | " + " | ".join(ds) + " | Mean products | Mean calls |", "|---|" + "---|" * (len(ds) + 2)]
    for v in order(vs):
        d = ctx.depth.get(v)
        if not d:
            lines.append(f"| {op.name(v)} | {NO_DEPTH.get(v, 'not measured')} |" + " |" * (len(ds) + 1))
            continue
        cells = [f"{d['searches'][x]['products']} in {d['searches'][x]['calls']} calls" if x in d["searches"] else "not run"
                 for x in op.depth_ids()]
        lines.append(f"| {op.name(v)} | " + " | ".join(cells) + f" | {d['mean_products']} | {d['mean_calls']} |")
    lines += ["", "## Prices used (read on 28 December 2026)", ""] + prices(ctx, res)
    return "\n".join(lines) + "\n"
