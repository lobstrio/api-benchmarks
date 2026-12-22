"""Reads raw/ and results/, prints the three tables of the README and writes results/summary.json:
    python3 bench/report.py
Prices: the list price of each API's entry paid plan, read on 21 December 2026 (PRICE below), applied to what each
call was billed (its credits, requests, reviews or events). A failed call is counted as free.

The reference is Expedia's own page (raw/expedia_page/reference.json, read by hand in Chrome): its 10 newest reviews
match lobstr.io's first 10 on every fact but one (a hotel response whose author and date Expedia's page shows later),
so lobstr.io's full read is used, review by review (by Expedia's review id), to check what the others returned."""
import datetime, json
from common import ROOT

# Dollars a credit, request, review or event on the entry paid plan.
PRICE = {
    "lobstr": 20 / 10_000,       # Starter, $20 a month for 10,000 credits; 5 credits a call (50 reviews), 3.1.0
    "outscraper": 3 / 1000,      # $3 per 1,000 reviews past the first 500 of a month (free), to 50,000
    "wextractor": 30 / 5000,     # Developer, $30 a month for 5,000 requests; 10 reviews a request
    "stayapi": 49 / 1500,        # Basic, $49 a month for 1,500 requests; 5 reviews a request
}
# Apify actors, pay per event, Starter (BRONZE) prices: each run's charged events are priced.
EVENTS = {
    "apify_memo23": {"apify-default-dataset-item": 0.0025, "apify-actor-start": 0.008, "additional-cost": 0.001},
    "apify_hreviews": {"result": 0.0008, "start": 0.001},
    "apify_factden": {"apify-default-dataset-item": 0.0023, "apify-actor-start": 0.005},
}
# What the account was really charged (the Apify free plan bills its FREE prices).
EVENTS_FREE = {
    "apify_memo23": EVENTS["apify_memo23"],
    "apify_hreviews": {"result": 0.001, "start": 0.001},
    "apify_factden": {"apify-default-dataset-item": 0.0025, "apify-actor-start": 0.005},
}
NAME = {"lobstr": "lobstr.io", "outscraper": "Outscraper", "wextractor": "Wextractor", "stayapi": "StayAPI",
        "apify_memo23": "Apify (memo23)", "apify_hreviews": "Apify (h_reviews)", "apify_factden": "Apify (factden)"}
FACTS = ["rating", "text", "date", "traveler type", "stay", "liked/disliked", "hotel response", "photos", "verified"]
HOTEL_TOTAL = None  # read from lobstr.io's answers


def raw(api, job, n=1):
    p = ROOT / "raw" / api / job / f"{n}.json"
    return json.loads(p.read_text()) if p.exists() else None


def calls():
    rows = [json.loads(l) for l in (ROOT / "results" / "calls.jsonl").read_text().splitlines()]
    return {(r["api"], r["job"]): r for r in rows}  # the last line of each job


def charges():
    p = ROOT / "results" / "apify_charges.json"
    return json.loads(p.read_text()) if p.exists() else {}


def day(s):
    """A date as the API writes it, as YYYY-MM-DD."""
    if not s:
        return None
    s = str(s)
    for f in ("%b %d, %Y", "%Y-%m-%d"):
        try:
            return datetime.datetime.strptime(s[:12] if f == "%b %d, %Y" else s[:10], f).date().isoformat()
        except ValueError:
            pass
    return s[:10]


def records(api, j):
    if api == "lobstr":
        return j.get("results") or []
    if api == "outscraper":
        return (j.get("data") or [[]])[0]
    if api in ("stayapi", "wextractor"):
        return j.get("reviews") or []
    if api == "apify_hreviews":
        return sorted(j, key=lambda r: r.get("reviewPosition") or 0)
    return j if isinstance(j, list) else []


def norm(api, r):
    """One review as the facts of Expedia's page: what the API's record holds, None when it holds nothing. Its
    helpful votes (a count Expedia shows under each review) are noted apart: none of the 9 facts."""
    n = _norm(api, r)
    n["helpful_field"] = any("helpful" in k.lower() for k in r)
    return n


