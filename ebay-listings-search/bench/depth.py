"""How far one search goes: 3 of the searches, each paged from its first page until the API stops (no next page, an
empty page or a failed call, one attempt each) or 10 pages, whichever comes first. Distinct listings by their eBay item
number. Writes raw/depth/<vendor>-<search>.json (never committed), and with `summary`, results/depth.json: per API,
the mean of the distinct listings and of the calls over the searches whose first page answered.
Apify's Actor takes no page: one run per search, its run settings (detailedItems off) with maxItems 600, eBay's 10
pages of 60 (the others' cap), counted as one call. A run costs about $1.82 (600 rows at $0.003, $0.02 a run): `apify`
runs the depth searches in their order while the cost of its runs so far, read from each run's own charged events,
leaves room for one more under APIFY_BUDGET.
Usage: python3 depth.py <search id> <vendor,vendor>   or   python3 depth.py apify   then   python3 depth.py summary"""
import json, sys, time
sys.path.insert(0, ".")
import common, parse, vendors
from common import call, env

SEARCHES = ["pokemon-charizard-card", "honda-civic-brake-pads", "canon-ae-1-film-camera"]
MAX_PAGES = 10
OUT = common.RAW / "depth"
OUT.mkdir(parents=True, exist_ok=True)


def _more(vendor, j):
    """Whether the answer says there is a page after it."""
    j = j if isinstance(j, dict) else {}
    if vendor == "serpapi":
        return bool((j.get("serpapi_pagination") or {}).get("next"))
    if vendor == "searchapi":
        return bool((j.get("pagination") or {}).get("next"))
    if vendor == "scraperapi":
        return bool(j.get("next_pages"))
    if vendor == "reefapi":
        return bool(((j.get("meta") or {}).get("pagination") or {}).get("has_more"))
    return False


def page_through(vendor, s):
    ids, calls, log = [], 0, []
    nxt = {"query": s["query"], "country": "US"}
    for n in range(1, MAX_PAGES + 1):
        if vendor == "lobstr":
            a = vendors.lobstr._run(nxt)
        else:
            a = vendors.ALL[vendor].page(s, n)
        calls += 1
        got = parse.listings(vendor, a["json"]) if a["status"] in (200, 201) else []
        ids += [r["id"] for r in got if r["id"]]
        log.append({"page": n, "status": a["status"], "seconds": a["seconds"], "listings": len(got)})
        if a["status"] not in (200, 201):
            log[-1]["error"] = (a["text"] or str(a["json"]))[:200]
        if common.void(a):
            log[-1]["void"] = True
            break
        if not got:
            break
        if vendor == "lobstr":
            nx = (a["json"] or {}).get("next")
            if not nx:
                break
            nxt = nx["options"]
        elif not _more(vendor, a["json"]):
            break
    return ids, calls, log


APIFY_BUDGET = 4.80  # dollars, on the key of this depth
APIFY_PRICES = {"fast-item": 0.003, "apify-actor-start": 0.02}  # the Actor's events, the free plan's prices
APIFY_RUN = 600 * 0.003 + 0.02


def apify_cost(charged):
    return round(sum(APIFY_PRICES.get(e, 0) * n for e, n in (charged or {}).items()), 4)


