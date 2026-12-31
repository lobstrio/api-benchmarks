"""How far a search and a hotel's reviews go, free calls only:
- lobstr.io: job 1's search followed by its `next` until there is none (25 pages at most), and job 4's reviews followed
  the same way (60 pages at most), counting the records and the distinct ids;
- SerpApi: job 1's search at limit 100 (its maximum), offset 0, 100, 200... with the session_token of its first answer
  (its docs: without it "the next pages can repeat properties"), until a page holds no property (11 searches at most:
  offset "can be up to 1000").
Answers in raw/<api>/depth/ (not committed), the counts in results/depth.json.

    python3 bench/depth.py [lobstr_search] [lobstr_reviews] [serpapi]
"""
import datetime, json, os, sys, time

sys.path.insert(0, os.path.dirname(__file__))
from common import ROOT, RAW, INPUTS, call, env, scrub  # noqa: E402
from vendors import lobstr, serpapi  # noqa: E402

MAX = {"lobstr_search": 25, "lobstr_reviews": 60, "serpapi": 11}


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def keep(api, name, n, a):
    d = RAW / api / "depth" / name
    d.mkdir(parents=True, exist_ok=True)
    (d / f"page-{n:03d}.json").write_text(scrub(json.dumps(a.get("json"), ensure_ascii=False)))


def follow(name, first, max_pages):
    """lobstr.io: page after page, each answer's `next` sent as it is."""
    started = now()
    a = first
    pages, n, ids, seconds, failed, total = 0, 0, set(), 0.0, [], None
    while True:
        pages += 1
        j = a.get("json") or {}
        keep("lobstr", name, pages, a)
        rs = j.get("results") or []
        n += len(rs)
        ids.update(r.get("id") for r in rs)
        seconds += a.get("seconds") or 0
        total = j.get("total") if j.get("total") is not None else total
        if a.get("status") != 200:
            failed.append({"page": pages, "status": a.get("status"), "error": (j.get("error") or {}).get("code")})
        print(name, pages, a.get("status"), len(rs), len(ids), j.get("has_more"), flush=True)
        nxt = j.get("next")
        if not nxt or pages >= max_pages:
            break
        time.sleep(0.5)
        a = lobstr._post(nxt)
    return {"started": started, "ended": now(), "pages": pages, "calls": pages, "records": n, "distinct": len(ids),
            "total_reported": total, "last_has_more": j.get("has_more"),
            "stopped_at_max_pages": pages >= max_pages and bool(j.get("next")), "seconds_of_calls": round(seconds, 1),
            "failed_pages": failed, "credits": pages}


def lobstr_search():
    return {"search": lobstr._search(INPUTS),
            **follow("search", lobstr._run("hotels/search", lobstr._search(INPUTS)), MAX["lobstr_search"])}


def lobstr_reviews():
    o = {"hotel": INPUTS["hotel_url"], "sort": "newest"}
    return {"reviews": o, **follow("reviews", lobstr._run("reviews/list", o), MAX["lobstr_reviews"])}


def serpapi_depth():
    started = now()
    base = {**serpapi.params(INPUTS), "limit": 100}
    pages, n, ids, seconds, failed, total, token = 0, 0, set(), 0.0, [], None, None
    for k in range(MAX["serpapi"]):
        q = {**base, "offset": 100 * k}
        if token:
            q["session_token"] = token
        a = call("GET", serpapi.URL, params={**q, "api_key": env()[serpapi.KEY]})
        pages += 1
        j = a.get("json") or {}
        keep("serpapi", "search", pages, a)
        rs = j.get("properties") or []
        n += len(rs)
        new = {r.get("property_id") for r in rs} - ids
        ids.update(r.get("property_id") for r in rs)
        seconds += a.get("seconds") or 0
        total = (j.get("search_information") or {}).get("total_results", total)
        token = token or (j.get("serpapi_pagination") or {}).get("session_token")
        if a.get("status") != 200 or (j.get("search_metadata") or {}).get("status") != "Success":
            failed.append({"page": pages, "status": a.get("status"), "error": j.get("error")})
        print("serpapi", pages, a.get("status"), len(rs), len(new), len(ids), flush=True)
        if not rs:
            break
        time.sleep(0.5)
    return {"search": {k: v for k, v in base.items()}, "started": started, "ended": now(), "pages": pages,
            "calls": pages, "records": n, "distinct": len(ids), "total_reported": total,
            "seconds_of_calls": round(seconds, 1), "failed_pages": failed, "searches": pages,
            "session_token_used": bool(token)}


def main():
    want = sys.argv[1:] or ["lobstr_search", "lobstr_reviews", "serpapi"]
    p = ROOT / "results" / "depth.json"
    out = json.loads(p.read_text()) if p.exists() else {}
    for w in want:
        out[w] = {"lobstr_search": lobstr_search, "lobstr_reviews": lobstr_reviews, "serpapi": serpapi_depth}[w]()
        p.write_text(json.dumps(out, indent=1))
        print(json.dumps(out[w]))


if __name__ == "__main__":
    main()
