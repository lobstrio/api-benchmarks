"""google_maps/places/search, 27 December 2026: 100 searches, 10 kinds of place in 10 US cities, each at the city centre,
zoom 14 (inputs.json), the first page of results, about 20 places. Beyond the measures of every operation, this one
measures where the places are, the fields they hold, and how they agree with Google's own Places API; its
measures.json is the first schema of these tests (the operation's page reads it as it is). Adapters: the
google_maps_places_search class of each module of engine/vendors/."""
import collections, math, re, statistics
from engine.report import pct, q
from engine.spec import API
from engine.summary import order
from engine.vendors import apify, dataforseo, google, hasdata, lobstr, outscraper, scrapebadger, scrapingdog, searchapi, \
    serpapi, serper

UNIT = "places"

# lobstr.io, the two names that lead the market for this operation (Google US monthly searches, 27/12/2026: apify 40,500,
# serpapi 14,800), three APIs that sell this search by the call, and Google's own API as the reference. Dollars for one
# search call (about 20 places) on each API's best public plan: the lowest unit price one can buy without a quote,
# billed monthly where a plan offers both, read 2026-12-28 on each pricing page. The depth pages each API until it
# stops: depth_pages, the most pages each was given.
APIS = {
    "lobstr": API(lobstr.google_maps_places_search, "Team $500 a month for 1,000,000 credits, 1 credit a call",
                  "https://www.lobstr.io/pricing", call=0.0005, depth_pages=25),
    "apify": API(apify.google_maps_places_search, "Business: $0.0015 a place scraped, plus $0.00005 a run",
                 "https://apify.com/compass/crawler-google-places", record=0.0015, run=0.00005),
    "serpapi": API(serpapi.google_maps_places_search, "Cloud 54M $106,050 a month for 54,000,000 searches, 1 search a call",
                   "https://serpapi.com/pricing", call=106050 / 54_000_000, depth_pages=20),
    "serper": API(serper.google_maps_places_search, "Ultimate $3,750 for 12,500,000 credits, 3 credits a maps call",
                  "https://serper.dev", call=0.0009, depth_pages=25),
    "searchapi": API(searchapi.google_maps_places_search, "Octo 5M $5,000 a month for 5,000,000 searches, 1 search a call",
                     "https://www.searchapi.io/pricing", call=0.001, depth_pages=25),
    "hasdata": API(hasdata.google_maps_places_search, "Growth $249 a month billed monthly for 3,000,000 credits, 10 credits "
                   "a call", "https://hasdata.com/prices", call=249 / 300_000, depth_pages=25),
    "google": API(google.google_maps_places_search, "Text Search Enterprise, $2.63 per 1,000 calls past 5,000,000 a month",
                  "https://developers.google.com/maps/billing-and-pricing/pricing", call=0.00263),
}
# Adapters of APIs left out of the tables.
OTHERS = {"dataforseo": dataforseo.google_maps_places_search, "outscraper": outscraper.google_maps_places_search,
          "scrapingdog": scrapingdog.google_maps_places_search, "scrapebadger": scrapebadger.google_maps_places_search}
# The depth ran on other accounts.
DEPTH_KEYS = {"SEARCHAPI_API_KEY": "SEARCHAPI_API_KEY_DEPTH", "APIFY_TOKEN": "APIFY_TOKEN_DEPTH"}

# As the files of 27 December 2026 were written.
FINAL_NEWLINE = False
DEPTH_JSON = {"fields": ("unit", "rows", "calls"), "means": ("unit",), "first_page_failed": False, "order": "files"}

# The fields of a place (README: basket A).
BASKET = ["name", "categories", "address", "coordinates", "phone", "website", "rating", "hours"]


def digits(v):
    d = re.sub(r"\D", "", v or "")
    return d[-10:] if len(d) >= 10 else None


def domain(v):
    m = re.match(r"^(?:https?://)?(?:www\.)?([^/?#]+)", (v or "").strip().lower())
    return m.group(1) if m and "." in m.group(1) else None


