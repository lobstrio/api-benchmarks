"""Counts what each API returned, job by job, with the same fields for every API (parse.FIELDS), prices one call at each
API's best public plan, and compares the values with Google's own:
    python3 bench/report.py           # the tables and the comparisons, in the terminal
    python3 bench/report.py readme    # the same as Markdown, for README.md
    python3 bench/report.py json      # results/summary.json
A field counts as given when one record of the API's answer holds a value. The last attempt of a job is the one counted
(a second attempt only when the first failed). Google's own numbers come from:
- google-csv/: the CSV files of the classic Explore page, downloaded with its CSV button (multiTimeline.csv from the
  page of "coffee" and "tea", geoMap.csv and relatedQueries.csv from the page of "coffee"), the full ground truth;
- results/google_page_seen.json: the rows the page showed signed out at 13:15 UTC on 30/12 (5 regions, 5 rising
  queries), a partial one;
- raw/google/page-<n>.json: the page's own widget data, when bench/google_page.py got it (on 30/12 it got a 429)."""
import csv, io, itertools, json, statistics, sys
from common import ROOT, RAW, INPUTS
from parse import FIELDS, records, google
from run import ok

JOBS = INPUTS["jobs"]
APIS = ["lobstr", "serpapi", "apify", "dataforseo", "brightdata", "hasdata"]
NAMES = {"lobstr": "lobstr.io", "serpapi": "SerpApi", "apify": "Apify", "dataforseo": "DataForSEO",
         "brightdata": "Bright Data", "hasdata": "HasData"}
# Jobs not called, and why (run.py logs them; raw/ has no answer).
NOT_CALLED = {("lobstr", "1"): "pending", ("lobstr", "2"): "pending", ("lobstr", "3"): "pending",
              ("apify", "4"): "not offered", ("dataforseo", "4"): "not offered", ("hasdata", "4"): "not offered",
              ("brightdata", "3"): "not offered",
              ("brightdata", "1"): "not run", ("brightdata", "2"): "not run", ("brightdata", "4"): "not run"}
# A field an API gives only as a link to another, paid call: not counted as given.
LINK_ONLY = {("serpapi", "4", "news"): "a link to a second call"}

# One call at each API's best public plan (the lowest unit price it sells without a quote, paid monthly), read on
# 30 December 2026 on its pricing page (content-writer article-36 research/vendors.md).
PLAN = {"lobstr": ("Team, $500 a month for 1,000,000 credits, 1 credit a call", 0.0005),
        "serpapi": ("Cloud 54M, $106,050 a month for 54,000,000 searches, 1 search a call", 106050 / 54_000_000),
        "apify": ("Business ($999 a month): $0.003 a result (one per search term) + $0.00005 an actor start", 0.00305),
        "dataforseo": ("pay as you go, Live mode $0.011 a task (Standard queue $0.0027, up to 45 minutes)", 0.011),
        "brightdata": ("Scale, $499 a month for 380,000 requests", 499 / 380_000),
        "hasdata": ("Growth, $249 a month (monthly) for 3,000,000 credits, 10 credits a call", 10 * 249 / 3_000_000)}


def last_answer(api, job):
    ps = sorted((RAW / api / job).glob(f"{JOBS[job]['item']}-*.json"), key=lambda p: p.name)
    return json.loads(ps[-1].read_text()) if ps else None


def given(api, job, recs):
    out = []
    n_terms = len(JOBS[job].get("terms") or [])
    for f in FIELDS[job]:
        if (api, job, f) in LINK_ONLY:
            continue
        for r in recs:
            v = r.get(f)
            if f == "values" and not (isinstance(v, list) and len(v) == n_terms and all(x is not None for x in v)):
                continue
            if v not in (None, "", [], {}):
                out.append(f)
                break
    return out


