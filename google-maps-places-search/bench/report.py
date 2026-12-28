"""The measures of the run, per vendor, from the raw answers (raw/, never committed): results/measures.json, one line per
call in results/calls.ndjson, and results/summary.md.

Availability: calls that returned at least one place (a call refused for our own account is left out, common.void).
Where: distance of each place to the point asked; places also found by at least 2 other vendors.
Fields: share of places with each field of the basket (parse.BASKET).
Against Google: for the places Google's own Text Search also returned (same place id, any search of the run), whether
the phone, the website's domain, the rating and the review count agree with Google's.
Price: list price of one call on the vendor's best public plan (PRICES, read the day after the run), over the places the
vendor returned."""
import collections, json, math, statistics, sys
sys.path.insert(0, ".")
import common, parse

# lobstr.io, the two names that lead the market for this operation (Google US monthly searches, 27/12/2026: apify 40,500,
# serpapi 14,800), and Google's own API as the reference. The other adapters stay in vendors.py.
V = ["lobstr", "apify", "serpapi", "serper", "searchapi", "hasdata", "google"]

# Dollars for one search call (about 20 places) on each API's best public plan: the lowest unit price one can buy
# without a quote, billed monthly where a plan offers both, read 2026-12-28 on each pricing page.
PRICES = {
    "lobstr": (0.0005, "Team $500 a month for 1,000,000 credits, 1 credit a call", "https://www.lobstr.io/pricing"),
    "serpapi": (106050 / 54_000_000, "Cloud 54M $106,050 a month for 54,000,000 searches, 1 search a call", "https://serpapi.com/pricing"),
    "searchapi": (0.001, "Octo 5M $5,000 a month for 5,000,000 searches, 1 search a call", "https://www.searchapi.io/pricing"),
    "serper": (0.0009, "Ultimate $3,750 for 12,500,000 credits, 3 credits a maps call", "https://serper.dev"),
    "hasdata": (249 / 300_000, "Growth $249 a month billed monthly for 3,000,000 credits, 10 credits a call", "https://hasdata.com/prices"),
    "apify": (None, "Business: $0.0015 a place scraped, plus $0.00005 a run", "https://apify.com/compass/crawler-google-places"),
    "google": (0.00263, "Text Search Enterprise, $2.63 per 1,000 calls past 5,000,000 a month", "https://developers.google.com/maps/billing-and-pricing/pricing"),
}
PER_PLACE = {"apify": 0.0015}


def km(a, b, c, d):
    if None in (a, b, c, d):
        return None
    r = math.radians
    h = math.sin(r(c - a) / 2) ** 2 + math.cos(r(a)) * math.cos(r(c)) * math.sin(r(d - b) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def q(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p * (len(xs) - 1))))] if xs else None


def pct(xs):
    return round(100 * sum(xs) / len(xs), 1) if xs else None


