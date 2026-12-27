"""Runs one job for the APIs named, one call at a time, items in inputs.json order:
    python3 bench/run.py P api [api ...]   # 10 profiles
    python3 bench/run.py S api [api ...]   # 3 people searches, the first page
    python3 bench/run.py T api [api ...]   # the posts of 3 people, the first page
    python3 bench/run.py C api [api ...]   # 10 company pages
    python3 bench/run.py J api [api ...]   # 5 job searches, the first page
    python3 bench/run.py geo               # LinkedIn geo ids of the places, through Unipile's location lookup
Each call is one attempt. Run again, an item that failed is attempted once more (never a third time), the items that
answered reused. Calls that read with the connected account wait PAUSE seconds between them. Each answer is kept in
raw/<api>/<job>/<item>-<attempt>.json, a line per call in results/calls.jsonl (no key, no answer)."""
import json, sys, time
from common import ROOT, RAW, INPUTS, save
from vendors import ALL, NOT_ASKED

PAUSE = 20
ITEMS = {"P": INPUTS["profiles"], "S": INPUTS["searches"], "T": INPUTS["posts_of"], "C": INPUTS["companies"],
         "J": INPUTS["jobs"]}
METHOD = {"P": "profile", "S": "people", "T": "posts", "C": "company", "J": "jobs"}
SIGNED_IN = {"lobstr": "PSTC", "unipile": "PSTCJ", "linkedapi": "PSTCJ", "linkup": "PSTCJ"}


def ok(api, a):
    """A call that answered with data."""
    if a is None or a.get("status") not in (200, 201):
        return False
    j = a.get("json")
    if isinstance(j, dict) and (j.get("error") or j.get("status") is False or j.get("success") is False):
        return False
    if api == "lobstr" and isinstance(j, dict) and j.get("status") != "succeeded":
        return False
    if api == "linkedapi":
        res = (j or {}).get("result") or {}
        comp = res.get("completion") or {}
        if res.get("workflowStatus") != "completed" or comp.get("success") is False:
            return False
    if a.get("run") and a["run"].get("status") != "SUCCEEDED":
        return False
    if isinstance(j, list) and j and all(isinstance(r, dict) and (r.get("error") or r.get("error_code")) for r in j):
        return False
    return True


def rows(api, job, j):
    """Records in the answer: 1 for a profile or a company, the list's length for a page."""
    if job in ("P", "C"):
        if api == "lobstr":
            return len(j.get("results") or [])
        if isinstance(j, list):
            return len([r for r in j if isinstance(r, dict) and not r.get("error")])
        return 1
    if api == "lobstr":
        return len(j.get("results") or [])
    return len(_first_list(j) or [])


def _first_list(x, depth=0):
    if isinstance(x, list):
        return x
    if not isinstance(x, dict) or depth > 4:
        return None
    for k in ("items", "results", "data", "completion", "result", "jobs", "posts", "people", "profiles", "elements"):
        if k in x:
            got = _first_list(x[k], depth + 1)
            if got is not None:
                return got
    return None


def attempts(api, job, key):
    return sorted((RAW / api / job).glob(f"{key}-*.json"), key=lambda p: p.name)


def log(row):
    row["at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    (ROOT / "results").mkdir(exist_ok=True)
    with open(ROOT / "results" / "calls.jsonl", "a") as f:
        f.write(json.dumps(row) + "\n")
    print(json.dumps(row), flush=True)


def provider_id(slug):
    """Unipile's posts route takes LinkedIn's internal id of the person, read from Unipile's own profile answer."""
    for p in sorted((RAW / "unipile" / "P").glob(f"{slug}-*.json"), reverse=True):
        j = json.loads(p.read_text()).get("json") or {}
        pid = j.get("provider_id") or j.get("id")
        if pid:
            return pid
    return None


def run(api, job):
    v = ALL[api]
    m = getattr(v, METHOD[job])
    if isinstance(m, str):
        log({"api": api, "job": job, "status": m})
        return
    first = True
    for n, item in enumerate(ITEMS[job], 1):
        key = item if isinstance(item, str) else f"{n:02d}"
        done = attempts(api, job, key)
        last = json.loads(done[-1].read_text()) if done else None
        if last is not None and ok(api, last):
            continue
        if len(done) >= 2:
            print(f"{api} {job} {key}: two attempts already, no third", flush=True)
            continue
        if job in SIGNED_IN.get(api, "") and not first:
            time.sleep(PAUSE)
        first = False
        a = m(item, provider_id(item)) if (api == "unipile" and job == "T") else m(item)
        save(api, job, f"{key}-{len(done) + 1}", a)
        good = ok(api, a)
        row = {"api": api, "job": job, "item": key, "attempt": len(done) + 1, "status": a.get("status"),
               "seconds": a.get("seconds"), "bytes": a.get("bytes"),
               "error": None if good else (a.get("text") or json.dumps(a.get("json")))[:300]}
        if not good and a.get("status") in (200, 201):
            row["status"] = f"{a.get('status')}, no data"
        if a.get("run"):
            row["apify"] = {k: a["run"].get(k) for k in ("status", "usageTotalUsd", "chargedEventCounts")}
        if a.get("snapshot_id") or a.get("polls"):
            row["async"] = {"id": a.get("snapshot_id") or a.get("workflow_id"), "polls": a.get("polls")}
        if good:
            row["rows"] = rows(api, job, a["json"])
            if api == "lobstr":
                row["credits"] = ((a["json"].get("cost") or {}).get("credits"))
        log(row)


def geo_ids():
    """One location lookup per place, through Unipile (it reads LinkedIn's own location box): written to inputs.json."""
    from vendors import unipile
    places = sorted({s["location"] for s in INPUTS["searches"] + INPUTS["jobs"]})
    out = dict(INPUTS["geo_ids"])
    for p in places:
        if p in out:
            continue
        a = unipile.locations(p)
        save("unipile", "geo", p.replace(",", "").replace(" ", "_"), a)
        items = (a.get("json") or {}).get("data") or []
        print(p, "->", [(i.get("id"), i.get("title") or i.get("name")) for i in items[:3]], flush=True)
        if items:
            out[p] = str(items[0].get("id"))
        time.sleep(5)
    INPUTS["geo_ids"] = out
    (ROOT / "inputs.json").write_text(json.dumps(INPUTS, indent=1, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    if sys.argv[1] == "geo":
        geo_ids()
        sys.exit()
    job, apis = sys.argv[1], sys.argv[2:]
    if not apis:
        sys.exit("name the APIs: one at a time on the connected account")
    for api in apis:
        run(api, job)