def job_stats(api, job):
    if (api, job) in NOT_CALLED:
        return {"status": NOT_CALLED[(api, job)]}
    a = last_answer(api, job)
    if a is None:
        return {"status": "not run"}
    good = ok(api, a)
    recs = records(api, job, a["json"]) if good else []
    have = given(api, job, recs)
    return {"status": "answered" if good else f"failed ({a.get('status')})", "seconds": a.get("seconds"),
            "records": len(recs), "fields": have,
            "missing": [f + (f" ({LINK_ONLY[(api, job, f)]})" if (api, job, f) in LINK_ONLY else "")
                        for f in FIELDS[job] if f not in have],
            "per_1000": round(PLAN[api][1] * 1000, 2)}


# Google's own numbers.
def google_csv():
    """{"1": records, "2": records, "3": records} from the CSV files in google-csv/, when they are there."""
    d = ROOT / "google-csv"
    out = {}
    f = d / "multiTimeline.csv"
    if f.exists():
        rows = [r for r in csv.reader(io.StringIO(f.read_text(encoding="utf-8-sig"))) if r]
        head = next(i for i, r in enumerate(rows) if r[0] in ("Week", "Day", "Month"))
        out["1"] = [{"date": r[0], "values": [cell(v) for v in r[1:]]} for r in rows[head + 1:]]
    f = d / "geoMap.csv"
    if f.exists():
        rows = [r for r in csv.reader(io.StringIO(f.read_text(encoding="utf-8-sig"))) if r]
        head = next(i for i, r in enumerate(rows) if r[0] in ("Region", "Subregion", "DMA", "City"))
        out["2"] = [{"name": r[0], "value": cell(r[1])} for r in rows[head + 1:]]
    f = d / "relatedQueries.csv"
    if f.exists():
        kind, rows = None, []
        for r in csv.reader(io.StringIO(f.read_text(encoding="utf-8-sig"))):
            if not r or not r[0]:
                continue
            if r[0] in ("TOP", "RISING"):
                kind = r[0].lower()
            elif kind and len(r) > 1:
                rows.append({"query": r[0], "value": cell(r[1]), "kind": kind})
        out["3"] = rows
    return out


def cell(v):
    v = (v or "").strip()
    if v == "<1":
        return 0
    t = v.replace(",", "").lstrip("+").rstrip("%")
    return int(t) if t.isdigit() else (v or None)


def compare(job, truth, recs):
    """How an API's records match Google's for one job."""
    if job == "1":
        mine = {r["date"]: r["values"] for r in recs}
        same = sum(1 for t in truth if mine.get(t["date"]) == t["values"])
        return {"points_equal": same, "points": len(truth), "same_dates": [t["date"] for t in truth] == list(mine)}
    if job == "2":
        mine = {r["name"]: r["value"] for r in recs}
        same = sum(1 for t in truth if mine.get(t["name"]) == t["value"])
        order = [r["name"] for r in recs if r["value"] not in (None, 0)]
        want = [t["name"] for t in truth if t["value"] not in (None, 0)]
        return {"regions_equal": same, "regions": len(truth), "same_order": order == want,
                "first_different_rank": next((i + 1 for i, (x, y) in enumerate(zip(order, want)) if x != y), None)}
    if job == "3":
        out = {}
        for kind in ("top", "rising"):
            t = [(x["query"], x["value"]) for x in truth if x["kind"] == kind]
            m = [(x["query"], x["value"]) for x in recs if x["kind"] == kind]
            out[kind] = {"rows_equal": sum(1 for a, b in zip(t, m) if a == b), "rows": len(t),
                         "same_queries": sum(1 for q, _ in t if q in {x for x, _ in m}),
                         "same_list": t == m}
        return out


def seen_compare(recs2, recs3):
    """Against the rows Google's page showed at 13:15 UTC (results/google_page_seen.json), position by position."""
    seen = json.loads((ROOT / "results" / "google_page_seen.json").read_text())
    regions = [(r["name"], r["value"]) for r in recs2][:len(seen["regions_first_5"])]
    rising = [(r["query"], r["value"]) for r in recs3 if r["kind"] == "rising"]
    want_r = [tuple(x) for x in seen["regions_first_5"]]
    want_q = [tuple(x) for x in seen["rising_first_5"]]
    return {"regions_first_5_equal": sum(1 for a, b in zip(regions, want_r) if a == b),
            "rising_first_5_equal": sum(1 for a, b in zip(rising, want_q) if a == b),
            "rising_first_5_found": sum(1 for q in want_q if q in rising)}


