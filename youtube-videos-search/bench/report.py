"""The measures of the run, per API, from the raw answers (raw/, never committed): results/measures.json (read by the
operation's page), one line per call in results/calls.ndjson, and results/summary.md.

Availability: calls that returned at least one video (a call refused for our own account is left out, common.void).
Videos: the search's video results, the API's main list (parse.ids); the page's Shorts shelves are counted apart.
Speed: p50 is the median of the call times, p95 their 95th percentile (nearest rank).
Price: list price of one call on the API's best public plan (PRICES, read 2026-12-28), over the videos it returned;
Apify is priced by the video.
Depth: results/depth.json (depth.py), the mean over the 3 depth searches."""
import json, statistics, sys
sys.path.insert(0, ".")
import common, parse, vendors

V = list(vendors.ALL)
UNIT = "videos"
DEPTH_SEARCHES = ["how to start a podcast", "email marketing tips", "home workout for beginners"]

# Dollars for one search call on each API's best public plan: the lowest unit price one can buy without a quote,
# billed monthly where a plan offers both, read 2026-12-28 on each pricing page. Apify: dollars a video (PER_VIDEO).
PRICES = {
    "lobstr": (0.0005, "Team $500 a month for 1,000,000 credits, 1 credit a call", "https://www.lobstr.io/pricing"),
    "google": (None, "No paid plan: a free quota of 10,000 units a day, 100 units a search call; more quota through "
                     "Google's quota audit, free", "https://developers.google.com/youtube/v3/determine_quota_cost"),
    "apify": (None, "Business: $0.0024 a video (streamers/youtube-scraper, pay per video, no run fee)",
              "https://apify.com/streamers/youtube-scraper"),
    "serpapi": (106050 / 54_000_000, "Cloud 54M $106,050 a month for 54,000,000 searches, 1 search a call",
                "https://serpapi.com/pricing"),
    "searchapi": (0.001, "Octo 5M $5,000 a month for 5,000,000 searches, 1 search a call", "https://www.searchapi.io/pricing"),
    "supadata": (897 / 1_000_000, "Supa $897 a month billed monthly for 1,000,000 credits, 1 credit a search page",
                 "https://supadata.ai/pricing"),
    "transcriptapi": (0.0025, "Monthly $5 a month for 1,000 credits, then top-ups at $2.50 per 1,000 credits, "
                              "1 credit a search page", "https://transcriptapi.com/pricing"),
}
PER_VIDEO = {"apify": 0.0024}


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
        secs, counts, shorts = [], [], []
        for s in searches:
            path = common.RAW / v / "search" / f"{s['id']}.json"
            if not path.exists():
                continue
            raw = json.loads(path.read_text())
            if common.void(raw):
                continue
            n, sh = len(set(parse.ids(v, raw))), parse.shorts(v, raw)
            calls.append({"vendor": v, "search": s["id"], "at": raw.get("at"), "status": raw.get("status"),
                          "seconds": raw.get("seconds"), "videos": n, "shorts_beside": sh})
            secs.append(raw.get("seconds") or 0)
            counts.append(n)
            shorts.append(sh)
        if not counts:
            continue
        price, plan, url = PRICES[v]
        per_call = float(statistics.mean(counts))
        if v in PER_VIDEO:
            usd = 1000 * PER_VIDEO[v]
        else:
            usd = 1000 * price / per_call if price is not None and per_call else None
        d = depth.get(v) or {}
        out[v] = {
            "calls": len(counts),
            "availability": round(100 * sum(c > 0 for c in counts) / len(counts), 1),
            "records_per_call": round(per_call, 1),
            "p50_s": round(statistics.median(secs), 3), "p95_s": q(secs, 0.95),
            "usd_per_1000_records": round(usd, 4) if usd is not None else None,
            "price_basis": plan, "price_source": url,
            "depth_records": d.get("mean_videos"), "depth_calls": d.get("mean_calls"),
            "_shorts_beside_per_call": round(statistics.mean(shorts), 1),
        }
    res = {"operation": "youtube/videos/search", "ran": common.inputs()["date"], "searches": len(searches), "unit": UNIT,
           "depth_searches": DEPTH_SEARCHES, "vendors": out}
    return res, calls


def md(res):
    vs = res["vendors"]
    order = sorted(vs, key=lambda v: (-(vs[v]["availability"] or 0), vs[v]["p50_s"] or 999))
    lines = [f"# {res['operation']}: {res['searches']} searches, {len(vs)} APIs ({res['ran']})", "",
             "| API | Calls | Returned videos | Videos a call | p50 | p95 | $ per 1,000 videos | Depth: videos (calls) |",
             "|---|---|---|---|---|---|---|---|"]
    for v in order:
        m = vs[v]
        usd = m["usd_per_1000_records"] if m["usd_per_1000_records"] is not None else "no paid plan"
        depth = f"{m['depth_records']} ({m['depth_calls']})" if m["depth_records"] is not None else "not measured"
        lines.append(f"| {v} | {m['calls']} | {m['availability']}% | {m['records_per_call']} | {m['p50_s']} s | "
                     f"{m['p95_s']} s | {usd} | {depth} |")
    lines += ["", "Videos: the search's video results, each API's main list, distinct by id. Beside them, a call of "
              "SerpApi, SearchApi or lobstr.io also returns the page's Shorts shelves (shorts a call, mean: " +
              ", ".join(f"{v} {vs[v]['_shorts_beside_per_call']}" for v in order if vs[v]["_shorts_beside_per_call"]) +
              "), not counted.", "",
              "Depth: " + ", ".join(f'"{x}"' for x in res["depth_searches"]) + ", paged until the API stops or 10 "
              "pages. Apify's depth not measured: our free Apify credit ran out.", "", "## Prices used (read 2026-12-28)", ""]
    lines += [f"- {v}: {vs[v]['price_basis']} ({vs[v]['price_source']})" for v in order]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    res, calls = run()
    out = common.ROOT / "results"
    summary = md(res)
    for m in res["vendors"].values():
        m.pop("_shorts_beside_per_call")
    (out / "measures.json").write_text(json.dumps(res, indent=1) + "\n")
    (out / "calls.ndjson").write_text("".join(json.dumps(c) + "\n" for c in calls))
    (out / "summary.md").write_text(summary)
    print(summary)
