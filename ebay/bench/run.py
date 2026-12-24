"""Runs one job for every API (or those named), one call at a time:
    python3 bench/run.py A_com [api ...]   # "lego 75192" on ebay.com, the first page
    python3 bench/run.py A_de [api ...]    # the same on ebay.de
    python3 bench/run.py B [api ...]       # one listing (inputs.json `listing`, from lobstr.io's A_com answer)
    python3 bench/run.py C [api ...]       # seller omaha-bricks: its profile, then its feedback's first page
    python3 bench/run.py C_all [api ...]   # every page of its feedback, where the whole crawl costs under $1
    python3 bench/run.py D [api ...]       # sold listings, "lego 75192", ebay.com, the last 30 days: the first page
Each call is one attempt. Run again, a step that failed is attempted once more (never a third time), the steps that
answered reused. Each answer is kept in raw/<api>/<job>/<step>-<attempt>.json, a line per call in results/calls.jsonl
(no key, no answer)."""
import json, sys, time
from common import ROOT, RAW, save
from vendors import ALL, INPUTS
import parse

STEPS = {"A_com": ["search"], "A_de": ["search"], "B": ["listing"], "C": ["profile", "feedback"],
         "C_all": ["feedback_all"], "D": ["sold"]}
PAGED = {"lobstr"}  # C_all is a page after page crawl, each answer's next followed


def ok(api, a):
    """A call that answered with data: a 2xx answer, no error in its body, and for Apify a run that succeeded."""
    if a is None or a.get("status") not in (200, 201):
        return False
    j = a.get("json")
    if isinstance(j, dict) and (j.get("error") or j.get("status") is False or j.get("success") is False
                                or j.get("ok") is False):
        return False
    if a.get("run") and a["run"].get("status") != "SUCCEEDED":
        return False
    if isinstance(j, list) and j and all(isinstance(r, dict) and r.get("error") for r in j):  # Bright Data error records
        return False
    if isinstance(j, dict) and isinstance(j.get("results"), list) and j["results"] and \
            isinstance(j["results"][0], dict) and j["results"][0].get("status_code") not in (None, 200):  # Oxylabs
        return False
    return True


def attempts(api, job, step):
    return sorted((RAW / api / job).glob(f"{step}-*.json"), key=lambda p: p.name)


def log(row):
    row["at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    (ROOT / "results").mkdir(exist_ok=True)
    with open(ROOT / "results" / "calls.jsonl", "a") as f:
        f.write(json.dumps(row) + "\n")
    print(json.dumps(row), flush=True)


def one(api, job, step, key, n_done, a):
    """Keeps an answer and logs its call; True when it answered with data."""
    save(api, job, f"{key}-{n_done + 1}", a)
    good = ok(api, a)
    row = {"api": api, "job": job, "step": key, "attempt": n_done + 1, "status": a.get("status"),
           "seconds": a.get("seconds"), "bytes": a.get("bytes"),
           "error": None if good else (a.get("text") or json.dumps(a.get("json")))[:300]}
    if not good and a.get("status") in (200, 201):
        row["status"] = f"{a.get('status')}, no data"
    if a.get("run"):
        row["apify"] = {k: a["run"].get(k) for k in ("status", "usageTotalUsd", "chargedEventCounts")}
    if a.get("snapshot_id") or a.get("polls"):
        row["brightdata"] = {"snapshot_id": a.get("snapshot_id"), "polls": a.get("polls")}
    if good:
        row["rows"] = parse.count(api, step, a["json"])
    log(row)
    return good


def run_paged(api, job):
    v, J, prev, n = ALL[api], INPUTS["jobs"][job], None, 1
    while n <= 60:
        key = f"page-{n:02d}"
        done = attempts(api, job, key)
        last = json.loads(done[-1].read_text()) if done else None
        if last is not None and ok(api, last):
            prev, n = last, n + 1
            continue
        if len(done) >= 2:
            print(f"{api} {job} {key}: two attempts already, no third", flush=True)
            return
        a = v.feedback_all(J, prev)
        if a is None:  # no next page
            return
        if not one(api, job, "feedback_all", key, len(done), a):
            return
        prev, n = a, n + 1


def run(api, job):
    if job == "C_all" and api in PAGED:
        return run_paged(api, job)
    v, J = ALL[api], INPUTS["jobs"][job]
    for step in STEPS[job]:
        done = attempts(api, job, step)
        last = json.loads(done[-1].read_text()) if done else None
        if last is not None and ok(api, last):
            continue
        m = getattr(v, step)
        if isinstance(m, str):  # not offered, or in another step's call
            if not any(json.loads(l).get("api") == api and json.loads(l).get("job") == job and
                       json.loads(l).get("step") == step for l in _calls()):
                log({"api": api, "job": job, "step": step, "status": m})
            continue
        if len(done) >= 2:
            print(f"{api} {job} {step}: two attempts already, no third", flush=True)
            continue
        one(api, job, step, step, len(done), m(J))


def _calls():
    p = ROOT / "results" / "calls.jsonl"
    return [l for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


if __name__ == "__main__":
    job, apis = sys.argv[1], sys.argv[2:] or list(ALL)
    if job == "B" and not INPUTS.get("listing"):
        sys.exit("inputs.json has no listing yet: run A_com for lobstr first, then set it")
    for api in apis:
        run(api, job)