def agreement(job, apis):
    """Pairwise: how often two APIs give the same value for the same point, region or row."""
    rec = {a: records(a, job, last_answer(a, job)["json"]) for a in apis}
    out = {}
    for a, b in itertools.combinations(apis, 2):
        A, B = rec[a], rec[b]
        if job == "1":
            mb = {r["date"]: r["values"] for r in B}
            out[f"{a}/{b}"] = f"{sum(1 for r in A if mb.get(r['date']) == r['values'])} of {len(A)} points"
        elif job == "2":
            mb = {r["code"]: r["value"] for r in B}
            out[f"{a}/{b}"] = f"{sum(1 for r in A if mb.get(r['code']) == r['value'])} of {len(A)} regions"
        elif job == "3":
            parts = []
            for kind in ("top", "rising"):
                qa = [r["query"] for r in A if r["kind"] == kind]
                qb = {r["query"] for r in B if r["kind"] == kind}
                parts.append(f"{kind} {sum(1 for q in qa if q in qb)} of {len(qa)} queries in common")
            out[f"{a}/{b}"] = ", ".join(parts)
    return out


def trending_overlap():
    a = records("lobstr", "4", last_answer("lobstr", "4")["json"])
    b = records("serpapi", "4", last_answer("serpapi", "4")["json"])
    qa, qb = [r["title"] for r in a], [r["title"] for r in b]
    vb = {r["title"]: (r["volume"], r["increase"]) for r in b}
    return {"lobstr": len(qa), "serpapi": len(qb), "in_common": len(set(qa) & set(qb)), "same_order": qa == qb,
            "same_volume_and_increase": sum(1 for r in a if vb.get(r["title"]) == (r["volume"], r["increase"]))}


def summary():
    s = {"jobs": {job: {api: job_stats(api, job) for api in APIS} for job in JOBS}}
    answered = {job: [a for a in APIS if s["jobs"][job][a]["status"] == "answered"] for job in "123"}
    s["agreement"] = {job: agreement(job, answered[job]) for job in "123"}
    truth = google_csv() or {}
    page = google() or {}
    s["google_csv"] = {job: {a: compare(job, truth[job], records(a, job, last_answer(a, job)["json"]))
                             for a in answered[job]} for job in truth}
    s["google_page_data"] = {job: {a: compare(job, page[job], records(a, job, last_answer(a, job)["json"]))
                                   for a in answered[job]} for job in page}
    s["google_page_seen"] = {a: seen_compare(records(a, "2", last_answer(a, "2")["json"]),
                                             records(a, "3", last_answer(a, "3")["json"]))
                             for a in answered["2"] if a in answered["3"]}
    s["trending_now"] = trending_overlap()
    return s


def table(s):
    lines = []
    for job, rows in s["jobs"].items():
        j = JOBS[job]
        lines += [f"\n### Job {job}: {j['title']}\n",
                  f"| API | Answered | Seconds | Records | Fields given (of {len(FIELDS[job])}) | Missing | Per 1,000 calls |",
                  "| --- | --- | --- | --- | --- | --- | --- |"]
        for api, r in rows.items():
            if r["status"] != "answered":
                lines.append(f"| {NAMES[api]} | {r['status']} | | | | | |")
                continue
            lines.append(f"| {NAMES[api]} | yes | {r['seconds']:.1f} | {r['records']} | {len(r['fields'])} | "
                         f"{', '.join(r['missing']) or 'none'} | ${r['per_1000']:.2f} |")
    return "\n".join(lines)


if __name__ == "__main__":
    s = summary()
    if sys.argv[1:] == ["json"]:
        (ROOT / "results" / "summary.json").write_text(json.dumps(s, indent=1))
        print("results/summary.json written")
    elif sys.argv[1:] == ["readme"]:
        print(table(s))
    else:
        print(table(s))
        for k in ("agreement", "google_csv", "google_page_data", "google_page_seen", "trending_now"):
            print(f"\n## {k}\n" + json.dumps(s[k], indent=1))
