"""The measures of the run, per API, from the raw answers (raw/, never committed): results/measures.json (the schema
the operation's page reads), one line per call in results/calls.ndjson, and results/summary.md.

Availability: calls that returned at least one product (a call refused for our own account is left out, common.void).
Products: each distinct ASIN an answer lists, a result or an ad (parse.py); results alone are shown apart.
Speed: the time of each call, its median (p50) and 95th percentile (p95).
Price: list price of one call on the API's best public plan (PRICES, read on 28 December 2026), over the products it
returned on a first page (mean of the calls that returned products); per result for Apify, which charges per result.
Depth: results/depth.json (depth.py)."""
import json, statistics, sys
sys.path.insert(0, ".")
import common, parse

V = ["lobstr", "rainforest", "serpapi", "scraperapi", "hasdata", "rapidapi", "apify"]
NAMES = {"lobstr": "lobstr.io", "rainforest": "Rainforest API", "serpapi": "SerpApi", "scraperapi": "ScraperAPI",
         "hasdata": "HasData", "rapidapi": "Real-Time Amazon Data (RapidAPI)", "apify": "Apify (junglee/amazon-crawler)"}
RAN = "2026-12-28"

# Dollars for one search call (one Amazon page) on each API's best public plan: the lowest unit price one can buy
# without a quote, billed monthly where a plan offers both, read 2026-12-28 on each pricing page.
PRICES = {
    "lobstr": (500 / 1_000_000, "Team $500 a month for 1,000,000 credits, 1 credit a call", "https://www.lobstr.io/pricing"),
    "rainforest": (9000 / 20_000_000, "Volume $9,000 a month billed monthly for 20,000,000 credits, 1 credit a search",
                   "https://trajectdata.com/pricing/rainforest-api"),
    "serpapi": (106050 / 54_000_000, "Cloud 54M $106,050 a month for 54,000,000 searches, 1 search a call",
                "https://serpapi.com/pricing"),
    "scraperapi": (5 * 1975 / 21_500_000, "Advanced $1,975 a month billed monthly for 21,500,000 credits, 5 credits an Amazon call",
                   "https://www.scraperapi.com/pricing/"),
    "hasdata": (10 * 249 / 3_000_000, "Growth $249 a month billed monthly for 3,000,000 credits (the same rate up to "
                "20,000,000), 10 credits a call", "https://hasdata.com/prices"),
    "rapidapi": (2000 / 5_000_000, "Real-Time Amazon Data (Mega) on RapidAPI, MEGA $2,000 a month for 5,000,000 requests, "
                 "1 request a call", "https://rapidapi.com/letscrape-6bRBa3QguO5/api/real-time-amazon-data-mega/pricing"),
    "apify": (None, "Business: $0.003 a result (pay per event, no fee per run)", "https://apify.com/junglee/amazon-crawler"),
}
PER_RESULT = {"apify": 0.003}
# What the tables need to say about how the run went (the calls themselves are in results/calls.ndjson).
NOTES = ["Apify's first account ran out of free credit after 8 searches: its last 2 (office chair, dog food) ran at 16:51 UTC on a second account, about 35 minutes after the other APIs' calls."]
NO_DEPTH = {"apify": "not measured: our free Apify credit ran out"}


def q(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p * (len(xs) - 1))))] if xs else None


def pct(xs):
    return round(100 * sum(xs) / len(xs), 1) if xs else None


def mean(xs):
    return round(statistics.mean(xs), 1) if xs else None


