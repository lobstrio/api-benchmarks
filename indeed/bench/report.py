"""Counts what each API returned, job by job, with the same fields for every API (parse.FIELDS), how many pages a search
reaches, the overlap of the page-1 job keys, and the price per 1,000 jobs on each API's best public plan:
    python3 bench/report.py           # the tables, in the terminal
    python3 bench/report.py readme    # the same as Markdown, for README.md
    python3 bench/report.py json      # results/summary.json
A field counts as given when one record of the API's answer holds a value (its share of records is in summary.json).
The last attempt of a job is the one counted (a second attempt only when the first failed)."""
import itertools, json, statistics, sys
from common import ROOT, RAW, INPUTS
from parse import FIELDS, records
from run import ok
from vendors import ALL, NOT_OFFERED

JOBS = INPUTS["jobs"]
APIS = ["lobstr", "serpapi", "hasdata", "brightdata", "apify_valig", "apify_misceres"]
NAMES = {"lobstr": "lobstr.io", "serpapi": "SerpApi", "hasdata": "HasData", "brightdata": "Bright Data",
         "apify_valig": "Apify valig", "apify_misceres": "Apify misceres"}
METHOD = {"1": "search", "2": "page2", "3": "job", "4": "company"}

# Each API's best public plan (the lowest unit price it sells without a quote, paid monthly), read on 30 December 2026
# on its pricing page (content-writer article-37 research/vendors.md): (plan, what one unit costs, the unit, how many
# jobs one unit gives: "page" = the jobs its page-1 answer held here, 1 = billed per job).
PLAN = {
    "lobstr": ("Team, $500 a month for 1,000,000 credits, 1 credit a call (its contracts)", 500 / 1_000_000, "call",
               "page"),
    "serpapi": ("Cloud 54M, $106,050 a month for 54,000,000 searches, 1 search a call", 106050 / 54_000_000, "search",
                "page"),
    "hasdata": ("its largest plan, $1,660 a month for 20,000,000 credits, 10 credits a request", 10 * 1660 / 20_000_000,
                "request", "page"),
    "brightdata": ("Scale, $499 a month for 384,000 records, 1 record a job", 499 / 384_000, "record", 1),
    "apify_valig": ("Business ($999 a month): $0.00007 a job, plus $0.0007 an actor start (one run of 1,000 jobs)",
                    0.00007 + 0.0007 / 1000, "job", 1),
    "apify_misceres": ("Business ($999 a month): $0.003 a job", 0.003, "job", 1),
}


def answers(api, job):
    item = JOBS[job].get("item")
    if not item:
        return []
    return sorted((RAW / api / job).glob(f"{item}-*.json"), key=lambda p: p.name)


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
        return "pending" if api == "lobstr" else "not run"
    if not ok(api, a) or not recs(api, job):
        j = a.get("json")
        codes = sorted({r.get("error_code") for r in j if isinstance(r, dict) and r.get("error_code")}) \
            if isinstance(j, list) else []
        if codes:  # Bright Data: every row an error row
            return f"failed ({len(j)} error row{'s' if len(j) > 1 else ''}: {', '.join(codes)})"
        return f"failed ({a.get('status')}{', no data' if a.get('status') in (200, 201) else ''})"
    return "answered"


def given(job, rs):
    return [f for f in FIELDS[job] if any(r.get(f) not in (None, "", [], {}) for r in rs)]


def coverage(job, rs):
    return {f: f"{sum(1 for r in rs if r.get(f) not in (None, '', [], {}))}/{len(rs)}" for f in FIELDS[job]}


def keys(rs):
    return [r["job_key"] for r in rs if r.get("job_key")]


def pages(api):
    """How many pages a search reaches: 1, or 2 when the answer to job 2 holds jobs its page 1 did not."""
    if status(api, "1") != "answered":
        return None
    if status(api, "2") != "answered":
        return {"pages": 1, "why": status(api, "2")}
    p1, p2 = set(keys(recs(api, "1"))), keys(recs(api, "2"))
    new = [k for k in dict.fromkeys(p2) if k not in p1]
    return {"pages": 2 if new else 1, "page2_jobs": len(p2), "new_jobs": len(new),
            "repeated_from_page1": len([k for k in dict.fromkeys(p2) if k in p1])}


