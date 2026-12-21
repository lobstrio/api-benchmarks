"""Reads raw/ and results/calls.jsonl, prints the three tables of the README and writes results/summary.json:
    python3 bench/report.py
Prices: the list price of each API's entry paid plan, read on 21 December 2026 (PRICE below), applied to what each
call was billed (its credits, searches, requests, records or events). A failed call is counted as free. "Per 1,000
searches" is a one-way search's first call times 1,000."""
import json
from common import ROOT, RAW
import parse

# Dollars a credit, search, request, record or event on the entry paid plan.
PRICE = {
    "lobstr": 0.002,              # Starter: $0.002 a credit; 2 credits a call (the answer states its cost.credits)
    "serpapi": 25 / 1000,         # Starter, $25 a month for 1,000 searches; 1 search a call
    "searchapi": 40 / 10_000,     # Developer, $40 a month for 10,000 searches; 1 search a call
    "scrapingdog": 40 / 200_000,  # Lite, $40 a month for 200,000 credits; 5 credits a Google Flights call
    "hasdata": 59 / 200_000,      # Startup, $59 a month billed monthly for 200,000 credits; 15 credits a call
    "brightdata": 1.5 / 1000,     # pay as you go, $1.50 per 1,000 records; each record billed
    "rapidapi": 12.99 / 40_000,   # DataCrawler google-flights2 PRO, $12.99 a month for 40,000 requests
    "apify": 0.0009,              # lergassy/google-flights-scraper, Starter (BRONZE) price of its "flight" event, a row
    "fast_flights": 0.0,          # open source, from one's own IP, no proxy
}
UNITS = {"scrapingdog": 5, "hasdata": 15}  # credits a call
NAME = {"lobstr": "lobstr.io", "serpapi": "SerpApi", "searchapi": "SearchApi", "scrapingdog": "Scrapingdog",
        "hasdata": "HasData", "brightdata": "Bright Data", "rapidapi": "RapidAPI (DataCrawler)",
        "apify": "Apify (lergassy)", "fast_flights": "fast-flights"}
STEPS = ("search", "returns", "booking")
# Each API's billed unit and entry plan, as read on 21 December 2026, for the price chart: a one-way search's first
# call times 1,000 at list price (Apify and Bright Data bill rows: their figure depends on how many come back).
PLANS = {
    "lobstr": ("2 credits a call", "Starter, $0.002 a credit"),
    "serpapi": ("1 search a call", "Starter, $25 a month for 1,000 searches"),
    "searchapi": ("1 search a call", "Developer, $40 a month for 10,000 searches"),
    "scrapingdog": ("5 credits a call", "Lite, $40 a month for 200,000 credits"),
    "hasdata": ("15 credits a call", "Startup, $59 a month (billed monthly) for 200,000 credits"),
    "brightdata": ("1 record", "pay as you go, $1.50 per 1,000 records"),
    "rapidapi": ("1 request a call", "PRO, $12.99 a month for 40,000 requests"),
    "apify": ("1 flight row ($0.0009)", "Apify Starter, $19 a month (BRONZE price)"),
    "fast_flights": ("free, open source", "none: one's own IP, proxies extra"),
}


def calls():
    rows = [json.loads(l) for l in (ROOT / "results" / "calls.jsonl").read_text().splitlines() if l.strip()]
    out = {}
    for r in rows:
        out.setdefault((r["api"], r["job"], r["step"]), []).append(r)
    return out


def last(api, job, step):
    """The last attempt's answer of a step, or None."""
    ps = sorted((RAW / api / job).glob(f"{step}-*.json"), key=lambda p: p.name)
    return json.loads(ps[-1].read_text()) if ps else None


def good(a):
    from run import ok
    return a is not None and ok(None, a)


def billed(api, job, step, a):
    """What a call that answered was billed, in the API's unit, and its cost in dollars. A failed call is free:
    Bright Data billed none of its error records (results/brightdata_billing.json)."""
    if not good(a):
        return 0, 0.0
    if api == "lobstr":
        n = (a["json"].get("cost") or {}).get("credits", 0)
    elif api == "brightdata":
        n = len([r for r in a["json"] if not r.get("error")])
    elif api == "apify":
        n = json.loads((ROOT / "results" / "apify_charges.json").read_text()).get(f"apify/{job}", {}).get("flight", 0)
    else:
        n = UNITS.get(api, 1)
    return n, n * PRICE[api]


def failed(C, api, job, step):
    """The attempts of a step that did not answer with data, as "failed (status, status)", or "not run"."""
    tries = [r for r in C.get((api, job, step), []) if r.get("attempt")]
    return "failed (" + ", ".join(str(r["status"]) for r in tries) + ")" if tries else "not run"


