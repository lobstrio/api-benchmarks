"""How many homes one search can reach: 3 of the searches (inputs.json `depth`: a large city, a medium one, a ZIP
code), each paged until the API stops (no next page, an empty page, a failed call) or 10 pages, whichever comes first;
distinct homes by their zpid. One attempt per call. Answers in raw/depth/ (never committed), the measure in
results/depth.json.
Usage: python3 depth.py [vendor,vendor]   then: python3 depth.py summary"""
import concurrent.futures, json, sys, time
import httpx
sys.path.insert(0, ".")
import common, parse, vendors

V = ["lobstr", "apify", "hasdata", "realtyapi", "openwebninja"]
MAX_PAGES = 10
# Apify: one run a search, up to 410 homes; a budget for the three, at the $0.0023 a home the Actor charges on Apify's
# free plan (its runs' chargedEventCounts; the account's usage lags behind its runs, so it is not what is counted).
APIFY_LIMIT, APIFY_BUDGET, APIFY_USD_A_HOME = 410, 1.70, 0.0023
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


def apify_usage():
    d = httpx.get("https://api.apify.com/v2/users/me/limits", params={"token": common.env()["APIFY_TOKEN"]},
                  timeout=30).json()["data"]
    return d["current"]["monthlyUsageUsd"]


def apify(s, left):
    """Apify has no pages: one run reads the search up to its resultsLimit, here 410 homes (the others' 10 pages of
    41), its charge capped by maxTotalChargeUsd at what is left of the budget. Asynchronous, polled; the run's own
    charge and the account's usage before and after are kept."""
    token = {"token": common.env()["APIFY_TOKEN"]}
    before = apify_usage()
    run = httpx.post("https://api.apify.com/v2/acts/maxcopell~zillow-scraper/runs", timeout=60,
                     params={**token, "maxTotalChargeUsd": round(left, 2)},
                     json={"searchUrls": [{"url": vendors.search_url(s)}], "resultsLimit": APIFY_LIMIT}).json()["data"]
    while run["status"] in ("READY", "RUNNING"):
        time.sleep(5)
        run = httpx.get(f"https://api.apify.com/v2/actor-runs/{run['id']}", params=token, timeout=60).json()["data"]
    items = httpx.get(f"https://api.apify.com/v2/datasets/{run['defaultDatasetId']}/items", params=token,
                      timeout=120).json()
    ids = [str(x["zpid"]) for x in items if isinstance(x, dict) and x.get("zpid")]
    after = apify_usage()
    meta = {"status": run["status"], "run_usd": run.get("usageTotalUsd"), "charged": run.get("chargedEventCounts"),
            "account_usd_before": before, "account_usd_after": after, "items": len(items)}
    common.save("depth", "apify", f"{s['id']}-run", meta)
    stop = "resultsLimit 410" if len(ids) >= APIFY_LIMIT else \
        ("end of the search" if run["status"] == "SUCCEEDED" else f"run {run['status'].lower()}")
    print(f"apify        {s['id']:12} {len(set(ids))} homes ({len(ids)} rows) in 1 run, ${len(ids) * APIFY_USD_A_HOME:.3f}, "
          f"stop: {stop}", flush=True)
    return {"homes": len(set(ids)), "rows": len(ids), "calls": 1, "stop": stop, "ids": ids, "usd": round(len(ids) * APIFY_USD_A_HOME, 4)}


def apify_all():
    out, spent = {}, 0.0
    for s in sorted(searches, key=lambda x: inp["depth"].index(x["id"]), reverse=True):  # smallest first
        if spent + APIFY_LIMIT * APIFY_USD_A_HOME > APIFY_BUDGET:
            print(f"apify        {s['id']:12} not run: it would pass the ${APIFY_BUDGET} budget", flush=True)
            continue
        out[s["id"]] = apify(s, APIFY_BUDGET - spent)
        spent += out[s["id"]]["usd"]
    (OUT / "apify.json").write_text(json.dumps(out))


def vendor(name):
    if name == "apify":
        return apify_all()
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