def price(api):
    """Per 1,000 jobs on the best plan, and how it is computed."""
    plan, unit_usd, unit, per = PLAN[api]
    if unit_usd is None:
        return {"plan": plan, "per_1000_jobs": None, "computation": "pending"}
    if per == "page":
        n = len(recs(api, "1"))
        if not n:
            return {"plan": plan, "per_1000_jobs": None, "computation": "no page 1 answer"}
        v = unit_usd / n * 1000
        c = f"${unit_usd:.6f} a {unit} / {n} jobs a page x 1,000 = ${v:.3f}"
        organic = [r for r in recs(api, "1") if not r.get("sponsored") and not r.get("group")]
        if len(organic) < n:
            c += f" ({len(organic)} organic jobs alone: ${unit_usd / len(organic) * 1000:.3f})"
        return {"plan": plan, "per_1000_jobs": round(v, 4), "computation": c}
    v = unit_usd * 1000
    return {"plan": plan, "per_1000_jobs": round(v, 4), "computation": f"${unit_usd:.6f} a {unit} x 1,000 = ${v:.3f}"}


def per_call(api):
    """One call of job 3 or 4 (a job's details, a company) on the best plan, per 1,000 calls."""
    plan, unit_usd, unit, per = PLAN[api]
    return None if unit_usd is None else round(unit_usd * 1000, 3)


def job_stats(api, job):
    st = status(api, job)
    if st != "answered":
        return {"status": st}
    a = last_answer(api, job)
    rs = recs(api, job)
    have = given(job, rs)
    out = {"status": st, "seconds": a.get("seconds"), "records": len(rs), "fields": have,
           "missing": [f for f in FIELDS[job] if f not in have], "coverage": coverage(job, rs),
           "attempt": len(answers(api, job))}
    if job in "12":
        out["sponsored"] = sum(1 for r in rs if r.get("sponsored"))
        out["full_descriptions"] = sum(1 for r in rs if r.get("full_description"))
        out["unique_keys"] = len(set(keys(rs)))
    if job == "3":
        r = rs[0]
        out["same_job"] = r.get("job_key") == JOBS["3"]["job_key"]
        out["description_chars"] = len(r.get("description") or "")
    if job == "4":
        out["record"] = {k: (str(v)[:80] if v is not None else None) for k, v in rs[0].items()}
    return out


def overlap():
    """Pairwise: how many of the job keys of one API's page 1 (job 1) are in another's."""
    have = {a: keys(recs(a, "1")) for a in APIS if status(a, "1") == "answered"}
    if "serpapi" in have:  # SerpApi flags sponsored jobs and job carousels: its organic list apart
        have["serpapi_organic"] = [r["job_key"] for r in recs("serpapi", "1")
                                   if not r.get("sponsored") and not r.get("group")]
    sets = {a: set(v) for a, v in have.items()}
    pairs = {f"{a}/{b}": len(sets[a] & sets[b]) for a, b in itertools.combinations(sets, 2)
             if {a, b} != {"serpapi", "serpapi_organic"}}
    main = [a for a in sets if a != "serpapi_organic"]
    in_all = set.intersection(*(sets[a] for a in main)) if main else set()
    union = set().union(*sets.values()) if sets else set()
    union = set().union(*(sets[a] for a in main)) if main else set()
    seen = {k: sum(1 for a in main if k in sets[a]) for k in union}
    return {"page1_keys": {a: len(v) for a, v in sets.items()}, "pairs": pairs, "in_all": sorted(in_all),
            "union": len(union), "found_by_n_apis": {n: sum(1 for v in seen.values() if v == n)
                                                     for n in range(1, len(main) + 1)},
            "job3_key_in_page1": {a: JOBS["3"]["job_key"] in sets[a] for a in sets}}


def discovered():
    """Bright Data: the job keys its discovery step found for jobs 1 and 2 (its error rows name each job it then
    failed to read), against the other APIs' page 1."""
    from parse import jk
    others = {a: set(keys(recs(a, "1"))) for a in APIS if a != "brightdata" and status(a, "1") == "answered"}
    out = {}
    for job in "12":
        for p in answers("brightdata", job):
            j = json.loads(p.read_text()).get("json")
            ks = [jk(g.get("url")) for g in (r.get("input") or {} for r in j or [] if isinstance(r, dict))] \
                if isinstance(j, list) else []
            ks = [k for k in ks if k]
            if ks:
                out[f"job {job}, {p.stem}"] = {"keys": len(set(ks)), "in_common": {a: len(set(ks) & v)
                                                                                   for a, v in others.items()}}
    return out


