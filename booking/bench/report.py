"""Counts what each API returned, job by job, with the same fields for every API (parse.FIELDS), the overlap of the
page-1 stays, each API's own count of stays for the search, and the price per 1,000 hotels, per 1,000 reviews and per
hotel on each API's best public plan:
    python3 bench/report.py           # the tables, in the terminal
    python3 bench/report.py readme    # the same as Markdown, for README.md
    python3 bench/report.py json      # results/summary.json
A field counts as given when one record of the API's answer holds a value; its share of records is in summary.json.
The last attempt of a job is the one counted (a second attempt only when the first failed)."""
import itertools, json, statistics, sys
from common import ROOT, RAW, INPUTS
from parse import FIELDS, records, norm, day
from run import ok, billed, error_code, BEST, APIFY_GOLD
from vendors import ALL, NOT_OFFERED

JOBS = INPUTS["jobs"]
APIS = ["lobstr", "apify", "brightdata", "serpapi", "hasdata", "stayapi", "searchapi"]
NAMES = {"lobstr": "lobstr.io", "apify": "Apify (voyager)", "brightdata": "Bright Data", "serpapi": "SerpApi",
         "hasdata": "HasData", "stayapi": "StayAPI", "searchapi": "SearchApi"}
METHOD = {"1": "search", "2": "page2", "3": "hotel", "4": "reviews"}

# Each API's best public plan, read on 31 December 2026 (content-writer article-38 research/vendors.md).
PLAN = {
    "lobstr": "Team, $500 a month for 1,000,000 credits; 1 credit a call",
    "apify": "Business ($999 a month), the actors' GOLD prices: $0.002 a hotel, $0.001 the rooms add-on, $0.0009 a "
             "review, $0.00005 an actor start per GB (2 GB)",
    "brightdata": "Scale, $499 a month for 384,000 records; 1 record a hotel or a review",
    "serpapi": "Cloud 54M, $106,050 a month for 54,000,000 searches; 1 search a call",
    "hasdata": "$1,660 a month for 20,000,000 credits; 10 credits a request",
    "stayapi": "Scale, $450 a month (a promotion; $900 listed) for 100,000 requests; 1 credit a request",
    "searchapi": "$5,000 a month for 5,000,000 searches; 1 search a call",
}
START = 2 * APIFY_GOLD["apify-actor-start"]  # an actor run at 2 GB, the actors' default memory


def answers(api, job):
    return sorted((RAW / api / job).glob(f"{JOBS[job]['item']}-*.json"), key=lambda p: p.name)


def last_answer(api, job):
    ps = answers(api, job)
    return json.loads(ps[-1].read_text()) if ps else None


def recs(api, job):
    a = last_answer(api, job)
    return records(api, job, a["json"]) if a is not None and ok(api, a) else []


def status(api, job):
    if isinstance(getattr(ALL[api], METHOD[job]), str):
        return NOT_OFFERED
    a = last_answer(api, job)
    if a is None:
        return "not run"
    if not ok(api, a) or not recs(api, job):
        code = error_code(api, a) if not ok(api, a) else None
        st = a.get("status")
        return f"failed ({st}{', no data' if st in (200, 201) else ''}{': ' + str(code)[:80] if code else ''})"
    return "answered"


def filled(v):
    return v not in (None, "", [], {}, 0)


def given(job, rs):
    return [f for f in FIELDS[job] if any(filled(r.get(f)) for r in rs)]


def coverage(job, rs):
    return {f: round(sum(1 for r in rs if filled(r.get(f))) / len(rs), 3) if rs else 0 for f in FIELDS[job]}


def share(job, rs):
    """The share of the cells filled, records x fields."""
    return round(sum(1 for r in rs for f in FIELDS[job] if filled(r.get(f))) / (len(rs) * len(FIELDS[job])), 3) \
        if rs else None


def match_keys(r):
    """What tells one stay from another across APIs: Booking's numeric id, its page's name, its name."""
    ks = set()
    if r.get("id") not in (None, ""):
        ks.add(f"id:{r['id']}")
    if r.get("key"):
        ks.add(f"page:{r['key']}")
    if r.get("norm_name"):
        ks.add(f"name:{r['norm_name']}")
    return ks


def same(r, rs):
    k = match_keys(r)
    return any(k & match_keys(x) for x in rs)