def _norm(api, r):
    e = lambda v: v if v not in (None, "", [], {}) else None
    if api == "lobstr":
        v = r.get("visit") or {}
        return {"id": r["id"], "rating": (r.get("rating") or {}).get("value"), "title_field": True,
                "text": e(r.get("text")), "date": r.get("created_at"), "traveler type": e((r.get("traveler") or {}).get("text")),
                "stay": (v.get("nights"), v.get("month")) if v.get("nights") else None,
                "liked/disliked": e((r.get("liked") or []) + (r.get("disliked") or [])),
                "hotel response": e(r.get("response")), "photos": len(r.get("photos") or []) or None,
                "verified": r.get("verified")}
    if api == "stayapi":
        return {"id": r.get("id"), "rating": float(r["rating"].split("/")[0]) if r.get("rating") else None,
                "title_field": "title" in r, "text": e(r.get("text")), "date": day(r.get("review_date")),
                "traveler type": None, "stay": None, "liked/disliked": None,
                "hotel response": e(r.get("owner_response")), "photos": None, "verified": None}
    if api == "outscraper":
        return {"id": r.get("review_id"), "rating": float(r["review_rating"]) if r.get("review_rating") else None,
                "title_field": False, "text": e(r.get("review_text")), "date": day(r.get("review_date")),
                "traveler type": e(r.get("author_travelers")), "stay": None,
                "liked/disliked": e(r.get("author_text")) if str(r.get("author_text") or "").startswith(("Liked", "Disliked")) else None,
                "hotel response": e(r.get("review_responses")), "photos": None, "verified": None}
    if api == "apify_memo23":
        return {"id": r.get("reviewId"), "rating": r.get("reviewRating"), "title_field": "reviewTitle" in r,
                "text": e(r.get("reviewText")), "date": day(r.get("reviewDate")), "traveler type": e(r.get("traveledWith")),
                "stay": (r.get("stayDuration"), (r.get("stayDate") or "")[:7]) if r.get("stayDuration") else None,
                "liked/disliked": e((r.get("liked") or []) + (r.get("disliked") or [])),
                "hotel response": e(r.get("hotelResponse")), "photos": len(r.get("photos") or []) or None,
                "verified": r.get("verified")}
    if api == "apify_hreviews":
        return {"id": r.get("reviewId"), "rating": r.get("rating"), "title_field": "title" in r, "text": e(r.get("text")),
                "date": day(r.get("publishedDate")), "traveler type": None,
                "stay": (r.get("nightsStayed"), r.get("stayedMonth")) if r.get("nightsStayed") else None,
                "liked/disliked": e((r.get("likedThemes") or []) + (r.get("dislikedThemes") or [])),
                "hotel response": e(r.get("managementResponses")), "photos": len(r.get("photoUrls") or []) or None,
                "verified": None}
    if api == "apify_factden":
        hl = [l for l in (r.get("markdownContent") or "").splitlines() if l.startswith("**Highlights:**")]
        return {"id": r.get("reviewId"), "rating": r.get("overallRating"), "title_field": False,
                "text": e(r.get("reviewText")), "date": day(r.get("submittedAt")),
                "traveler type": e(r.get("travelCompanions")) or e(r.get("travelerCategories")),
                "stay": (r.get("checkInDate"), r.get("checkOutDate")) if r.get("checkInDate") else None,
                "liked/disliked": hl[0].replace("**Highlights:** ", "") if hl else None,
                "hotel response": e(r.get("ownerResponse")), "photos": len(r.get("reviewPhotos") or []) or None,
                "verified": r.get("verified")}


