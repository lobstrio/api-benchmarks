"""Runs one job for the APIs named, one call at a time, items in inputs.json order:
    python3 bench/run.py P api [api ...]   # 10 profiles
    python3 bench/run.py T api [api ...]   # the posts of 3 profiles, the first page
    python3 bench/run.py C api [api ...]   # the comments of 3 posts, the first page
    python3 bench/run.py H api [api ...]   # 3 searches of posts by a word, the first page
    python3 bench/run.py F api [api ...]   # the followers of 3 profiles, the first page (connected account)
Each call is one attempt. Run again, an item that failed is attempted once more (never a third time), the items that
answered reused. Calls that read with the connected account wait PAUSE seconds between them. Each answer is kept in
raw/<api>/<job>/<item>-<attempt>.json, a line per call in results/calls.jsonl (no key, no answer)."""
import json, sys, time
from common import ROOT, RAW, INPUTS, save
from vendors import ALL

PAUSE = 20
ITEMS = {"P": INPUTS["profiles"], "T": INPUTS["posts_of"], "C": INPUTS["comments_of"], "H": INPUTS["searches"],
         "F": INPUTS["followers_of"]}
METHOD = {"P": "profile", "T": "posts", "C": "comments", "H": "search", "F": "followers"}
SIGNED_IN = {"lobstr": "F", "unipile": "PTCHF"}


def ok(api, a):
    """A call that answered with data."""
    if a is None or a.get("status") not in (200, 201):
        return False
    j = a.get("json")
    if isinstance(j, dict) and (j.get("error") or j.get("status") is False or j.get("success") is False):
        return False
    if api == "lobstr" and isinstance(j, dict) and j.get("status") != "succeeded":
        return False
    if a.get("run") and a["run"].get("status") != "SUCCEEDED":
        return False
    if isinstance(j, list) and j and all(isinstance(r, dict) and (r.get("error") or r.get("error_code")) for r in j):
        return False
    return True


def key_of(item, n):
    return item if isinstance(item, str) else item.get("shortcode") or f"{n:02d}"


def attempts(api, job, key):
    return sorted((RAW / api / job).glob(f"{key}-*.json"), key=lambda p: p.name)


def log(row):
    row["at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    (ROOT / "results").mkdir(exist_ok=True)
    with open(ROOT / "results" / "calls.jsonl", "a") as f:
        f.write(json.dumps(row) + "\n")
    print(json.dumps(row), flush=True)


def run(api, job):
    v = ALL[api]
    m = getattr(v, METHOD[job])
    if isinstance(m, str):
        log({"api": api, "job": job, "status": m})
        return
    first = True
    for n, item in enumerate(ITEMS[job], 1):
        key = key_of(item, n)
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
        try:
            a = m(item)
        except Exception as e:  # an input this API needs could not be built (no id in its own P answer)
            a = {"status": None, "seconds": 0, "bytes": 0, "json": None, "text": f"input: {type(e).__name__}: {e}"}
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
            row["async"] = {"id": a.get("snapshot_id"), "polls": a.get("polls")}
        if good and api == "lobstr":
            row["records"] = len(a["json"].get("results") or [])
            row["credits"] = (a["json"].get("cost") or {}).get("credits")
        log(row)


if __name__ == "__main__":
    job, apis = sys.argv[1], sys.argv[2:]
    if not apis:
        sys.exit("name the APIs: one at a time on the connected account")
    for api in apis:
        run(api, job)
