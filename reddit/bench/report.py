"""The results, from the last run of each API and job (results/calls.jsonl, the answers in raw/): what came back,
in how many calls and how long, and what it cost at each API's list price (its entry paid plan, read on 16 December
2026). Writes results/summary.json and prints a table.
    python3 bench/report.py"""
import json, glob
from common import ROOT
from parse import items

# What one call costs, in dollars, at the entry paid plan's list price (16/12/2026). A function of the answer where
# the bill depends on it.
PRICE = {
    "lobstr": ("Starter, $20 a month for 10,000 credits; 1 credit a call", lambda job, a: 20 / 10_000),
    "apify_trudax": ("Starter, $0.00153 a result (platform usage on top)", lambda job, a: 0.00153 * _n(a)),
    "apify_automation": ("Starter, $0.001 a post, $0.00065 a comment, $0.003 a run",
                         lambda job, a: 0.003 + sum(0.00065 if x.get("type") == "comment" else 0.001 for x in _rows(a))),
    "brightdata": ("Pay as you go, $1.50 per 1,000 records", lambda job, a: 0.0015 * len([x for x in _rows(a) if not x.get("error")])),
    "scrapecreators": ("Freelance, $47 for 25,000 credits; 1 credit a call", lambda job, a: 47 / 25_000),
    "sociavault": ("Starter Pack, $29 for 6,000 credits; 1 credit a call", lambda job, a: 29 / 6_000),
    "searchapi": ("Developer, $40 a month for 10,000 searches", lambda job, a: 40 / 10_000),
    "captapi": ("Basic, $9 a month for 2,000 credits; 2 credits a call", lambda job, a: 2 * 9 / 2_000),
    "redditapis": ("Pay as you go, $0.0015 a read; a thread's rest $0.02",
                   lambda job, a: 0.02 if a.get("expanded") else 0.0015),
    "apidirect": ("Pay per request, $0.003 a page returned", lambda job, a: 0.003 * _pages(job, a)),
    "rapidapi": ("reddit3 Pro, $14.95 a month for 10,000 requests", lambda job, a: 14.95 / 10_000),
}
NAMES = {"lobstr": "lobstr.io", "apify_trudax": "Apify (trudax, Reddit Scraper Lite)",
         "apify_automation": "Apify (automation-lab, Reddit Scraper)", "brightdata": "Bright Data",
         "scrapecreators": "ScrapeCreators", "sociavault": "SociaVault", "searchapi": "SearchApi", "captapi": "CaptAPI",
         "redditapis": "redditapis.com", "apidirect": "apidirect.io", "rapidapi": "RapidAPI (reddit3)"}


def _rows(a):
    j = a.get("json")
    return [x for x in j if isinstance(x, dict)] if isinstance(j, list) else []


def _n(a):
    return len(_rows(a))


def _pages(job, a):
    j = a.get("json") if isinstance(a.get("json"), dict) else {}
    return j.get("pages") or 1 if job != "search" else 1


def last_runs():
    """(api, job) -> the number of calls of its last run."""
    rows = [json.loads(l) for l in open(ROOT / "results" / "calls.jsonl")]
    last = {}
    for r in rows:
        if r["call"] == 1:
            last[(r["api"], r["job"])] = 0
        last[(r["api"], r["job"])] = r["call"]
    return last


def measure(api, job, calls):
    seen, secs, cost, ok, statuses = set(), 0.0, 0.0, 0, {}
    for n in range(1, calls + 1):
        a = json.loads((ROOT / "raw" / api / job / f"call-{n:02d}.json").read_text())
        statuses[a["status"]] = statuses.get(a["status"], 0) + 1
        secs += a["seconds"]
        if a["status"] in (200, 201):
            ok += 1
            seen |= set(items(api, job, a))
            cost += PRICE[api][1](job, a)
    return {"calls": calls, "ok": ok, "statuses": statuses, "distinct": len(seen), "seconds": round(secs, 1),
            "cost": round(cost, 5), "per_1000": round(cost / len(seen) * 1000, 3) if seen else None}


def main():
    out = {}
    for (api, job), calls in sorted(last_runs().items()):
        out.setdefault(api, {"name": NAMES[api], "price": PRICE[api][0]})[job] = measure(api, job, calls)
    (ROOT / "results" / "summary.json").write_text(json.dumps(out, indent=1))
    for job in ("search", "comments", "subreddit"):
        print(f"\n{job}")
        for api, r in sorted(out.items(), key=lambda kv: -(kv[1].get(job) or {}).get("distinct", 0)):
            m = r.get(job)
            if m:
                print(f"  {r['name'][:38]:38} {m['distinct']:4} in {m['calls']:2} calls {m['seconds']:6.1f}s "
                      f"${m['cost']:.4f}  per 1,000: {m['per_1000']}  {m['statuses']}")


if __name__ == "__main__":
    main()
