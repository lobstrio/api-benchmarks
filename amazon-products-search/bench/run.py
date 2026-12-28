"""Runs the 10 searches of inputs.json on every API, one attempt per call, first page only. APIs run side by side
(one thread each), each going through the searches one at a time in the same drawn order, so that every API meets a
search at about the same moment. An answer already on disk is not asked again (a run can be resumed), unless it was
refused for our own account (common.void): that one is asked again, and so is a call refused because the plan's
calls at a time were in progress (lobstr.io's key is shared by other runs), after a few seconds.
Usage: python3 run.py [how many searches] [vendor,vendor]"""
import concurrent.futures, datetime, json, random, sys, time
sys.path.insert(0, ".")
import common, vendors

V = list(vendors.ALL)
n = int(sys.argv[1]) if len(sys.argv) > 1 else None
only = sys.argv[2].split(",") if len(sys.argv) > 2 else V
searches = common.inputs()["searches"]
random.Random("2026-12-28").shuffle(searches)
searches = searches[:n] if n else searches


def busy(a):
    return a.get("status") == 429 and "concurren" in str(a.get("json") or a.get("text") or "").lower()


def vendor(name):
    for i, s in enumerate(searches):
        p = common.RAW / name / "search" / f"{s['id']}.json"
        if p.exists() and not common.void(json.loads(p.read_text())):
            continue
        for _ in range(20):
            at = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
            a = vendors.ALL[name].search(s)
            if not busy(a):
                break
            time.sleep(3)
        a["at"] = at
        common.save(name, "search", s["id"], a)
        print(f"{name:11} {i:2} {s['id']:22} status={a['status']} {a['seconds']}s err={(a['text'] or '')[:80]}", flush=True)


with concurrent.futures.ThreadPoolExecutor(len(only)) as pool:
    list(pool.map(vendor, only))
