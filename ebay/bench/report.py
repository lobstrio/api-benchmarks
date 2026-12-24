"""Reads raw/ and results/calls.jsonl, prints the tables of the README and writes results/summary.json:
    python3 bench/report.py
Prices: the list price of each API's entry paid plan, read on 23 December 2026 (PRICE below), applied to what each
call was billed (its credits, searches, requests, records or events). A failed call is counted as free. "Per 1,000
searches" is job A_com's call times 1,000."""
import json
from datetime import date, timedelta
from common import ROOT, RAW, INPUTS
import parse

RUN_DAY = date(2026, 12, 23)
SINCE = RUN_DAY - timedelta(days=INPUTS["sold_within_days"])
# Dollars a credit, search, request, record or result on the entry paid plan.
PRICE = {
    "lobstr": 20 / 10_000,         # Starter, $20 a month for 10,000 credits; each answer's cost.credits
    "serpapi": 25 / 1_000,         # Starter, $25 a month for 1,000 searches; 1 search a call
    "searchapi": 40 / 10_000,      # Developer, $40 a month for 10,000 searches; 1 search a call
    "scraperapi": 49 / 100_000,    # Hobby, $49 a month for 100,000 credits; 5 credits an eBay call
    "brightdata": 1.5 / 1_000,     # pay as you go, $1.50 per 1,000 records; each record billed
    "reefapi": 15 / 10_000,        # Pro, $15 a month for 10,000 credits; 1 to 3 credits a call (each answer's meta)
    "oxylabs": 1.0 / 1_000,        # Web Scraper API, "other targets" from $1.00 per 1,000 results (Starter $15 a month)
    "scrapingdog": 40 / 200_000,   # Lite, $40 a month for 200,000 credits; 5 credits an eBay call
}
UNITS = {"scraperapi": 5, "scrapingdog": 5}
# Answers whose rows do not keep eBay's order (each listing's page read, rows written as they come), or HTML.
UNORDERED = {"brightdata", "apify_memo23", "oxylabs"}
# Apify pay per event, the Starter plan's (BRONZE) price of each event.
EVENTS = {
    "apify_caffein": {"apify-default-dataset-item": 0.0035, "apify-actor-start": 0.00005},
    "apify_memo23": {"detail-item": 0.005, "fast-item": 0.003, "review": 0.0005, "sold-summary": 0.02,
                     "apify-actor-start": 0.02},
}
NAME = {"lobstr": "lobstr.io", "serpapi": "SerpApi", "searchapi": "SearchApi", "scraperapi": "ScraperAPI",
        "brightdata": "Bright Data", "apify_caffein": "Apify (caffein.dev sold listings)",
        "apify_memo23": "Apify (memo23 search scraper)", "reefapi": "ReefAPI",
        "scrapingdog": "Scrapingdog"}
PLANS = {
    "lobstr": ("1 credit a search (20 for sold listings), a seller or a feedback page, 2 a listing",
               "Starter, $20 a month for 10,000 credits"),
    "serpapi": ("1 search a call", "Starter, $25 a month for 1,000 searches"),
    "searchapi": ("1 search a call", "Developer, $40 a month for 10,000 searches"),
    "scraperapi": ("5 credits an eBay call", "Hobby, $49 a month for 100,000 credits"),
    "brightdata": ("1 record", "pay as you go, $1.50 per 1,000 records"),
    "apify_caffein": ("1 result row ($0.0035)", "Apify Starter, $19 a month (BRONZE price)"),
    "apify_memo23": ("a row by kind: detail $0.005, fast or sold $0.003, feedback $0.0005; $0.02 a run",
                     "Apify Starter, $19 a month"),
    "reefapi": ("1 credit a search, 2 a listing, 3 a seller", "Pro, $15 a month for 10,000 credits"),
    "oxylabs": ("1 result (page)", "Web Scraper API, from $1.00 per 1,000 results (Starter $15 a month)"),
    "scrapingdog": ("5 credits an eBay call", "Lite, $40 a month for 200,000 credits"),
}


def calls():
    rows = [json.loads(l) for l in (ROOT / "results" / "calls.jsonl").read_text().splitlines() if l.strip()]
    out = {}
    for r in rows:
        out.setdefault((r["api"], r["job"], r["step"]), []).append(r)
    return out


def answers(api, job, step):
    return sorted((RAW / api / job).glob(f"{step}-*.json"), key=lambda p: p.name)


def last(api, job, step):
    ps = answers(api, job, step)
    return json.loads(ps[-1].read_text()) if ps else None


