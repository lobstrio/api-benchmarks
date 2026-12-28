"""The measures of the run, per API, from the raw answers (raw/, never committed): results/measures.json (read by
lobstr.io's operation page), one line per call in results/calls.ndjson, and results/summary.md.

Availability: calls that returned at least one home (a call refused for our own account is left out, common.void).
Speed: the seconds of each call, median (p50) and 95th percentile (p95).
Price: list price of one call on the API's best public plan (PRICES), over the homes it returned: $ per 1,000 homes.
Depth: results/depth.json (depth.py), the mean over the 3 depth searches of the distinct homes reached and the calls."""
import json, statistics, sys
sys.path.insert(0, ".")
import common, parse

V = ["lobstr", "hasdata", "realtyapi", "openwebninja"]
NAMES = {"lobstr": "lobstr.io", "hasdata": "HasData", "realtyapi": "RealtyAPI", "openwebninja": "OpenWeb Ninja",
         "apify": "Apify", "zillapi": "ZillAPI"}

# Dollars for one search call on each API's best public plan: the lowest unit price one can buy without a quote,
# billed monthly where a plan offers both, read 2026-12-28 on each pricing page. PER_HOME: priced by the home returned.
PRICES = {
    "lobstr": (0.0005, "Team $500 a month for 1,000,000 credits, 1 credit a call", "https://www.lobstr.io/pricing"),
    "hasdata": (249 / 300_000, "Growth $249 a month billed monthly for 3,000,000 credits, 10 credits a call",
                "https://hasdata.com/prices"),
    "realtyapi": (399 / 500_000, "MEGA $399 a month for 500,000 requests, 1 request a call", "https://www.realtyapi.io/pricing"),
    "openwebninja": (150 / 200_000, "Mega $150 a month for 200,000 requests, 1 request a call",
                     "https://www.openwebninja.com/api/real-time-zillow-data"),
    # Not run on 28/12/2026 (our accounts had no credits left); kept for the next run.
    "apify": (None, "Business: $0.0013 a home (one charged result each), no start fee",
              "https://apify.com/maxcopell/zillow-scraper/pricing"),
    "zillapi": (None, "Monthly $5 a month, top-ups $4 per 1,000 credits, 1 credit a home",
                "https://zillapi.com/pricing"),
}
PER_HOME = {"apify": 0.0013, "zillapi": 0.004}
LEFT_OUT = {
    "apify": "not run: the monthly free credit of our four Apify accounts was used up on 28/12/2026 (a search of 41 "
             "homes costs $0.094 on the free plan)",
    "zillapi": "not run: our free account had 12 credits left, and a search costs 1 credit a home (41 to 50)",
}
DEPTH_SEARCHES = {"houston-tx": "homes for sale in Houston, TX", "boise-id": "homes for sale in Boise, ID",
                  "78704": "homes for sale in ZIP code 78704 (Austin, TX)"}


def q(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p * (len(xs) - 1))))] if xs else None


def run():
    inp = common.inputs()
    searches = inp["searches"]
    depth = json.loads((common.ROOT / "results" / "depth.json").read_text()) \
        if (common.ROOT / "results" / "depth.json").exists() else {}
    calls, out = [], {}
    for v in V:
        secs, counts = [], []
        for s in searches:
            path = common.RAW / v / "search" / f"{s['id']}.json"
            if not path.exists():
                continue
            raw = json.loads(path.read_text())
            if common.void(raw):
                continue
            n = len(parse.homes(v, raw))
            secs.append(raw["seconds"])
            counts.append(n)
            calls.append({"vendor": v, "search": s["id"], "at": raw.get("at"), "status": raw.get("status"),
                          "seconds": raw.get("seconds"), "homes": n})
        if not secs:
            continue
        price, plan, url = PRICES[v]
        cost = PER_HOME[v] * sum(counts) if v in PER_HOME else price * len(counts)
        d = depth.get(v) or {}
        out[v] = {
            "calls": len(secs),
            "availability": round(100 * sum(c > 0 for c in counts) / len(counts), 1),
            "records_per_call": round(float(statistics.mean(counts)), 1),
            "p50_s": round(statistics.median(secs), 3), "p95_s": q(secs, 0.95),
            "usd_per_1000_records": round(1000 * cost / sum(counts), 4) if sum(counts) else None,
            "price_basis": plan, "price_source": url,
            "depth_records": d.get("mean_homes"), "depth_calls": d.get("mean_calls"),
        }
    res = {"operation": inp["operation"], "ran": inp["date"], "searches": len(searches), "unit": "homes",
           "depth_searches": [DEPTH_SEARCHES[x] for x in inp["depth"]], "vendors": out}
    return res, calls, depth


def md(res, depth):
    vs = res["vendors"]
    order = sorted(vs, key=lambda v: (-(vs[v]["availability"] or 0), vs[v]["p50_s"] or 999))
    lines = [f"# {res['operation']}: {res['searches']} searches, {len(vs)} APIs ({res['ran']})", "",
             "## Availability, speed, price", "",
             "| API | Calls | Returned homes | Homes a call | p50 | p95 | $ per 1,000 homes |", "|---|---|---|---|---|---|---|"]
    for v in order:
        m = vs[v]
        lines.append(f"| {NAMES[v]} | {m['calls']} | {m['availability']}% | {m['records_per_call']} | {m['p50_s']} s | "
                     f"{m['p95_s']} s | {m['usd_per_1000_records']} |")
    lines += ["", "## Depth: one search paged until the API stops, 10 pages at most", "",
              "| API | " + " | ".join(DEPTH_SEARCHES[x] for x in DEPTH_SEARCHES) + " | Mean |", "|---|---|---|---|---|"]
    for v in order:
        d = depth.get(v)
        if not d:
            continue
        cells = [f"{d['searches'][x]['homes']} homes, {d['searches'][x]['calls']} calls ({d['searches'][x]['stop']})"
                 for x in DEPTH_SEARCHES]
        lines.append(f"| {NAMES[v]} | " + " | ".join(cells) + f" | {d['mean_homes']} homes, {d['mean_calls']} calls |")
    lines += ["", "## Prices used (best public plan, read 28 December 2026)", ""]
    lines += [f"- {NAMES[v]}: {vs[v]['price_basis']} ({vs[v]['price_source']})" for v in order]
    lines += ["", "## Left out", ""]
    lines += [f"- {NAMES[v]}: {why}. Its price: {PRICES[v][1]} ({PRICES[v][2]})." for v, why in LEFT_OUT.items()]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    res, calls, depth = run()
    out = common.ROOT / "results"
    out.mkdir(exist_ok=True)
    (out / "measures.json").write_text(json.dumps(res, indent=1))
    (out / "calls.ndjson").write_text("".join(json.dumps(c) + "\n" for c in calls))
    (out / "summary.md").write_text(md(res, depth))
    print(md(res, depth))