def overlap():
    """Pairwise: how many of the stays of one API's page 1 (job 1) are on another's."""
    have = {a: recs(a, "1") for a in APIS if status(a, "1") == "answered"}
    pairs = {f"{a}/{b}": {"in_common": sum(1 for r in have[a] if same(r, have[b])), "a": len(have[a]), "b": len(have[b])}
             for a, b in itertools.combinations(have, 2)}
    # every distinct stay seen on a page 1, and on how many APIs' page 1 it is
    seen = []
    for a, rs in have.items():
        for r in rs:
            for s in seen:
                if match_keys(r) & s["keys"]:
                    s["keys"] |= match_keys(r)
                    s["apis"].add(a)
                    break
            else:
                seen.append({"keys": match_keys(r), "apis": {a}, "name": r.get("name")})
    by_n = {n: sum(1 for s in seen if len(s["apis"]) == n) for n in range(1, len(have) + 1)}
    on_all = sorted(s["name"] for s in seen if len(s["apis"]) == len(have))
    first = {a: (rs[0].get("name") if rs else None) for a, rs in have.items()}
    hotel = {a: any(r.get("key") == "us/doubletree-san-diego-del-mar" or
                    r.get("norm_name") == norm(INPUTS["hotel_name"]) for r in rs) for a, rs in have.items()}
    return {"page1": {a: len(rs) for a, rs in have.items()}, "pairs": pairs, "distinct": len(seen),
            "on_n_apis": by_n, "on_all": on_all, "first_stay": first, "job3_hotel_on_page1": hotel}


def reported_total(api):
    """The API's own count of stays for the search, when it gives one (job 1's answer)."""
    a = last_answer(api, "1")
    if a is None or not ok(api, a):
        return None
    j = a["json"]
    if api == "lobstr":
        return j.get("total")
    if api in ("serpapi", "searchapi"):
        return (j.get("search_information") or {}).get("total_results")
    if api == "hasdata":
        return (j.get("pagination") or {}).get("totalResults")
    if api == "stayapi":
        return (((j.get("search") or {}).get("data") or {}).get("pagination") or {}).get("total_results")
    if api == "brightdata":
        ts = {r.get("total_listings_found") for r in j if isinstance(r, dict) and r.get("total_listings_found")}
        return max(ts) if ts else None
    return None


def pages(api):
    """Page 2 against page 1: the stays page 2 holds that page 1 did not."""
    if status(api, "1") != "answered" or status(api, "2") != "answered":
        return None
    p1, p2 = recs(api, "1"), recs(api, "2")
    new = [r for r in p2 if not same(r, p1)]
    return {"page2_records": len(p2), "new": len(new), "repeated_from_page1": len(p2) - len(new)}


def unit_cost(api, job):
    """What the job's answer costs on the best plan (the calls that read the data; StayAPI's one-time lookups of a
    destination id or a hotel id apart, which its docs say to keep)."""
    a = last_answer(api, job)
    if a is None or status(api, job) != "answered":
        return None
    if api == "apify":
        return apify_best(a)
    if api == "brightdata":
        return round(len(records(api, job, a["json"])) * BEST["brightdata"], 6) if job != "2" else \
            round(len([r for r in a["json"] if isinstance(r, dict) and not r.get("error")]) * BEST["brightdata"], 6)
    if api == "stayapi":
        data_steps = [s for s in a.get("steps") or [] if s["step"] not in ("destinations/lookup", "hotel/url-to-id")]
        return round(len(data_steps) * BEST["stayapi"], 6)
    b = billed(api, a) or {}
    return b.get("usd_best")


def apify_charges():
    p = ROOT / "results" / "apify_charges.json"
    return json.loads(p.read_text()) if p.exists() else {}


def apify_events(a):
    """A run's charged events, as read again once it was over (apify_charges.py), else as the run answered."""
    rid = (a.get("run") or {}).get("id")
    for v in apify_charges().values():
        if isinstance(v, dict) and v.get("run") == rid:
            return v.get("chargedEventCounts") or {}
    return (a.get("run") or {}).get("chargedEventCounts") or {}


def apify_best(a):
    return round(sum(APIFY_GOLD.get(k, 0) * v for k, v in apify_events(a).items()), 6)