def good(a):
    from run import ok
    return a is not None and ok(None, a)


def _charges():
    p = ROOT / "results" / "apify_charges.json"
    return json.loads(p.read_text()) if p.exists() else {}


def billed(api, job, key, a):
    """What a call that answered was billed, in the API's unit, and its cost in dollars."""
    if not good(a):
        return 0, 0.0
    j = a["json"]
    if api == "lobstr":
        n = (j.get("cost") or {}).get("credits", 0)
        return n, n * PRICE[api]
    if api == "reefapi":
        n = (j.get("meta") or {}).get("charged_credits", 0)
        return n, n * PRICE[api]
    if api == "brightdata":
        n = len([r for r in j if isinstance(r, dict) and not r.get("error")])
        return n, n * PRICE[api]
    if api in EVENTS:
        rid = (a.get("run") or {}).get("id")
        ch = [v for k, v in _charges().items() if k.startswith(f"{api}/{job}/{key}-")]
        ev = (ch[-1] if ch else {}).get("chargedEventCounts") or (a.get("run") or {}).get("chargedEventCounts") or {}
        return ev, sum(EVENTS[api].get(k, 0) * v for k, v in ev.items())
    n = UNITS.get(api, 1)
    return n, n * PRICE[api]


def mark(C, api, job, step):
    """Not offered, or the failed attempts' statuses."""
    rows = C.get((api, job, step), [])
    if rows and not rows[-1].get("attempt"):
        return rows[-1]["status"]
    tries = [r for r in rows if r.get("attempt")]
    return "failed (" + ", ".join(str(r["status"]) for r in tries) + ")" if tries else "not run"


def secs(C, api, job, step):
    return ", ".join(f"{r['seconds']:.1f}" for r in C.get((api, job, step), []) if r.get("seconds") is not None)


def money(x):
    if x >= 1:
        return f"${x:.2f}"
    s = f"{x:.5f}".rstrip("0")
    return "$" + (s if len(s.split(".")[1]) >= 4 else f"{x:.4f}")


def table_search(job, C, S):
    print("| API | Listings | Flagged sponsored | First listing's price | Seconds | Cost of the call | Per 1,000 searches |")
    print("|---|---|---|---|---|---|---|")
    for api in NAME:
        a = last(api, job, "search")
        if not good(a):
            print(f"| {NAME[api]} | {mark(C, api, job, 'search')} | | | {secs(C, api, job, 'search')} | | |")
            S[api][job] = {"result": mark(C, api, job, "search")}
            continue
        rows = parse.search_rows(api, a["json"])
        n, k = billed(api, job, "search", a)
        first = rows[0] if rows and api not in UNORDERED else {}
        price = f"{first.get('price')} {first.get('currency') or ''}".strip() if first.get("price") is not None else \
            ("HTML only" if api == "oxylabs" else "not in eBay's order" if api in UNORDERED else "none")
        flagged = sum(1 for r in rows if r["sponsored"]) if any(r["sponsored"] is not None for r in rows) else "no flag"
        listings = f"{len(rows)} (links in HTML)" if api == "oxylabs" else len(rows)
        print(f"| {NAME[api]} | {listings} | {flagged} | {price} | {a['seconds']:.1f} | {money(k)} | ${k * 1000:.2f} |")
        S[api][job] = {"listings": len(rows), "sponsored": flagged, "first_price": first.get("price"),
                       "first_currency": first.get("currency"), "seconds": a["seconds"], "billed": n, "cost": k,
                       "per_1000_searches": k * 1000, "attempts": len(answers(api, job, "search"))}