def run():
    inp = common.inputs()
    searches = inp["searches"]
    depth_file = common.ROOT / "results" / "depth.json"
    depth = json.loads(depth_file.read_text()) if depth_file.exists() else {}
    calls, out, extra = [], {}, {}
    for v in V:
        secs, ok, every, results, voids = [], [], [], [], 0
        for s in searches:
            a = parse.answer(v, s["id"])
            if a is None:
                continue
            if common.void(a):
                voids += 1
                continue
            e, r = parse.products(v, a) if a.get("status") in (200, 201) else ([], [])
            calls.append({"vendor": v, "search": s["id"], "at": a.get("at"), "status": a.get("status"),
                          "seconds": a.get("seconds"), "products": len(e), "results": len(r)})
            secs.append(a.get("seconds") or 0)
            ok.append(bool(e))
            if e:
                every.append(len(e))
                results.append(len(r))
        if not ok:
            continue
        per_call = mean(every)
        price, basis, url = PRICES[v]
        usd = 1000 * PER_RESULT[v] if v in PER_RESULT else (1000 * price / per_call if per_call else None)
        d = depth.get(v)
        out[v] = {
            "calls": len(ok), "availability": pct(ok), "records_per_call": per_call,
            "p50_s": q(secs, 0.5), "p95_s": q(secs, 0.95),
            "usd_per_1000_records": round(usd, 4) if usd is not None else None,
            "price_basis": basis, "price_source": url,
            "depth_records": d["mean_products"] if d else None, "depth_calls": d["mean_calls"] if d else None,
        }
        extra[v] = {"void": voids, "results_per_call": mean(results),
                    "usd_per_1000_results": round(1000 * PER_RESULT[v] if v in PER_RESULT else 1000 * price / mean(results), 4)
                    if results else None, "depth": d}
    words = {s["id"]: s["query"] for s in searches}
    res = {"operation": inp["operation"], "ran": RAN, "searches": len(searches), "unit": "products",
           "depth_searches": [f"\"{words[x]}\" on amazon.com" for x in inp["depth"]], "vendors": out}
    return res, calls, extra


def md(res, extra):
    vs = res["vendors"]
    order = sorted(vs, key=lambda v: (-(vs[v]["availability"] or 0), vs[v]["p50_s"] or 999))
    lines = [f"# {res['operation']}: {res['searches']} searches, {len(vs)} APIs ({res['ran']})", "",
             "Products: every distinct ASIN a first page lists, a result or an ad. Results: the products it lists as "
             "Amazon's results, ads left out.", "",
             "## Availability, speed, price", "",
             "| API | Calls | Returned products | Products a call | Results a call | p50 | p95 | $ per 1,000 products | $ per 1,000 results |",
             "|---|---|---|---|---|---|---|---|---|"]
    for v in order:
        m, x = vs[v], extra[v]
        lines.append(f"| {NAMES[v]} | {m['calls']} | {m['availability']}% | {m['records_per_call']} | {x['results_per_call']} | "
                     f"{m['p50_s']} s | {m['p95_s']} s | {m['usd_per_1000_records']} | {x['usd_per_1000_results']} |")
    voids = [f"{NAMES[v]} {extra[v]['void']}" for v in order if extra[v]["void"]]
    if voids:
        lines += ["", "Calls refused for our own account, left out: " + ", ".join(voids) + "."]
    lines += [""] + NOTES
    lines += ["", "## Depth: " + ", ".join(res["depth_searches"]) + ", paged until the API stops or 10 pages", "",
              "| API | " + " | ".join(res["depth_searches"]) + " | Mean products | Mean calls |",
              "|---|" + "---|" * (len(res["depth_searches"]) + 2)]
    for v in order:
        d = extra[v]["depth"]
        if not d:
            lines.append(f"| {NAMES[v]} | {NO_DEPTH.get(v, 'not measured')} |" + " |" * (len(res["depth_searches"]) + 1))
            continue
        cells = [f"{d['searches'][x]['products']} in {d['searches'][x]['calls']} calls" if x in d["searches"] else "not run"
                 for x in common.inputs()["depth"]]
        lines.append(f"| {NAMES[v]} | " + " | ".join(cells) + f" | {d['mean_products']} | {d['mean_calls']} |")
    lines += ["", "## Prices used (read on 28 December 2026)", ""] + [
        f"- {NAMES[v]}: {vs[v]['price_basis']} ({vs[v]['price_source']})" for v in order]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    res, calls, extra = run()
    out = common.ROOT / "results"
    out.mkdir(exist_ok=True)
    (out / "measures.json").write_text(json.dumps(res, indent=1))
    (out / "calls.ndjson").write_text("".join(json.dumps(c) + "\n" for c in calls))
    (out / "summary.md").write_text(md(res, extra))
    print(md(res, extra))
