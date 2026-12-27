"""Runs the searches of inputs.json on every vendor, one attempt per call. Vendors run side by side (one thread each),
each going through the searches one at a time in the same drawn order, so that every vendor meets a search at about
the same moment. An answer already on disk is not asked again (a run can be resumed).
Usage: python3 run.py [how many searches] [vendor,vendor]"""
import concurrent.futures, datetime, json, random, sys
sys.path.insert(0, ".")
import common, vendors

# lobstr.io, the two names that lead the market for this operation, and Google's own API as the reference (report.py).
V = ["lobstr", "apify", "serpapi", "serper", "searchapi", "hasdata", "google"]
n = int(sys.argv[1]) if len(sys.argv) > 1 else None
only = sys.argv[2].split(",") if len(sys.argv) > 2 else V
searches = common.inputs()["searches"]
random.Random("2026-12-27").shuffle(searches)
searches = searches[:n] if n else searches


def vendor(name):
    for i, s in enumerate(searches):
        p = common.RAW / name / "search" / f"{s['id']}.json"
        # An answer on disk is kept, unless it was refused for our own account (no credits): that one is asked again.
        if p.exists() and not common.void(json.loads(p.read_text())):
            continue
        at = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        a = getattr(vendors.ALL[name], "search")(s)
        a["at"] = at
        common.save(name, "search", s["id"], a)
        print(f"{name:12} {i:3} {s['id']:36} status={a['status']} {a['seconds']}s err={(a['text'] or '')[:80]}", flush=True)


with concurrent.futures.ThreadPoolExecutor(len(only)) as pool:
    list(pool.map(vendor, only))