def reference():
    """lobstr.io's full read, by review id, and its first page (the newest 50, whose first 10 are Expedia's page)."""
    full = {}
    n = 1
    while raw("lobstr", "every", n):
        for r in records("lobstr", raw("lobstr", "every", n)["json"]):
            full[r["id"]] = norm("lobstr", r)
        n += 1
    first = [norm("lobstr", r) for r in records("lobstr", raw("lobstr", "first")["json"])]
    for r in first:  # the first page's day as shown, where the full read came in the layout without it
        if r["id"] in full and not full[r["id"]]["date"]:
            full[r["id"]]["date"] = r["date"]
    return full, first


def facts(api, recs, ref):
    """For each fact: on the API's reviews that Expedia's page also shows, how many hold it where Expedia shows it,
    and how many values differ from Expedia's (rating, day shown, nights, text)."""
    out = {}
    mine = [norm(api, r) for r in recs]
    matched = [(m, ref[m["id"]]) for m in mine if m["id"] in ref]
    for f in FACTS:
        want = [(m, x) for m, x in matched if x.get(f) not in (None, False)]
        have = [(m, x) for m, x in want if m.get(f) not in (None, False)]
        diff = 0
        for m, x in have:
            if f == "rating" and float(m[f]) != float(x[f]):
                diff += 1
            if f == "date" and m[f] != x[f]:
                diff += 1
            if f == "stay" and str(m[f][0]) != str(x[f][0]):
                diff += 1
            if f == "text" and str(m[f]).strip() != str(x[f]).strip():
                diff += 1
        out[f] = {"expedia_shows": len(want), "holds": len(have), "differs": diff}
    return out, len(matched), mine


def completeness():
    """lobstr.io's full read: the reviews and pages with the day shown (created_at) and the reviewer's country. 3.1.0
    reads both of Expedia's layouts of a page; 3.0.0 (raw/lobstr-3.0.0, kept) read one: 1,528 of 2,678 with the day,
    1,150 with the country, 23 of 54 pages without the day."""
    pages, n = [], 1
    while raw("lobstr", "every", n):
        pages.append(records("lobstr", raw("lobstr", "every", n)["json"]))
        n += 1
    day = [[bool(r.get("created_at")) for r in p] for p in pages]
    land = [[bool((r.get("reviewer") or {}).get("country_code")) for r in p] for p in pages]
    return {"version": "3.1.0", "reviews": sum(map(len, pages)), "pages": len(pages),
            "with_day": sum(map(sum, day)), "with_country": sum(map(sum, land)),
            "pages_with_day": sum(all(p) for p in day if p), "pages_with_country": sum(all(p) for p in land if p),
            "before_3_1_0": {"with_day": 1528, "with_country": 1150, "pages_without_day": 23},
            "note": "submitted_at on every review, from its id; it can differ from the day Expedia shows (Nov 10 vs Nov 30)"}


def cost_first(api, a, n):
    if api in EVENTS:
        ev = charges().get(f"{api}/first/1", {}).get("events") or {}
        return sum(EVENTS[api].get(k, 0) * v for k, v in ev.items())
    if api == "outscraper":
        return n * PRICE[api]
    if api == "lobstr":                                  # what the call charged (5 credits since 3.1.0)
        return ((a.get("json") or {}).get("cost") or {}).get("credits", 0) * PRICE[api]
    return PRICE[api]


