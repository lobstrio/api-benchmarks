"""Runs the 10 searches of inputs.json on every API, one attempt per call, no retry. The APIs run side by side (one
thread each), each going through the searches one at a time in the same drawn order, so that every API meets a search
at about the same moment. An answer already on disk is not asked again (a run can be resumed), unless it was refused
for our own account (common.void).
Usage: python3 run.py [how many searches] [vendor,vendor]"""
import concurrent.futures, datetime, json, random, sys
sys.path.insert(0, ".")
import common, vendors

# lobstr.io and the APIs that sell this search as listing records (README, Who). Scrapingdog's adapter stays in
# vendors.py, out of the run: its account had no credits left.
V = ["lobstr", "serpapi", "searchapi", "scraperapi", "reefapi", "apify"]
n = int(sys.argv[1]) if len(sys.argv) > 1 else None
only = sys.argv[2].split(",") if len(sys.argv) > 2 else V
searches = common.inputs()["searches"]
random.Random("2026-12-28").shuffle(searches)
searches = searches[:n] if n else searches


def vendor(name):
    for i, s in enumerate(searches):
        p = common.RAW / name / "search" / f"{s['id']}.json"
        if p.exists() and not common.void(json.loads(p.read_text())):
            continue
        at = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        a = vendors.ALL[name].search(s)
        a["at"] = at
        common.save(name, "search", s["id"], a)
        print(f"{name:11} {i:2} {s['id']:34} status={a['status']} {a['seconds']}s err={(a['text'] or '')[:80]}", flush=True)


with concurrent.futures.ThreadPoolExecutor(len(only)) as pool:
    list(pool.map(vendor, only))