def price(api):
    """Per 1,000 hotels (job 1), per 1,000 reviews (job 4) and per hotel (job 3), on the best plan."""
    out = {"plan": PLAN[api]}
    n1, n4 = len(recs(api, "1")), len(recs(api, "4"))
    if api == "apify":
        out["per_1000_hotels"] = round(1000 * APIFY_GOLD["place-scraped"] + START, 4) if n1 else None
        out["per_1000_hotels_computation"] = "$0.002 a hotel x 1,000, plus one actor start (2 GB, $0.0001)"
        out["per_1000_reviews"] = round(1000 * APIFY_GOLD["review-scraped"] + START, 4) if n4 else None
        out["per_hotel"] = unit_cost(api, "3")  # its charged events: the add-on asked, not delivered nor charged
        return out
    if api == "brightdata":
        u = BEST["brightdata"]
        out["per_1000_hotels"] = round(1000 * u, 4) if n1 else None
        out["per_1000_hotels_computation"] = f"${u:.6f} a record x 1,000"
        out["per_1000_reviews"] = round(1000 * u, 4) if n4 else None
        out["per_hotel"] = round(u, 6) if status(api, "3") == "answered" else None
        return out
    c1, c3, c4 = unit_cost(api, "1"), unit_cost(api, "3"), unit_cost(api, "4")
    if api == "stayapi" and c1 is not None:  # page 1's search alone, its destination lookup apart
        c1 = BEST["stayapi"]
    out["per_1000_hotels"] = round(c1 / n1 * 1000, 4) if c1 and n1 else None
    out["per_1000_hotels_computation"] = f"${c1:.6f} a page / {n1} stays on page 1 x 1,000" if c1 and n1 else None
    out["per_1000_reviews"] = round(c4 / n4 * 1000, 4) if c4 and n4 else None
    out["per_1000_reviews_computation"] = f"${c4:.6f} a page / {n4} reviews x 1,000" if c4 and n4 else None
    out["per_hotel"] = c3
    return out


def job_stats(api, job):
    st = status(api, job)
    out = {"status": st}
    a = last_answer(api, job)
    if a is not None:
        out["attempts"] = len(answers(api, job))
        out["seconds"] = a.get("seconds")
        out["http_status"] = a.get("status")
        if st != "answered":
            out["error"] = error_code(api, a)
    if st != "answered":
        return out
    rs = recs(api, job)
    have = given(job, rs)
    out.update({"records": len(rs), "fields": have, "fields_given": len(have), "fields_of": len(FIELDS[job]),
                "missing": [f for f in FIELDS[job] if f not in have], "coverage": coverage(job, rs),
                "cells_filled_share": share(job, rs), "cost_best_usd": unit_cost(api, job),
                "billed": billed(api, a)})
    if a.get("steps"):
        out["steps"] = a["steps"]
    if job in "12":
        out["sponsored"] = sum(1 for r in rs if r.get("sponsored"))
    if job == "3":
        r = rs[0]
        out["record"] = {k: (str(v)[:80] if v is not None else None) for k, v in r.items()}
    if job == "4":
        out["distinct_reviews"] = len({r["dedup_key"] for r in rs})
        out["first_dates"] = [r.get("date") for r in rs][:3]
        out["last_date"] = rs[-1].get("date")
    if api == "apify":
        out["apify_events"] = apify_events(a)
    return out


def reviews_overlap():
    """Pairwise: how many of the reviews of one API's first page (job 4) are on another's (same reviewer, same day,
    same text or stay)."""
    have = {a: {r["dedup_key"] for r in recs(a, "4")} for a in APIS if status(a, "4") == "answered"}
    return {f"{a}/{b}": {"in_common": len(have[a] & have[b]), "a": len(have[a]), "b": len(have[b])}
            for a, b in itertools.combinations(have, 2)}


def summary():
    s = {"inputs": {k: v for k, v in INPUTS.items() if k != "jobs"},
         "jobs": {job: {api: job_stats(api, job) for api in APIS} for job in JOBS}}
    s["median_seconds"] = {job: (statistics.median([r["seconds"] for r in rows.values() if r["status"] == "answered"])
                                 if any(r["status"] == "answered" for r in rows.values()) else None)
                           for job, rows in s["jobs"].items()}
    s["reported_total"] = {api: reported_total(api) for api in APIS}
    s["pages"] = {api: pages(api) for api in APIS}
    s["price"] = {api: price(api) for api in APIS}
    s["overlap"] = overlap()
    s["reviews_overlap"] = reviews_overlap()
    p = ROOT / "results" / "depth.json"
    s["depth"] = json.loads(p.read_text()) if p.exists() else None
    return s


def money(v, nd=3):
    return "" if v is None else f"${v:.{nd}f}"