def km(a, b, c, d):
    if None in (a, b, c, d):
        return None
    r = math.radians
    h = math.sin(r(c - a) / 2) ** 2 + math.cos(r(a)) * math.cos(r(c)) * math.sin(r(d - b) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def measures(ctx):
    """Availability, speed, price; where: the distance of each place to the point asked, and the places also found by
    at least 2 other APIs; fields: the share of places with each field of the basket; against Google: for the places
    Google's own Text Search also returned (same place id, any search of the run), whether the phone, the website's
    domain, the rating and the review count agree with Google's."""
    searches = ctx.op.searches
    answers = {}
    for v, rows in ctx.answers.items():
        for s, a, records in rows:
            answers[(v, s["id"])] = {"seconds": a.get("seconds"), "places": [
                {**p, "phone_v": digits(p["phone"]), "website_v": domain(p["website"]), **{k: bool(p[k]) for k in BASKET}}
                for p in records]}
    vendors = [v for v in APIS if any(k[0] == v for k in answers)]
    truth = {p["id"]: p for (v, s), r in answers.items() if v == "google" for p in r["places"]}
    out = {}
    for v in vendors:
        st = collections.defaultdict(list)
        for inp in [x for x in searches if (v, x["id"]) in answers]:
            r = answers[(v, inp["id"])]
            places = r["places"]
            st["seconds"].append(r.get("seconds") or 0)
            st["ok"].append(bool(places))
            st["count"].append(len(places))
            seen = collections.Counter()
            for w in vendors:
                if w != v:
                    seen.update({p["id"] for p in (answers.get((w, inp["id"])) or {}).get("places") or [] if p["id"]})
            for p in places:
                d = km(inp["lat"], inp["lng"], p.get("lat"), p.get("lng"))
                if d is not None:
                    st["km"].append(d)
                st["shared"].append(seen[p["id"]] >= 2)
                for f in BASKET:
                    st["f_" + f].append(bool(p.get(f)))
                g = truth.get(p["id"]) if v != "google" else None
                if g:
                    st["checked"].append(1)
                    if p.get("phone_v") and g.get("phone_v"):
                        st["phone"].append(p["phone_v"] == g["phone_v"])
                    if p.get("website_v") and g.get("website_v"):
                        st["website"].append(p["website_v"] == g["website_v"])
                    if p.get("rating_v") is not None and g.get("rating_v") is not None:
                        st["rating"].append(abs(float(p["rating_v"]) - float(g["rating_v"])) < 0.05)
                    if p.get("count_v") is not None and g.get("count_v") is not None:
                        a, b = float(p["count_v"]), float(g["count_v"])
                        st["count_ok"].append(abs(a - b) <= max(2, 0.02 * b))
        n, places, api = len(st["ok"]), sum(st["count"]), APIS[v]
        cost = (api.call or 0) * n + (api.record or 0) * places + (api.run or 0) * n
        out[v] = {
            "calls": n, "answered": sum(st["ok"]), "availability": pct(st["ok"]),
            "places": places, "places_per_call": statistics.median(st["count"]) if st["count"] else None,
            "p50_s": q(st["seconds"], 0.5), "p95_s": q(st["seconds"], 0.95),
            "median_km": round(statistics.median(st["km"]), 1) if st["km"] else None,
            "within_15km": pct([x <= 15 for x in st["km"]]), "found_by_2_others": pct(st["shared"]),
            "fields": {f: pct(st["f_" + f]) for f in BASKET},
            "checked_against_google": len(st["checked"]),
            "agrees_with_google": {"phone": pct(st["phone"]), "website": pct(st["website"]),
                                   "rating": pct(st["rating"]), "review_count": pct(st["count_ok"])},
            "usd_per_1000_places": round(1000 * cost / places, 4) if places else None,
            "price_basis": api.plan, "price_source": api.source,
        }
    return {"searches": len(searches), "vendors": out}


def summary(res, ctx):
    vs = res["vendors"]
    o = order(vs)
    lines = [f"# google_maps/places/search: {res['searches']} searches, {len(vs)} APIs", ""]
    lines += ["## Availability, speed, price", "",
              "| API | Calls | Returned places | Places a call | p50 | p95 | $ per 1,000 places |", "|---|---|---|---|---|---|---|"]
    for v in o:
        m = vs[v]
        lines.append(f"| {v} | {m['calls']} | {m['availability']}% | {m['places_per_call']} | {m['p50_s']} s | {m['p95_s']} s | "
                     f"{m['usd_per_1000_places']} |")
    lines += ["", "## Where the places are", "", "| API | Median distance to the point | Within 15 km | Also found by 2 others |",
              "|---|---|---|---|"]
    for v in o:
        m = vs[v]
        lines.append(f"| {v} | {m['median_km']} km | {m['within_15km']}% | {m['found_by_2_others']}% |")
    lines += ["", "## Fields filled (share of places)", "", "| API | " + " | ".join(BASKET) + " |",
              "|---|" + "---|" * len(BASKET)]
    for v in o:
        lines.append(f"| {v} | " + " | ".join(f"{vs[v]['fields'][f]}%" for f in BASKET) + " |")
    lines += ["", "## Against Google's own Places API (places Google also returned)", "",
              "| API | Places checked | Phone | Website | Rating | Review count |", "|---|---|---|---|---|---|"]
    for v in o:
        if v == "google":
            continue
        m, a = vs[v], vs[v]["agrees_with_google"]
        lines.append(f"| {v} | {m['checked_against_google']} | {a['phone']}% | {a['website']}% | {a['rating']}% | {a['review_count']}% |")
    lines += ["", "## Prices used", ""] + [f"- {v}: {vs[v]['price_basis']} ({vs[v]['price_source']})" for v in o]
    return "\n".join(lines) + "\n"
