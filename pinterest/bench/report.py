"""Writes results/summary.md from the test's own files: results/calls.jsonl (every call), results/get.json
(bench/parse_get.py), results/images.json (bench/images.py) and the raw Less AI answers."""
import json
from collections import defaultdict
from common import ROOT, RAW, pins as pins_of

calls = [json.loads(l) for l in open(ROOT / "results" / "calls.jsonl")]
get = json.loads((ROOT / "results" / "get.json").read_text())
images = json.loads((ROOT / "results" / "images.json").read_text())
NAMES = {"lobstr": "lobstr.io", "apify": "Apify, epctex", "apify_sf": "Apify, silentflow", "brightdata": "Bright Data",
         "scrapecreators": "ScrapeCreators", "sociavault": "SociaVault", "searchapi": "SearchApi", "serpapi": "SerpApi",
         "captapi": "CaptAPI", "rapidapi": "RapidAPI, Pinterest Scraper"}
# Entry plan prices, read on 13/12/2026 (research/vendors.md): dollars a page (search) and a pin (read whole).
PAGE = {"lobstr": 0.002, "scrapecreators": 0.00188, "sociavault": 0.00483, "searchapi": 0.004, "serpapi": 0.025,
        "captapi": 0.009, "rapidapi": 0.001998}
PIN = {"lobstr": 0.002, "apify": 0.00307, "apify_sf": 0.0019, "brightdata": 0.0015, "scrapecreators": 0.00188,
       "sociavault": 0.00483, "captapi": 0.0045, "rapidapi": 0.001998}
PER_PIN_SEARCH = {"apify": 0.0001, "apify_sf": 0.0019}  # actors bill pins, not pages (epctex: summaries)


def med(xs):
    xs = sorted(xs); return xs[len(xs) // 2] if xs else None


out = ["# Pinterest APIs: results (13 December 2026)", "",
       "Search: \"living room ideas\", signed out, United States. Read whole: the 20 first pins of that search that have a number.", ""]
out += ["## Search, first page", "", "| API | status | pins | seconds |", "|---|---|---|---|"]
for c in calls:
    if c["job"] == "search" and c["target"] == "query":
        out.append(f"| {NAMES[c['api']]} | {c['status']} | {c['items']} | {c['seconds']} |")
out += ["", "## Three pages in a row", "", "| API | page 1 | page 2 | page 3 | pins | $ per 1,000 pins searched |", "|---|---|---|---|---|---|"]
pages = defaultdict(dict)
for c in calls:
    if c["job"] == "pages":
        pages[c["api"]][c["target"]] = c["items"] if c["status"] == 200 else (c["error"] or c["status"])
for api, p in pages.items():
    n = [p.get(f"page-{i}") for i in (1, 2, 3)]
    total = sum(x for x in n if isinstance(x, int))
    per = total / sum(isinstance(x, int) for x in n)
    cost = 1000 / per * PAGE[api]
    out.append(f"| {NAMES[api]} | {' | '.join(str(x) for x in n)} | {total} | {cost:.2f} |")
for api, c in PER_PIN_SEARCH.items():
    out.append(f"| {NAMES[api]} | (a number of pins, not pages) | | | | {1000 * c:.2f} |")
out += ["", "## A pin, whole (20 pins)", "",
        "| API | the pin | saves | comments | source page (of 6 with one) | AI mark | image that opens | at the largest size | median s | $ per 1,000 |",
        "|---|---|---|---|---|---|---|---|---|---|"]
# The largest size of each pin's image: the widest file any API gave that opens.
widest = {n: max((images[a][n].get("width") or 0) for a in images if images[a][n].get("status") == 200) for n in next(iter(images.values()))}
for api, rows in get.items():
    ok = [r for r in rows.values() if r and r["same_pin"]]
    im = [r for r in images[api].values() if r.get("status") == 200 and r.get("width")]
    sec = med([r["seconds"] for r in rows.values() if r])
    out.append(f"| {NAMES[api]} | {len(ok)} | {sum(r['saves'] is not None for r in ok)} | {sum(r['comments'] is not None for r in ok)} | "
               f"{sum(bool(r['link']) for r in ok)} | {sum(r['ai_mark'] is not None for r in ok)} | {len(im)} | "
               f"{sum(1 for n, r in images[api].items() if r.get('status') == 200 and r.get('width') == widest[n])} | {sec} | {1000 * PIN[api]:.2f} |")
out += ["", "## Less AI (lobstr.io, three pages)", "", "| | pins | marked AI by Pinterest |", "|---|---|---|"]
for name, folder in (("plain search", "pages"), ("Less AI", "less_ai")):
    rs = [r for i in (1, 2, 3) for r in json.loads((RAW / "lobstr" / folder / f"page-{i}.json").read_text())["json"]["results"]]
    out.append(f"| {name} | {len(rs)} | {sum(r.get('digital_source_type') is not None for r in rs)} |")
(ROOT / "results" / "summary.md").write_text("\n".join(out) + "\n")
print("\n".join(out))