def table(s):
    lines = []
    for job, rows in s["jobs"].items():
        j = JOBS[job]
        med = s["median_seconds"][job]
        lines.append(f"\n### Job {job}: {j['title']}" + (f" (median {med:.1f} seconds)" if med else "") + "\n")
        n = len(FIELDS[job])
        unit = {"1": "Stays", "2": "Stays", "3": "Records", "4": "Reviews"}[job]
        cost = {"1": "Per 1,000 hotels (best plan)", "2": "Per 1,000 hotels (best plan)", "3": "Per hotel (best plan)",
                "4": "Per 1,000 reviews (best plan)"}[job]
        extra = {"1": " | Total stays it reports", "2": " | New on page 2",
                 "3": " | Room types | Priced offers | Facilities | Scores by topic | Calendar days",
                 "4": " | Newest, oldest"}[job]
        ncol = 7 + extra.count("|")
        lines += [f"| API | Answered | Seconds | {unit} | Fields given (of {n}) | Cells filled | Missing | {cost}{extra} |",
                  "| " + " | ".join(["---"] * (ncol + 1)) + " |"]
        for api, r in rows.items():
            if r["status"] != "answered":
                lines.append(f"| {NAMES[api]} | {r['status']} |" + " |" * (ncol - 1))
                continue
            miss = ", ".join(f.replace("_", " ") for f in r["missing"]) or "none"
            pr = s["price"][api]
            c = {"1": pr.get("per_1000_hotels"), "2": pr.get("per_1000_hotels"), "3": pr.get("per_hotel"),
                 "4": pr.get("per_1000_reviews")}[job]
            cell = money(c, 4 if job == "3" else 3)
            ex = ""
            if job == "2":
                p = s["pages"].get(api) or {}
                ex = f" | {p.get('new')}" if p else " | "
            n_cell = str(r["records"])
            if job == "1":
                t = s["reported_total"].get(api)
                ex = f" | {t:,}" if t else " | "
                if r.get("sponsored"):
                    n_cell += f" ({r['sponsored']} flagged as ads)"
            if job == "3":
                rec = r["record"]
                rooms = (rec.get("rooms") or "") + (f" (+{rec['partner_rooms']} from partner sellers)"
                                                    if rec.get("partner_rooms") not in (None, "0") else "")
                ex = "".join(f" | {v}" for v in (rooms, rec.get("room_prices") or "", rec.get("facilities") or "",
                                                 rec.get("scores_by_topic") or "", rec.get("price_calendar") or ""))
            if job == "4":
                if r.get("distinct_reviews") != r["records"]:
                    n_cell += f" ({r['distinct_reviews']} different)"
                ex = f" | {day(r['first_dates'][0])}, {day(r['last_date'])}"
            lines.append(f"| {NAMES[api]} | yes | {r['seconds']:.1f} | {n_cell} | {r['fields_given']} | "
                         f"{r['cells_filled_share'] * 100:.0f}% | {miss} | {cell}{ex} |")
    lines += ["\n### Price, best public plan\n", "| API | Plan | Per 1,000 hotels | Per 1,000 reviews | Per hotel |",
              "| --- | --- | --- | --- | --- |"]
    for api, p in s["price"].items():
        lines.append(f"| {NAMES[api]} | {p['plan']} | {money(p.get('per_1000_hotels'))} | "
                     f"{money(p.get('per_1000_reviews'))} | {money(p.get('per_hotel'), 4)} |")
    o = s["overlap"]
    lines += ["\n### Page 1 overlap (stays in common)\n", "| Pair | Stays in common |", "| --- | --- |"]
    for pair, v in o["pairs"].items():
        a, b = pair.split("/")
        lines.append(f"| {NAMES[a]} ({v['a']}) / {NAMES[b]} ({v['b']}) | {v['in_common']} |")
    return "\n".join(lines)


if __name__ == "__main__":
    s = summary()
    if sys.argv[1:] == ["json"]:
        (ROOT / "results" / "summary.json").write_text(json.dumps(s, indent=1, ensure_ascii=False, default=list))
        print("results/summary.json written")
    elif sys.argv[1:] == ["readme"]:
        print(table(s))
    else:
        print(table(s))
        for k in ("reported_total", "pages", "overlap"):
            print(f"\n## {k}\n" + json.dumps(s[k], indent=1, default=list))
        print("\n## coverage\n" + json.dumps({job: {a: r.get("coverage") for a, r in rows.items() if r.get("coverage")}
                                              for job, rows in s["jobs"].items()}, indent=1))