def summary():
    s = {"jobs": {job: {api: job_stats(api, job) for api in APIS} for job in JOBS}}
    s["median_seconds"] = {job: (statistics.median([r["seconds"] for r in rows.values() if r["status"] == "answered"])
                                 if any(r["status"] == "answered" for r in rows.values()) else None)
                           for job, rows in s["jobs"].items()}
    s["pages"] = {api: pages(api) for api in APIS}
    s["price"] = {api: price(api) for api in APIS}
    s["per_1000_calls"] = {api: per_call(api) for api in APIS}
    s["overlap"] = overlap()
    s["brightdata_discovered"] = discovered()
    return s


def table(s):
    lines = []
    for job, rows in s["jobs"].items():
        j = JOBS[job]
        med = s["median_seconds"][job]
        lines.append(f"\n### Job {job}: {j['title']}" + (f" (median {med:.1f} seconds)" if med else "") + "\n")
        if job in "12":
            lines += [f"| API | Answered | Seconds | Jobs | Fields given (of {len(FIELDS[job])}) | Missing | Full descriptions | Pages a search reaches | Per 1,000 jobs (best plan) |",
                      "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        else:
            lines += [f"| API | Answered | Seconds | Records | Fields given (of {len(FIELDS[job])}) | Missing | Per 1,000 calls (best plan) |",
                      "| --- | --- | --- | --- | --- | --- | --- |"]
        for api, r in rows.items():
            if r["status"] != "answered":
                lines.append(f"| {NAMES[api]} | {r['status']} | | | | | |" + (" | |" if job in "12" else ""))
                continue
            miss = ", ".join(f.replace("_", " ") for f in r["missing"]) or "none"
            if job in "12":
                p = s["pages"][api] or {}
                pg = p.get("pages")
                if job == "2" and p.get("new_jobs") is not None:
                    pg = f"{pg} ({p['new_jobs']} new jobs)"
                pr = s["price"][api]["per_1000_jobs"]
                n = f"{r['records']}" + (f" ({r['sponsored']} sponsored)" if r.get("sponsored") else "")
                lines.append(f"| {NAMES[api]} | yes | {r['seconds']:.1f} | {n} | {len(r['fields'])} | {miss} | "
                             f"{r['full_descriptions']} of {r['records']} | {pg} | "
                             f"{'$%.3f' % pr if pr is not None else 'pending'} |")
            else:
                pc = s["per_1000_calls"][api]
                lines.append(f"| {NAMES[api]} | yes | {r['seconds']:.1f} | {r['records']} | {len(r['fields'])} | {miss} | "
                             f"{'$%.2f' % pc if pc is not None else 'pending'} |")
    lines += ["\n### Price per 1,000 jobs, best public plan\n", "| API | Plan | Computation |", "| --- | --- | --- |"]
    for api, p in s["price"].items():
        lines.append(f"| {NAMES[api]} | {p['plan']} | {p['computation']} |")
    o = s["overlap"]
    names = {**NAMES, "serpapi_organic": "SerpApi (organic)"}
    lines += ["\n### Page 1 overlap (job keys in common)\n", "| Pair | Keys in common |", "| --- | --- |"]
    for pair, n in o["pairs"].items():
        a, b = pair.split("/")
        lines.append(f"| {names[a]} ({o['page1_keys'][a]}) / {names[b]} ({o['page1_keys'][b]}) | {n} |")
    return "\n".join(lines)


if __name__ == "__main__":
    s = summary()
    if sys.argv[1:] == ["json"]:
        (ROOT / "results" / "summary.json").write_text(json.dumps(s, indent=1, ensure_ascii=False))
        print("results/summary.json written")
    elif sys.argv[1:] == ["readme"]:
        print(table(s))
    else:
        print(table(s))
        for k in ("pages", "overlap", "brightdata_discovered"):
            print(f"\n## {k}\n" + json.dumps(s[k], indent=1))
        print("\n## coverage\n" + json.dumps({job: {a: r.get("coverage") for a, r in rows.items() if r.get("coverage")}
                                              for job, rows in s["jobs"].items()}, indent=1))