def run():
    searches = common.inputs()["searches"]
    answers, calls = {}, []
    for v in V:
        for s in searches:
            path = common.RAW / v / "search" / f"{s['id']}.json"
            if not path.exists():
                continue
            raw = json.loads(path.read_text())
            if common.void(raw):
                continue
            r = parse.places(v, s["id"]) or {}
            answers[(v, s["id"])] = r
            calls.append({"vendor": v, "search": s["id"], "at": raw.get("at"), "status": raw.get("status"),
                          "seconds": raw.get("seconds"), "places": len(r.get("places") or [])})
    # Each vendor is measured on the searches it ran (all 100, unless our credits ran out first: its count says so).
    vendors = [v for v in V if any(k[0] == v for k in answers)]
    truth = {}
    for (v, s), r in answers.items():
        if v == "google":
            for p in r.get("places") or []:
                truth[p["place_id"]] = p
    out = {}
    for v in vendors:
        st = collections.defaultdict(list)
        for s in [x["id"] for x in searches if (v, x["id"]) in answers]:
            r = answers[(v, s)]
            inp = next(x for x in searches if x["id"] == s)
            places = r.get("places") or []
            st["seconds"].append(r.get("seconds") or 0)
            st["ok"].append(bool(places))
            st["count"].append(len(places))
            seen = collections.Counter()
            for w in vendors:
                if w != v:
                    seen.update({p["place_id"] for p in (answers.get((w, s)) or {}).get("places") or [] if p["place_id"]})
            for p in places:
                d = km(inp["lat"], inp["lng"], p.get("lat"), p.get("lng"))
                if d is not None:
                    st["km"].append(d)
                st["shared"].append(seen[p["place_id"]] >= 2)
                for f in parse.BASKET:
                    st["f_" + f].append(bool(p.get(f)))
                g = truth.get(p["place_id"]) if v != "google" else None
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
        n = len(st["ok"])
        places = sum(st["count"])
        price, plan, url = PRICES[v]
        cost = (PER_PLACE[v] * places + (0.00005 * n if v == "apify" else 0)) if v in PER_PLACE else (price or 0) * n
        out[v] = {
            "calls": n, "answered": sum(st["ok"]), "availability": pct(st["ok"]),
            "places": places, "places_per_call": statistics.median(st["count"]) if st["count"] else None,
            "p50_s": q(st["seconds"], 0.5), "p95_s": q(st["seconds"], 0.95),
            "median_km": round(statistics.median(st["km"]), 1) if st["km"] else None,
            "within_15km": pct([x <= 15 for x in st["km"]]), "found_by_2_others": pct(st["shared"]),
            "fields": {f: pct(st["f_" + f]) for f in parse.BASKET},
            "checked_against_google": len(st["checked"]),
            "agrees_with_google": {"phone": pct(st["phone"]), "website": pct(st["website"]),
                                   "rating": pct(st["rating"]), "review_count": pct(st["count_ok"])},
            "usd_per_1000_places": round(1000 * cost / places, 4) if places else None,
            "price_basis": plan, "price_source": url,
        }
    return {"searches": len(searches), "vendors": out}, calls


def md(res):
    vs = res["vendors"]
    order = sorted(vs, key=lambda v: (-(vs[v]["availability"] or 0), vs[v]["p50_s"] or 999))
    lines = [f"# google_maps/places/search: {res['searches']} searches, {len(vs)} APIs", ""]
    lines += ["## Availability, speed, price", "",
              "| API | Calls | Returned places | Places a call | p50 | p95 | $ per 1,000 places |", "|---|---|---|---|---|---|---|"]
    for v in order:
        m = vs[v]
        lines.append(f"| {v} | {m['calls']} | {m['availability']}% | {m['places_per_call']} | {m['p50_s']} s | {m['p95_s']} s | "
                     f"{m['usd_per_1000_places']} |")
    lines += ["", "## Where the places are", "", "| API | Median distance to the point | Within 15 km | Also found by 2 others |",
              "|---|---|---|---|"]
    for v in order:
        m = vs[v]
        lines.append(f"| {v} | {m['median_km']} km | {m['within_15km']}% | {m['found_by_2_others']}% |")
    lines += ["", "## Fields filled (share of places)", "", "| API | " + " | ".join(parse.BASKET) + " |",
              "|---|" + "---|" * len(parse.BASKET)]
    for v in order:
        lines.append(f"| {v} | " + " | ".join(f"{vs[v]['fields'][f]}%" for f in parse.BASKET) + " |")
    lines += ["", "## Against Google's own Places API (places Google also returned)", "",
              "| API | Places checked | Phone | Website | Rating | Review count |", "|---|---|---|---|---|---|"]
    for v in order:
        if v == "google":
            continue
        m, a = vs[v], vs[v]["agrees_with_google"]
        lines.append(f"| {v} | {m['checked_against_google']} | {a['phone']}% | {a['website']}% | {a['rating']}% | {a['review_count']}% |")
    lines += ["", "## Prices used", ""] + [f"- {v}: {vs[v]['price_basis']} ({vs[v]['price_source']})" for v in order]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    res, calls = run()
    out = common.ROOT / "results"
    (out / "measures.json").write_text(json.dumps(res, indent=1))
    (out / "calls.ndjson").write_text("".join(json.dumps(c) + "\n" for c in calls))
    (out / "summary.md").write_text(md(res))
    print(md(res))
