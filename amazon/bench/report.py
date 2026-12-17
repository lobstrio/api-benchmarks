"""Reads raw/ and results/calls.jsonl, writes results/summary.json and prints the tables of the README.
    python3 bench/report.py
Prices: the list price of each API's entry paid plan, read on 17 December 2026, applied to the calls that answered
(a failed call is counted as free); where an answer states its own cost (DataForSEO, lobstr.io), that cost."""
import json, pathlib, sys
from common import ROOT
from parse import search_rows, offers
from facts import FACTS, FACTS_DE, facts, facts_de

RAW = ROOT / "raw"
NAMES = {"lobstr": "lobstr.io", "rainforest": "Rainforest API", "scraperapi": "ScraperAPI", "scrapingdog": "Scrapingdog",
         "serpapi": "SerpApi", "scrapingbee": "ScrapingBee", "oxylabs": "Oxylabs", "dataforseo": "DataForSEO",
         "brightdata": "Bright Data", "apify": "Apify (junglee/amazon-crawler)", "rapidapi": "RapidAPI (Real-Time Amazon Data)"}


def _rows(a):
    j = a.get("json")
    return j if isinstance(j, list) else []


def _lobstr(job, a):
    return 0.002 * ((a.get("json") or {}).get("cost") or {}).get("credits", 0)


def _dfs(job, a):
    return ((a.get("json") or {}).get("tasks") or [{}])[0].get("cost") or 0


PRICE = {
    "lobstr": ("Starter, $20 a month for 10,000 credits; 3 credits a search page or a product, 1 a page of offers", _lobstr),
    "rainforest": ("Hobbyist, $23 a month (billed yearly) for 500 credits; 1 credit a call", lambda job, a: 23 / 500),
    "scraperapi": ("Hobby, $49 a month for 100,000 credits; 5 credits an Amazon call", lambda job, a: 5 * 49 / 100_000),
    "scrapingdog": ("Lite, $40 a month for 200,000 credits; 1 credit an Amazon call", lambda job, a: 40 / 200_000),
    "serpapi": ("Starter, $25 a month for 1,000 searches; 1 search a call", lambda job, a: 25 / 1_000),
    "scrapingbee": ("Hobby, $19 a month for 100,000 credits; 5 credits a light Amazon call", lambda job, a: 5 * 19 / 100_000),
    "oxylabs": ("$0.50 per 1,000 Amazon results (pages), its lowest volume", lambda job, a: 0.0005),
    "dataforseo": ("Pay as you go, live mode: the cost each answer states", _dfs),
    "brightdata": ("Pay as you go, $1.50 per 1,000 records", lambda job, a: 0.0015 * len([x for x in _rows(a) if not x.get("error")])),
    "apify": ("Starter, $0.004 a result", lambda job, a: 0.004 * len(_rows(a))),
    "rapidapi": ("Pro, $25 a month for 10,000 requests", lambda job, a: 25 / 10_000),
}


def calls(api, job):
    d = RAW / api / job
    return [json.loads(f.read_text()) for f in sorted(d.glob("call-*.json"))] if d.exists() else []


def ok(a):
    return a.get("status") in (200, 201)


def cost(api, job, answers):
    return round(sum(PRICE[api][1](job, a) for a in answers if ok(a)), 6)


def seconds(answers):
    return round(sum(a.get("seconds") or 0 for a in answers), 1)


def main():
    out = {}
    for api in NAMES:
        r = {}
        # A product, amazon.com and amazon.de.
        for job in ("product", "product_de"):
            a = (calls(api, job) or [{}])[0]
            fx, keys = (facts, FACTS) if job == "product" else (facts_de, FACTS_DE)
            f = fx(a) if ok(a) else {k: False for k in keys}
            r[job] = {"status": a.get("status"), "seconds": a.get("seconds"), "facts": f, "found": sum(f.values()),
                      "cost": cost(api, job, [a])}
        # Search: three pages.
        ans = calls(api, "search")
        org, spo, pages = [], [], []
        for a in ans:
            rows = search_rows(api, a) if ok(a) else []
            o, s = [x for x, sp in rows if not sp], [x for x, sp in rows if sp]
            pages.append([len(o), len(s)])
            org += [x for x in o if x not in org]
            spo += [x for x in s if x not in spo]
        c = cost(api, "search", ans)
        r["search"] = {"calls": len(ans), "pages": pages, "organic": len(org), "sponsored": len(spo), "seconds": seconds(ans),
                       "cost": c, "per_1000_organic": round(1000 * c / len(org), 2) if org else None}
        # Offers: every page until none is new.
        ans, total, seen = calls(api, "offers"), 0, set()
        used = []
        for a in ans:
            got = tuple(offers(a)) if ok(a) else ()
            used.append(a)
            if got in seen:
                break
            seen.add(got)
            total += len(got)
        c = cost(api, "offers", used)
        r["offers"] = {"calls": len(used), "offers": total, "seconds": seconds(used), "cost": c}
        out[api] = r
    (ROOT / "results" / "summary.json").write_text(json.dumps(out, indent=1))

    print("\n### One product, amazon.com (Atomic Habits, 0735211299)\n")
    print("| API | Facts found (of %d) | Missing | Seconds | Cost |" % len(FACTS))
    print("|---|---|---|---|---|")
    for api, r in sorted(out.items(), key=lambda kv: -kv[1]["product"]["found"]):
        p = r["product"]
        miss = ", ".join(k for k, v in p["facts"].items() if not v) or "none"
        print(f"| {NAMES[api]} | {p['found']} | {miss} | {p['seconds']} | ${p['cost']:.4f} |")
    print("\n### The same product, amazon.de\n")
    print("| API | Facts found: title, price in euros, rating, ratings count (of %d) | Seconds | Cost |" % len(FACTS_DE))
    print("|---|---|---|---|")
    for api, r in out.items():
        p = r["product_de"]
        print(f"| {NAMES[api]} | {p['found']} | {p['seconds']} | ${p['cost']:.4f} |")
    print("\n### Search, \"wireless earbuds\", 3 pages\n")
    print("| API | Organic per page | Sponsored per page | Organic, 3 pages | Calls | Seconds | Cost | Per 1,000 organic |")
    print("|---|---|---|---|---|---|---|---|")
    for api, r in sorted(out.items(), key=lambda kv: (kv[1]["search"]["per_1000_organic"] or 1e9)):
        s = r["search"]
        print(f"| {NAMES[api]} | {' / '.join(str(p[0]) for p in s['pages'])} | {' / '.join(str(p[1]) for p in s['pages'])} | "
              f"{s['organic']} | {s['calls']} | {s['seconds']} | ${s['cost']:.4f} | ${s['per_1000_organic']:.2f} |")
    print("\n### Every offer of Atomic Habits on amazon.com\n")
    print("| API | Offers | Calls | Seconds | Cost |")
    print("|---|---|---|---|---|")
    for api, r in sorted(out.items(), key=lambda kv: -kv[1]["offers"]["offers"]):
        o = r["offers"]
        print(f"| {NAMES[api]} | {o['offers']} | {o['calls']} | {o['seconds']} | ${o['cost']:.4f} |")


if __name__ == "__main__":
    sys.exit(main())