def apify_depth(s):
    """One run of the Actor, waited for, then its rows read: distinct item numbers."""
    tok = {"token": env()["APIFY_TOKEN"]}
    t0 = time.perf_counter()
    a = call("POST", f"https://api.apify.com/v2/acts/{vendors.apify.ACTOR}/runs", timeout=120,
             params={**tok, "maxTotalChargeUsd": 1.85, "waitForFinish": 60},
             json={"searchQuery": s["query"], "maxItems": 600, "detailedItems": False})
    run = (a["json"] or {}).get("data") or {}
    while run.get("status") in ("READY", "RUNNING") and time.perf_counter() - t0 < 1800:
        r = call("GET", f"https://api.apify.com/v2/actor-runs/{run['id']}", params={**tok, "waitForFinish": 60}, timeout=120)
        run = (r["json"] or {}).get("data") or run
    items = []
    if run.get("defaultDatasetId"):
        d = call("GET", f"https://api.apify.com/v2/datasets/{run['defaultDatasetId']}/items", params={**tok, "format": "json"},
                 timeout=300)
        items = d["json"] if isinstance(d["json"], list) else []
    got = parse.listings("apify", items)
    # A run's charged events can trail its rows for a few seconds after it ends (417 of 600 on the first read here):
    # read the run again until they count its rows.
    for _ in range(12):
        if (run.get("chargedEventCounts") or {}).get("fast-item", 0) >= len(items) or not run.get("id"):
            break
        time.sleep(5)
        r = call("GET", f"https://api.apify.com/v2/actor-runs/{run['id']}", params=tok, timeout=60)
        run = (r["json"] or {}).get("data") or run
    log = {"page": 1, "status": 200 if run.get("status") == "SUCCEEDED" and got else run.get("status") or a["status"],
           "seconds": round(time.perf_counter() - t0, 3), "listings": len(got), "run_id": run.get("id"),
           "run_status": run.get("status"), "charged": run.get("chargedEventCounts"),
           "usd": apify_cost(run.get("chargedEventCounts"))}
    if not got:
        log["error"] = (run.get("statusMessage") or a["text"] or str(a["json"]))[:200]
    return [r["id"] for r in got if r["id"]], 1, [log]


if sys.argv[1] == "apify":
    spent = 0.0
    for sid in SEARCHES:
        f = OUT / f"apify-{sid}.json"
        if f.exists():
            spent += json.loads(f.read_text())["log"][0].get("usd") or 0
            continue
        if spent + APIFY_RUN > APIFY_BUDGET:
            print(f"apify      {sid}: not run, ${spent:.2f} spent, one more run would pass ${APIFY_BUDGET}", flush=True)
            continue
        ids, calls, log = apify_depth(next(x for x in common.inputs()["searches"] if x["id"] == sid))
        f.write_text(json.dumps({"ids": ids, "calls": calls, "log": log}))
        spent += log[0]["usd"]
        print(f"apify      {sid}: {len(set(ids))} listings ({len(ids)} rows) in 1 run, {log[0]['seconds']:.0f} s, "
              f"{log[0]['run_status']}, ${log[0]['usd']} (charged {log[0]['charged']}); ${spent:.2f} spent", flush=True)
    sys.exit()

if sys.argv[1] == "summary":
    out = {}
    for f in sorted(OUT.glob("*.json")):
        v, sid = f.stem.split("-", 1)
        d = json.loads(f.read_text())
        out.setdefault(v, {"searches": {}})["searches"][sid] = {"listings": len(set(d["ids"])), "rows": len(d["ids"]),
                                                               "calls": d["calls"], "pages": d["log"]}
    for v in out.values():
        # A search whose first page failed measures availability (run.py counts it), not depth: left out of the mean.
        xs = [x for x in v["searches"].values() if x["pages"][0]["status"] in (200, 201)]
        v["first_page_failed"] = [sid for sid, x in v["searches"].items() if x["pages"][0]["status"] not in (200, 201)]
        v["mean_listings"] = round(sum(x["listings"] for x in xs) / len(xs), 1) if xs else None
        v["mean_calls"] = round(sum(x["calls"] for x in xs) / len(xs), 1) if xs else None
    (common.ROOT / "results" / "depth.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({v: (d["mean_listings"], d["mean_calls"]) for v, d in out.items()}))
    sys.exit()

s = next(x for x in common.inputs()["searches"] if x["id"] == sys.argv[1])
for name in sys.argv[2].split(","):
    t = time.time()
    ids, calls, log = page_through(name, s)
    (OUT / f"{name}-{s['id']}.json").write_text(json.dumps({"ids": ids, "calls": calls, "log": log}))
    print(f"{name:10} {s['id']}: {len(set(ids))} listings ({len(ids)} rows) in {calls} calls, {time.time() - t:.0f} s "
          f"{[(p['status'], p['listings']) for p in log]}", flush=True)
