"""zillow/homes/search, 28 December 2026: homes for sale in 10 places, from a large city to a small ZIP code
(inputs.json, written by places.py), the first page, default settings; a home counted by its zpid. Zillow's own APIs
are not here: MLS Listings and Public Records are "currently invite only", the Zestimates API is for businesses with a
commercial use, and none searches homes by place (zillowgroup.com/developers). Adapted from the Zillow article test
of 7 December 2026 (../zillow): the zillow_homes_search class of each module of engine/vendors/."""
from engine.spec import API
from engine.summary import order, prices, table, title
from engine.vendors import apify, hasdata, lobstr, openwebninja, realtyapi, zillapi

UNIT = "homes"
TIMEOUT = 180
FOLLOW_REDIRECTS = True

# Dollars for one search call on each API's best public plan: the lowest unit price one can buy without a quote,
# billed monthly where a plan offers both, read 2026-12-28 on each pricing page. Apify: by the home returned.
APIS = {
    "lobstr": API(lobstr.zillow_homes_search, "Team $500 a month for 1,000,000 credits, 1 credit a call",
                  "https://www.lobstr.io/pricing", call=0.0005, name="lobstr.io"),
    # Its depth: one run a search, up to 410 homes at $0.0023 a home on Apify's free plan, the smallest search first,
    # while a run leaves room under $1.70.
    "apify": API(apify.zillow_homes_search, "Business: $0.0013 a home (one charged result each), no start fee",
                 "https://apify.com/maxcopell/zillow-scraper/pricing", record=0.0013, name="Apify",
                 depth_budget=(1.70, 410 * 0.0023), depth_reverse=True),
    "hasdata": API(hasdata.zillow_homes_search, "Growth $249 a month billed monthly for 3,000,000 credits, 10 credits a call",
                   "https://hasdata.com/prices", call=249 / 300_000, name="HasData"),
    "realtyapi": API(realtyapi.zillow_homes_search, "MEGA $399 a month for 500,000 requests, 1 request a call",
                     "https://www.realtyapi.io/pricing", call=399 / 500_000, name="RealtyAPI"),
    "openwebninja": API(openwebninja.zillow_homes_search, "Mega $150 a month for 200,000 requests, 1 request a call",
                        "https://www.openwebninja.com/api/real-time-zillow-data", call=150 / 200_000, name="OpenWeb Ninja"),
}
OTHERS = {"zillapi": zillapi.zillow_homes_search}
# Not run on 28/12/2026; kept for the next run: (name, why, plan, price source).
LEFT_OUT = {"zillapi": ("ZillAPI", "not run: our free account had 12 credits left, and a search costs 1 credit a home (41 to 50)",
                        "Monthly $5 a month, top-ups $4 per 1,000 credits, 1 credit a home", "https://zillapi.com/pricing")}
DEPTH_LABELS = {"houston-tx": "homes for sale in Houston, TX", "boise-id": "homes for sale in Boise, ID",
                "78704": "homes for sale in ZIP code 78704 (Austin, TX)"}

# As the files of 28 December 2026 were written.
FINAL_NEWLINE = False
DEPTH_JSON = {"fields": ("unit", "rows", "calls", "stop"), "means": ("unit", "calls"), "first_page_failed": False,
              "order": "apis"}


def summary(res, ctx):
    op, vs = ctx.op, res["vendors"]
    rows = [[op.name(v), m["calls"], f"{m['availability']}%", m["records_per_call"], f"{m['p50_s']} s", f"{m['p95_s']} s",
             m["usd_per_1000_records"]] for v, m in ((v, vs[v]) for v in order(vs))]
    lines = [title(res), "", "## Availability, speed, price", ""]
    lines += table(["API", "Calls", "Returned homes", "Homes a call", "p50", "p95", "$ per 1,000 homes"], rows)
    lines += ["", "## Depth: one search paged until the API stops, 10 pages at most", ""]
    rows = []
    for v in order(vs):
        d = ctx.depth.get(v)
        if d:
            rows.append([op.name(v)] + [f"{x['homes']} homes, {x['calls']} call{'s' if x['calls'] > 1 else ''} ({x['stop']})"
                                        for x in (d["searches"][sid] for sid in DEPTH_LABELS)] +
                        [f"{d['mean_homes']} homes, {d['mean_calls']} calls"])
    lines += table(["API"] + list(DEPTH_LABELS.values()) + ["Mean"], rows)
    lines += ["", "## Prices used (best public plan, read 28 December 2026)", ""] + prices(ctx, res)
    lines += ["", "## Left out", ""] + [f"- {name}: {why}. Its price: {plan} ({source})."
                                         for name, why, plan, source in LEFT_OUT.values()]
    return "\n".join(lines) + "\n"