def main():
    C = calls()
    S = {"date": "2026-12-21", "hotel": "h15236", "activity": "a183589", "apis": {api: {} for api in NAME}}
    full, first = reference()
    total = raw("lobstr", "first")["json"]["total"]
    S["hotel_total"] = total
    newest10 = [r["id"] for r in first[:10]]
    print("## The first page of reviews, newest first\n")
    print("| API | Reviews | Of Expedia's 10 newest | Facts (of 9) | Missing | Title field | Seconds | Cost | Per 1,000 |")
    print("|---|---|---|---|---|---|---|---|---|")
    for api in NAME:
        c = C.get((api, "first"), {})
        a = raw(api, "first")
        if not a or a["status"] != 200:
            print(f"| {NAME[api]} | refused ({c.get('status')}): {(c.get('error') or '')[:60]} | | | | | {c.get('seconds'):.1f} | | |")
            S["apis"][api]["first"] = {"status": c.get("status"), "error": c.get("error"), "seconds": c.get("seconds")}
            continue
        recs = records(api, a["json"])
        F, n_matched, mine = facts(api, recs, full)
        full_facts = [f for f in FACTS if F[f]["expedia_shows"] and F[f]["holds"] == F[f]["expedia_shows"]]
        part = {f: f"{F[f]['holds']} of {F[f]['expedia_shows']}" for f in FACTS
                if F[f]["expedia_shows"] and 0 < F[f]["holds"] < F[f]["expedia_shows"]}
        missing = [f for f in FACTS if f not in full_facts]
        in10 = sum(1 for m in mine if m["id"] in newest10)
        k = cost_first(api, a, len(recs))
        title = any(m["title_field"] for m in mine)
        helpful = any(m["helpful_field"] for m in mine)
        miss = ", ".join(f + (f" ({part[f]})" if f in part else "") for f in missing) or "none"
        print(f"| {NAME[api]} | {len(recs)} | {in10} | {len(full_facts)} | {miss} | {'yes' if title else 'no'} | "
              f"{a['seconds']:.1f} | ${k:.4f} | ${k / len(recs) * 1000:.2f} |")
        S["apis"][api]["first"] = {"reviews": len(recs), "of_expedia_newest_10": in10, "matched_to_reference": n_matched,
                                   "facts": len(full_facts), "facts_detail": F, "missing": missing, "title_field": title,
                                   "helpful_votes_field": helpful,
                                   "seconds": a["seconds"], "cost": k, "per_1000": k / len(recs) * 1000}

    print(f"\n## Every review of the hotel ({total:,} on Expedia that day)\n")
    print("| API | Reached | Minutes | Cost | Per 1,000 reviews | How |\n|---|---|---|---|---|---|")
    calls_needed = {"wextractor": -(-total // 10), "stayapi": -(-total // 5)}
    for api in NAME:
        c = C.get((api, "every"), {})
        if api == "lobstr":
            n, recs, credits = 1, [], 0
            while raw(api, "every", n):
                j = raw(api, "every", n)["json"]
                recs += records(api, j)
                credits += (j.get("cost") or {}).get("credits", 0)
                n += 1
            ids = {r["id"] for r in recs}
            k = credits * PRICE[api]
            print(f"| {NAME[api]} | {len(ids):,} of {total:,} | {c['seconds'] / 60:.1f} | ${k:.3f} | ${k / len(ids) * 1000:.3f} | "
                  f"run: {n - 1} calls |")
            secs = [json.loads(l)["seconds"] for l in (ROOT / "results" / "calls.jsonl").read_text().splitlines()
                    if json.loads(l).get("api") == api and json.loads(l).get("job") == "every" and json.loads(l).get("n")][-(n - 1):]  # the last full read only
            S["apis"][api]["every"] = {"reached": len(ids), "minutes": c["seconds"] / 60, "calls": n - 1, "cost": k,
                                       "per_1000": k / len(ids) * 1000, "measured": True,
                                       "call_seconds": {"min": min(secs), "median": sorted(secs)[len(secs) // 2],
                                                        "max": max(secs)}}
            continue
        if api in EVENTS:
            per = EVENTS[api]
            item = next(v for k_, v in per.items() if k_ in ("apify-default-dataset-item", "result"))
            start = sum(v for k_, v in per.items() if k_ in ("apify-actor-start", "start", "additional-cost"))
            k = total * item + start
            how = f"not run: ${item * 1000:.2f} per 1,000 reviews + ${start:.3f} a run (Starter)"
        elif api == "outscraper":
            k = total * PRICE[api]
            how = "not run: $3 per 1,000 past 500 free a month ($6.53 for the first such read of a month)"
        else:
            k = calls_needed[api] * PRICE[api]
            how = f"not run: {calls_needed[api]} requests at ${PRICE[api]:.4f}"
        print(f"| {NAME[api]} | not measured | | ${k:.2f} | ${k / total * 1000:.2f} | {how} |")
        S["apis"][api]["every"] = {"reached": None, "minutes": None, "cost": k, "per_1000": k / total * 1000,
                                   "measured": False, "estimate": how}

    act_total = raw("lobstr", "activity")["json"]["total"]
    S["activity_total"] = act_total
    print(f"\n## An activity's reviews (Empire State Building ticket, {act_total:,} reviews on Expedia)\n")
    print("| API | Answer | Reviews | Seconds | Cost |\n|---|---|---|---|---|")
    for api in NAME:
        c = C.get((api, "activity"), {})
        if c.get("status") == "no call":
            print(f"| {NAME[api]} | no call for an activity | | | |")
            S["apis"][api]["activity"] = {"supported": False, "reviews": 0, "call": False}
            continue
        a = raw(api, "activity")
        recs = records(api, a["json"]) if a and a["status"] == 200 else []
        if api in EVENTS:
            ch = charges().get(f"{api}/activity/1", {})
            k = sum(EVENTS[api].get(x, 0) * v for x, v in (ch.get("events") or {}).items())
            note = (a.get("run") or {}).get("statusMessage") or ""
        else:
            k = cost_first(api, a, len(recs)) if recs else 0
            note = ""
        print(f"| {NAME[api]} | {('reviews' if recs else 'none') + (': ' + note[:90] if note else '')} | {len(recs)} | "
              f"{a['seconds']:.1f} | ${k:.4f} |")
        S["apis"][api]["activity"] = {"supported": bool(recs), "reviews": len(recs), "seconds": a["seconds"], "cost": k,
                                      "note": note or None, "call": True}
    S["reference_check"] = {
        "expedia_page": "the 10 newest of the hotel (Most recent), reviews 53 to 60, the activity's count and first 2, "
                        "read in Chrome on 21 December 2026, 21:10 to 21:22 UTC",
        "lobstr_matches_on_10_newest": "every fact of the 9, but one hotel response: Expedia's page shows a later author "
                                       "and date (same words); the 4 other APIs that returned that review agree with lobstr.io",
        "lobstr_completeness": completeness(),
        "helpful_votes": "Expedia shows a count under each review; lobstr.io, Outscraper, StayAPI and memo23 do not "
                         "return it, h_reviews and factden do",
    }
    S["ledger"] = ledger()
    print("\n## What the test spent\n")
    for k, v in S["ledger"].items():
        print(f"- {k}: {v['spent']}")
    (ROOT / "results" / "summary.json").write_text(json.dumps(S, indent=1))


def ledger():
    """What each account was really charged, from its own answers or usage page, read on 21 December 2026."""
    credits, n = 0, 0
    for p in (ROOT / "raw" / "lobstr").glob("*/*.json"):
        credits += ((json.loads(p.read_text()).get("json") or {}).get("cost") or {}).get("credits", 0)
        n += 1
    ap = sum(v.get("usageTotalUsd") or 0 for v in charges().values())
    return {
        "lobstr.io": {"calls": n + 1, "credits": credits + 1, "dollars": 0,
                      "spent": f"{credits + 1} credits ({n} calls of the bench and 1 before it), on an internal account; "
                               f"${(credits + 1) * PRICE['lobstr']:.3f} at Starter"},
        "Apify": {"dollars": 0, "free_credit_used": round(ap, 3),
                  "spent": f"${ap:.3f} of the free plan's $5 a month ({len(charges())} runs), nothing paid"},
        "Outscraper": {"dollars": 0, "spent": "20 reviews, billed $0.00 (its free 500 a month, per its invoice)"},
        "StayAPI": {"dollars": 0, "spent": "2 requests of its 50 free (the 422 was not counted)"},
        "Wextractor": {"dollars": 0, "spent": "nothing (refused: trial pending review)"},
        "Bright Data, RapidAPI": {"dollars": 0, "spent": "nothing (lists read only)"},
    }


if __name__ == "__main__":
    main()