def table_listing(C, S):
    print("| API | Title | Price | Condition | Seller | Item specifics | Description | Images | Shipping | Seconds | Cost |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for api in NAME:
        a = last(api, "B", "listing")
        if not good(a):
            print(f"| {NAME[api]} | {mark(C, api, 'B', 'listing')} | | | | | | | | {secs(C, api, 'B', 'listing')} | |")
            S[api]["B"] = {"result": mark(C, api, "B", "listing")}
            continue
        f = parse.listing(api, a["json"])
        n, k = billed(api, "B", "listing", a)
        yn = lambda v: "yes" if v not in (None, "", [], {}) else "no"
        spec = f.get("specifics")
        if api == "searchapi":
            spec = f"0 ({f.get('catalog_specifics')} catalog details)"
        desc = f.get("description") or "no"
        if desc in ("text", "HTML"):
            desc = f"{desc}, {f['description_length']} characters"
        if api == "oxylabs":
            print(f"| {NAME[api]} | raw HTML ({f['html_bytes'] // 1000} KB), no parsed field | | | | | | | | "
                  f"{a['seconds']:.1f} | {money(k)} |")
        else:
            print(f"| {NAME[api]} | {yn(f.get('title'))} | {f.get('price')} {f.get('currency') or ''} | {f.get('condition') and str(f.get('condition'))[:30]} | "
                  f"{f.get('seller') or 'none'} | {spec if spec is not None else 'none'} | {desc} | {f.get('images')} | "
                  f"{f.get('shipping')} | {a['seconds']:.1f} | {money(k)} |")
        S[api]["B"] = {**{k2: v for k2, v in f.items() if k2 != "title"}, "title": yn(f.get("title")), "seconds": a["seconds"],
                       "billed": n, "cost": k}


def table_profile(C, S):
    print("| API | Feedback score | Positive % | Items sold | Member since | Location | Seconds | Cost |")
    print("|---|---|---|---|---|---|---|---|")
    for api in NAME:
        a = last(api, "C", "profile")
        if not good(a):
            print(f"| {NAME[api]} | {mark(C, api, 'C', 'profile')} | | | | | {secs(C, api, 'C', 'profile')} | |")
            S[api]["C_profile"] = {"result": mark(C, api, "C", "profile")}
            continue
        p = parse.profile(api, a["json"])
        n, k = billed(api, "C", "profile", a)
        print(f"| {NAME[api]} | {p.get('feedback_score')} | {p.get('positive_pct')} | {p.get('items_sold')} | "
              f"{p.get('member_since')} | {p.get('location')} | {a['seconds']:.1f} | {money(k)} |")
        S[api]["C_profile"] = {**p, "seconds": a["seconds"], "billed": n, "cost": k}


def table_feedback(C, S):
    print("| API | Feedback entries, first page | Total stated | Seconds | Cost | Whole crawl: calls | Entries (distinct) "
          "| Seconds | Cost |")
    print("|---|---|---|---|---|---|---|---|---|")
    for api in NAME:
        a = last(api, "C", "feedback")
        row = S[api].setdefault("C_feedback", {})
        if not good(a):
            print(f"| {NAME[api]} | {mark(C, api, 'C', 'feedback')} | | {secs(C, api, 'C', 'feedback')} | | | | | |")
            row["result"] = mark(C, api, "C", "feedback")
            continue
        es, total = parse.feedback(api, a["json"])
        n, k = billed(api, "C", "feedback", a)
        row.update({"entries": len(es), "total": total, "seconds": a["seconds"], "cost": k})
        # The whole crawl: every page (lobstr.io) or one run without a cap (Apify).
        keys = [p.stem.rsplit("-", 1)[0] for p in sorted((RAW / api / "C_all").glob("*.json"))]
        keys = sorted(set(keys))
        crawl = ""
        if keys:
            ids, n_calls, s_all, k_all = set(), 0, 0.0, 0.0
            for key in keys:
                b = last(api, "C_all", key)
                if good(b):
                    n_calls += 1
                    s_all += b["seconds"]
                    k_all += billed(api, "C_all", key, b)[1]
                    for e in parse.feedback(api, b["json"])[0]:
                        ids.add(e.get("id") or json.dumps(e, sort_keys=True))
            crawl = f"{n_calls} | {len(ids)} | {s_all:.1f} | {money(k_all)}"
            row["crawl"] = {"calls": n_calls, "entries": len(ids), "seconds": s_all, "cost": k_all}
        else:
            crawl = "not offered | | |" if mark(C, api, "C_all", "feedback_all") == "not offered" else " | | |"
        print(f"| {NAME[api]} | {len(es)} | {total} | {a['seconds']:.1f} | {money(k)} | {crawl} |")


def table_sold(C, S):
    print("| API | Sold listings | With a sale date | With a price | Newest sale | Oldest sale | Dates inside 30 days "
          "| Seconds | Cost |")
    print("|---|---|---|---|---|---|---|---|---|")
    for api in NAME:
        a = last(api, "D", "sold")
        if not good(a):
            m = mark(C, api, "D", "sold")
            err = " ".join((r.get("error") or "")[:110] for r in C.get((api, "D", "sold"), [])[-1:])
            print(f"| {NAME[api]} | {m} | | | | | | {secs(C, api, 'D', 'sold')} | |")
            S[api]["D"] = {"result": m, "error": err or None}
            continue
        rows = parse.sold_rows(api, a["json"])
        n, k = billed(api, "D", "sold", a)
        dated = [r["sold_on"] for r in rows if r.get("sold_on")]
        priced = [r for r in rows if r.get("price") is not None]
        inside = [d for d in dated if d >= SINCE.isoformat()]
        print(f"| {NAME[api]} | {len(rows)} | {len(dated)} | {len(priced)} | {max(dated) if dated else ''} | "
              f"{min(dated) if dated else ''} | {len(inside)} of {len(dated)} | {a['seconds']:.1f} | {money(k)} |")
        S[api]["D"] = {"sold": len(rows), "dated": len(dated), "priced": len(priced), "newest": max(dated) if dated else None,
                       "oldest": min(dated) if dated else None, "inside_30_days": len(inside), "seconds": a["seconds"],
                       "billed": n, "cost": k}


def sold_check(S):
    """Items found sold by two APIs: their sale date and price side by side."""
    got = {api: parse.sold_rows(api, last(api, "D", "sold")["json"]) for api in NAME if good(last(api, "D", "sold"))}
    got = {k: v for k, v in got.items() if any(r.get("sold_on") for r in v)}
    out = []
    apis = list(got)
    for i, x in enumerate(apis):
        for y in apis[i + 1:]:
            by = {r["id"]: r for r in got[y] if r.get("id")}
            for r in got[x]:
                s = by.get(r.get("id"))
                if s:
                    out.append({"id": r["id"], x: [r.get("sold_on"), r.get("price")], y: [s.get("sold_on"), s.get("price")],
                                "same_date": r.get("sold_on") == s.get("sold_on"), "same_price": r.get("price") == s.get("price")})
    pairs = {}
    for o in out:
        k = " and ".join(a for a in o if a in NAME)
        p = pairs.setdefault(k, {"items": 0, "same_date": 0, "same_price": 0, "differ": []})
        p["items"] += 1
        p["same_date"] += o["same_date"]
        p["same_price"] += o["same_price"]
        if not (o["same_date"] and o["same_price"]):
            p["differ"].append(o)
    print("\n| Two APIs | Sold items both found | Same sale date | Same price |\n|---|---|---|---|")
    for k, p in pairs.items():
        print(f"| {' and '.join(NAME[a] for a in k.split(' and '))} | {p['items']} | {p['same_date']} | {p['same_price']} |")
    for k, p in pairs.items():
        for o in p["differ"]:
            print("  differ:", json.dumps(o))
    S["sold_check"] = {"pairs": pairs, "items": out}


def main():
    C = calls()
    S = {api: {} for api in NAME}
    for job, title in (("A_com", "A. Search \"lego 75192\", first page, ebay.com"),
                       ("A_de", "A. Search \"lego 75192\", first page, ebay.de")):
        print(f"\n### {title}\n")
        table_search(job, C, S)
    print("\n### B. One listing\n")
    table_listing(C, S)
    print("\n### C. Seller omaha-bricks: profile\n")
    table_profile(C, S)
    print("\n### C. Seller omaha-bricks: feedback\n")
    table_feedback(C, S)
    print("\n### D. Sold listings\n")
    table_sold(C, S)
    sold_check(S)
    print("\n### Price\n")
    print("| API | Billed | Entry paid plan | Per 1,000 searches (A_com) |\n|---|---|---|---|")
    total = 0.0
    for api in NAME:
        a = S[api].get("A_com") or {}
        per = f"${a['per_1000_searches']:.2f}" if "per_1000_searches" in a else "not offered"
        print(f"| {NAME[api]} | {PLANS[api][0]} | {PLANS[api][1]} | {per} |")
        S[api]["price"] = {"billed": PLANS[api][0], "plan": PLANS[api][1], "per_1000_searches": a.get("per_1000_searches")}
    for api in NAME:
        for job in ("A_com", "A_de", "B", "C", "C_all", "D"):
            for p in (RAW / api / job).glob("*.json") if (RAW / api / job).exists() else []:
                key = p.stem.rsplit("-", 1)[0]
                if p == answers(api, job, key)[-1]:
                    total += billed(api, job, key, json.loads(p.read_text()))[1]
    print(f"\nTotal of the run at list prices: ${total:.2f}")
    S["total_list_price_usd"] = round(total, 4)
    at = [r["at"] for rs in C.values() for r in rs if r.get("attempt")]
    S["run"] = {"first_call": min(at), "last_call": max(at), "query": INPUTS["query"], "seller": INPUTS["seller"],
                "listing": INPUTS["listing"], "sold_since": SINCE.isoformat()}
    (ROOT / "results" / "summary.json").write_text(json.dumps(S, indent=1, default=str))


if __name__ == "__main__":
    main()
