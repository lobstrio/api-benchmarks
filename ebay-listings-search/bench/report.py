"""The measures of the run, per API, from the raw answers (raw/, never committed): results/measures.json (read by the
operation's page on lobstr.io), results/calls.ndjson (one line per call) and results/summary.md.

Availability: calls that returned at least one listing (a call refused for our own account is left out, common.void).
Listings a call: distinct eBay item numbers in an answer, their mean over the calls that returned listings. Speed: every call's time, its median and 95th
percentile, failed calls included. Price: the list price of one call on each API's best public plan (PRICES), over the
listings it returned; a failed call is not billed by any of these APIs. Depth: results/depth.json (depth.py)."""
import collections, json, statistics, sys
sys.path.insert(0, ".")
import common, parse

V = ["lobstr", "serpapi", "searchapi", "scraperapi", "reefapi", "apify"]

# Dollars for one search call on each API's best public plan: the lowest unit price one can buy without a quote,
# billed monthly where a plan offers both, read 2026-12-28 on each pricing page.
PRICES = {
    "lobstr": (0.0005, "Team $500 a month for 1,000,000 credits, 1 credit a call", "https://www.lobstr.io/pricing"),
    "serpapi": (106050 / 54_000_000, "Cloud 54M $106,050 a month for 54,000,000 searches, 1 search a call",
                "https://serpapi.com/pricing"),
    "searchapi": (5000 / 5_000_000, "Octo 5M $5,000 a month for 5,000,000 searches, 1 search a call",
                  "https://www.searchapi.io/pricing"),
    "scraperapi": (1975 / 21_500_000 * 5, "Advanced $1,975 a month for 21,500,000 credits, 5 credits an eBay call",
                   "https://www.scraperapi.com/pricing/"),
    "reefapi": (200 / 300_000, "Enterprise $200 a month for 300,000 credits, 1 credit a search", "https://reefapi.com/pricing"),
    "apify": (None, "Business: $0.003 a listing (fast item), plus $0.02 a run (Actor start)",
              "https://apify.com/memo23/ebay-search-scraper-ppe"),
}
PER_RECORD = {"apify": (0.003, 0.02)}  # (per listing, per run)

# Why an API's depth rests on fewer than the 3 searches, and how Apify's was read (summary.md).
DEPTH_WHY = {
    "searchapi": ", \"pokemon charizard card\": our free searches ran out.",
    "scraperapi": ": its first page failed (500) on \"honda civic brake pads\", its second page on the two others.",
    "apify": (": one run each, maxItems 600 (eBay's 10 pages of 60) and detailedItems off, as in the run; 600 distinct "
              "listings on both, the cap: its 600 rows hold no repeat. Its runs charged {usd}; a third would have passed "
              "this depth's $4.80 budget."),
}

NAMES = {"lobstr": "lobstr.io", "serpapi": "SerpApi", "searchapi": "SearchApi", "scraperapi": "ScraperAPI",
         "reefapi": "ReefAPI", "apify": "Apify (memo23)"}


def q(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p * (len(xs) - 1))))] if xs else None


def run():
    searches = common.inputs()["searches"]
    calls, out = [], {}
    depth = {}
    dp = common.ROOT / "results" / "depth.json"
    if dp.exists():
        depth = json.loads(dp.read_text())
    for v in V:
        st = collections.defaultdict(list)
        for s in searches:
            path = common.RAW / v / "search" / f"{s['id']}.json"
            if not path.exists():
                continue
            raw = json.loads(path.read_text())
            if common.void(raw):
                continue
            # A listing is a record with an eBay item number, counted once: ScraperAPI's answers also hold rows that link
            # to other searches, and some listings twice.
            rows = sorted({r["id"] for r in parse.listings(v, raw.get("json")) if r["id"]}) if raw.get("status") in (200, 201) else []
            calls.append({"vendor": v, "search": s["id"], "at": raw.get("at"), "status": raw.get("status"),
                          "seconds": raw.get("seconds"), "listings": len(rows)})
            st["seconds"].append(raw.get("seconds") or 0)
            st["ok"].append(bool(rows))
            if rows:
                st["count"].append(len(rows))
        if not st["ok"]:
            continue
        price, plan, url = PRICES[v]
        records = sum(st["count"])
        answered = len(st["count"])
        cost = (PER_RECORD[v][0] * records + PER_RECORD[v][1] * answered) if v in PER_RECORD else price * answered
        d = depth.get(v) or {}
        out[v] = {
            "calls": len(st["ok"]),
            "availability": round(100 * sum(st["ok"]) / len(st["ok"]), 1),
            "records_per_call": round(float(statistics.mean(st["count"])), 1) if st["count"] else None,
            "p50_s": q(st["seconds"], 0.5), "p95_s": q(st["seconds"], 0.95),
            "usd_per_1000_records": round(1000 * cost / records, 4) if records else None,
            "price_basis": plan, "price_source": url,
            "depth_records": d.get("mean_listings"), "depth_calls": d.get("mean_calls"),
        }
    res = {"operation": "ebay/listings/search", "ran": common.inputs()["date"], "searches": len(searches),
           "unit": "listings",
           "depth_searches": ['"pokemon charizard card" on ebay.com', '"honda civic brake pads" on ebay.com',
                              '"canon ae-1 film camera" on ebay.com'],
           "vendors": out}
    return res, calls


def md(res):
    vs = res["vendors"]
    order = sorted(vs, key=lambda v: (-(vs[v]["availability"] or 0), vs[v]["p50_s"] or 999))
    lines = [f"# {res['operation']}: {res['searches']} searches on ebay.com, {len(vs)} APIs ({res['ran']})", "",
             "| API | Calls | Returned listings | Listings a call | p50 | p95 | $ per 1,000 listings | Depth: listings (calls) |",
             "|---|---|---|---|---|---|---|---|"]
    for v in order:
        m = vs[v]
        dep = f"{m['depth_records']} ({m['depth_calls']})" if m["depth_records"] is not None else "not measured"
        lines.append(f"| {NAMES[v]} | {m['calls']} | {m['availability']}% | {m['records_per_call']} | {m['p50_s']} s | "
                     f"{m['p95_s']} s | {m['usd_per_1000_records']} | {dep} |")
    lines += ["", "Depth: " + ", ".join(res["depth_searches"]) + ", each paged until the API stops or 10 pages; the mean "
              "of the distinct listings reached and of the calls it took, over the searches whose first page answered "
              "(results/depth.json):", ""]
    dp = common.ROOT / "results" / "depth.json"
    depth = json.loads(dp.read_text()) if dp.exists() else {}
    for v in order:
        d = depth.get(v)
        ok = [sid for sid in d["searches"] if sid not in d["first_page_failed"]] if d else []
        if not d or (len(ok) == len(res["depth_searches"]) and v != "apify"):
            continue
        note = f"- {NAMES[v]}: {len(ok)} of {len(res['depth_searches'])} searches" + DEPTH_WHY.get(v, "")
        if v == "apify":
            usd = sum(x["pages"][0].get("usd") or 0 for x in d["searches"].values())
            note = note.replace("{usd}", f"${usd:.2f}")
        lines.append(note)
    lines += ["", "## Prices used", ""]
    lines += [f"- {NAMES[v]}: {vs[v]['price_basis']} ({vs[v]['price_source']})" for v in order]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    res, calls = run()
    out = common.ROOT / "results"
    (out / "measures.json").write_text(json.dumps(res, indent=1) + "\n")
    (out / "calls.ndjson").write_text("".join(json.dumps(c) + "\n" for c in calls))
    (out / "summary.md").write_text(md(res))
    print(md(res))