def search_table(job, C, S):
    print(f"| API | Itineraries | Cheapest | Seconds | Cost of the call | Per 1,000 searches |\n|---|---|---|---|---|---|")
    for api in NAME:
        a = last(api, job, "search")
        rows = [r for r in C.get((api, job, "search"), []) if r.get("attempt")]
        if not good(a):
            secs = ", ".join(f"{r['seconds']:.1f}" for r in rows if r.get("seconds") is not None)
            print(f"| {NAME[api]} | {failed(C, api, job, 'search')} | | {secs} | | |")
            S[api][job] = {"failed": [r["status"] for r in rows] or "not run",
                           "errors": [r.get("error") for r in C.get((api, job, "search"), [])]}
            continue
        its = parse.itineraries(api, a["json"])
        prices = [p for p in (parse.price(api, i) for i in its) if p]
        n, k = billed(api, job, "search", a)
        cheapest = min(prices) if prices else None
        print(f"| {NAME[api]} | {len(its)} | {'$%.2f' % cheapest if cheapest else 'none'} | {a['seconds']:.1f} | "
              f"${k:.4f} | ${k * 1000:.2f} |")
        S[api][job] = {"itineraries": len(its), "priced": len(prices), "cheapest": cheapest, "seconds": a["seconds"],
                       "billed": n, "cost": k, "per_1000_searches": k * 1000, "attempts": len(rows)}


def main():
    C = calls()
    S = {api: {} for api in NAME}
    print("## A. One way, JFK to LAX, 10 February 2027: the search's first call\n")
    search_table("A", C, S)
    print("\n## B. One way, JFK to LHR, 10 February 2027: the search's first call\n")
    search_table("B", C, S)
    print("\n## C. Round trip, JFK to LAX, 10 to 17 February 2027, to the booking options\n")
    print("| API | Calls | Cost | Seconds | Departing itineraries | Return flights | Booking options | Sellers |\n"
          "|---|---|---|---|---|---|---|---|")
    for api in NAME:
        a = {s: last(api, "C", s) for s in STEPS}
        marks = {s: (C.get((api, "C", s)) or [{}])[-1].get("status") for s in STEPS}
        if not good(a["search"]):
            rows = [r for r in C.get((api, "C", "search"), []) if r.get("attempt")]
            print(f"| {NAME[api]} | {failed(C, api, 'C', 'search')} | | | | | | |")
            S[api]["C"] = {"failed": [r["status"] for r in rows] or "not run",
                           "errors": [r.get("error") for r in C.get((api, "C", "search"), [])]}
            continue
        n_calls, cost, secs = 0, 0.0, 0.0
        for s in STEPS:
            if good(a[s]):
                n_calls += 1
                cost += billed(api, "C", s, a[s])[1]
                secs += a[s]["seconds"]
        dep = parse.itineraries(api, a["search"]["json"])
        if marks["returns"] == "not offered":
            ret = "not offered"
        elif marks["returns"] == "in the search's call":
            ret = len((dep[0].get("returnOptions") or [])) if dep else 0
        elif good(a["returns"]):
            ret = len(parse.itineraries(api, a["returns"]["json"]))
        else:
            ret = f"failed ({marks['returns']})"
        if marks["booking"] == "not offered":
            bk, sellers = "not offered", ""
        elif marks["booking"] == "in the search's call" or good(a["booking"]):
            opts = parse.options(api, a["search" if marks["booking"] == "in the search's call" else "booking"]["json"])
            bk = len(opts)
            air = [parse.is_airline(api, o) for o in opts]
            sellers = ("airline and agencies" if False in air else "airline only" if air and all(air) else
                       "not said" if opts else "")
        else:
            bk, sellers = f"failed ({marks['booking']})", ""
        print(f"| {NAME[api]} | {n_calls} | ${cost:.4f} | {secs:.1f} | {len(dep)} | {ret} | {bk} | {sellers} |")
        S[api]["C"] = {"calls": n_calls, "cost": cost, "seconds": secs, "departing": len(dep), "returns": ret,
                       "booking_options": bk, "sellers": sellers}
    for api in NAME:
        per_call = None if api in ("brightdata", "apify") else UNITS.get(api, 2 if api == "lobstr" else 1) * PRICE[api]
        S[api]["price"] = {"billed": PLANS[api][0], "plan": PLANS[api][1],
                           "per_1000_searches_list": None if per_call is None else round(per_call * 1000, 4)}
    S["apify"]["price"]["per_1000_searches_list"] = S["apify"].get("A", {}).get("per_1000_searches")
    (ROOT / "results" / "summary.json").write_text(json.dumps(S, indent=1))


if __name__ == "__main__":
    main()
