"""How many homes one search can reach: 3 of the searches (inputs.json `depth`: a large city, a medium one, a ZIP
code), each paged until the API stops (no next page, an empty page, a failed call) or 10 pages, whichever comes first;
distinct homes by their zpid. One attempt per call. Answers in raw/depth/ (never committed), the measure in
results/depth.json.
Usage: python3 depth.py [vendor,vendor]   then: python3 depth.py summary"""
import concurrent.futures, json, sys
sys.path.insert(0, ".")
import common, parse, vendors

V = ["lobstr", "hasdata", "realtyapi", "openwebninja"]
MAX_PAGES = 10
OUT = common.RAW / "depth"
inp = common.inputs()
searches = [s for s in inp["searches"] if s["id"] in inp["depth"]]


def one(name, s):
    ids, pages, prev, stop = [], 0, None, "10 pages"
    for n in range(1, MAX_PAGES + 1):
        a = vendors.ALL[name].page(s, n, prev)
        if a is None:
            stop = "no next page"
            break
        common.save("depth", name, f"{s['id']}-{n}", a)
        pages += 1
        got = [h["id"] for h in parse.homes(name, a)]
        if a["status"] not in (200, 201):
            stop = f"status {a['status']}"
            break
        if not got:
            stop = "empty page"
            break
        ids += got
        prev = a
    print(f"{name:12} {s['id']:12} {len(set(ids))} homes ({len(ids)} rows) in {pages} calls, stop: {stop}", flush=True)
    return {"homes": len(set(ids)), "rows": len(ids), "calls": pages, "stop": stop, "ids": ids}


def vendor(name):
    out = {s["id"]: one(name, s) for s in searches}
    (OUT / f"{name}.json").parent.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(out))


if len(sys.argv) > 1 and sys.argv[1] == "summary":
    res = {}
    for name in V:
        f = OUT / f"{name}.json"
        if not f.exists():
            continue
        d = json.loads(f.read_text())
        res[name] = {"searches": {k: {x: v[x] for x in ("homes", "rows", "calls", "stop")} for k, v in d.items()},
                     "mean_homes": round(sum(v["homes"] for v in d.values()) / len(d), 1),
                     "mean_calls": round(sum(v["calls"] for v in d.values()) / len(d), 1)}
    (common.ROOT / "results" / "depth.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({v: (r["mean_homes"], r["mean_calls"]) for v, r in res.items()}))
    sys.exit()

only = sys.argv[1].split(",") if len(sys.argv) > 1 else V
with concurrent.futures.ThreadPoolExecutor(len(only)) as pool:
    list(pool.map(vendor, only))
