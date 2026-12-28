"""How many products one search can reach: the 3 depth searches of inputs.json, paged until the API stops (no
product, no next page, a page that brings no new product) or 10 pages, whichever comes first; the distinct products by
ASIN, and the calls it took. One thread per API, the searches one after the other. Writes
raw/depth/<vendor>-<search>.json (never committed); `python3 depth.py summary` writes results/depth.json.
Apify is left out: its account's monthly usage was used up by the run (README).
Usage: python3 depth.py [vendor,vendor] | summary"""
import concurrent.futures, json, sys, time
sys.path.insert(0, ".")
import common, parse, vendors

OUT = common.RAW / "depth"
OUT.mkdir(parents=True, exist_ok=True)
PAGED = ["lobstr", "rainforest", "serpapi", "scraperapi", "hasdata", "rapidapi"]
MAX_PAGES = 10


def has_next(v, a, n):
    j = a.get("json") if isinstance(a.get("json"), dict) else {}
    if v == "lobstr":
        return bool(j.get("next"))
    if v == "rainforest":
        p = j.get("pagination") or {}
        return bool(p.get("next_page_link")) and (p.get("total_pages") or 0) > n
    if v == "serpapi":
        return bool((j.get("serpapi_pagination") or {}).get("next"))
    if v == "scraperapi":
        return bool(j.get("next_pages"))
    if v == "hasdata":
        return bool((j.get("pagination") or {}).get("nextPageUrl"))
    return True  # rapidapi: no next link in its answer; it stops on an empty page


def busy(a):
    return a.get("status") == 429 and "concurren" in str(a.get("json") or a.get("text") or "").lower()


def depth(v, s):
    ids, pages, log, prev = [], 0, [], None
    for n in range(1, MAX_PAGES + 1):
        for _ in range(20):
            a = vendors.ALL[v].page(s, n, prev)
            if not a or not busy(a):
                break
            time.sleep(3)
        if not a:
            break
        pages += 1
        got = parse.products(v, a)[0] if a.get("status") in (200, 201) else []
        new = [x for x in got if x not in ids]
        log.append({"page": n, "status": a.get("status"), "seconds": a.get("seconds"), "products": len(got),
                    "new": len(new), "void": common.void(a)})
        ids += new
        if not new or not has_next(v, a, n):
            break
        prev = a
    return {"ids": ids, "pages": pages, "log": log}


def vendor(v):
    for sid in common.inputs()["depth"]:
        f = OUT / f"{v}-{sid}.json"
        if f.exists():
            continue
        s = next(x for x in common.inputs()["searches"] if x["id"] == sid)
        t = time.time()
        d = depth(v, s)
        f.write_text(json.dumps(d))
        print(f"{v:11} {sid:18} {len(d['ids'])} products in {d['pages']} calls, {time.time() - t:.0f} s "
              f"{[(x['status'], x['products'], x['new']) for x in d['log']]}", flush=True)


if len(sys.argv) > 1 and sys.argv[1] == "summary":
    out = {}
    for f in sorted(OUT.glob("*.json")):
        v, sid = f.stem.split("-", 1)
        d = json.loads(f.read_text())
        out.setdefault(v, {"searches": {}})["searches"][sid] = {"products": len(d["ids"]), "calls": d["pages"],
                                                               "pages": d["log"]}
    for v in out.values():
        xs = v["searches"].values()
        v["mean_products"] = round(sum(x["products"] for x in xs) / len(xs), 1)
        v["mean_calls"] = round(sum(x["calls"] for x in xs) / len(xs), 1)
    (common.ROOT / "results" / "depth.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({v: (d["mean_products"], d["mean_calls"]) for v, d in out.items()}))
    sys.exit()

only = sys.argv[1].split(",") if len(sys.argv) > 1 else PAGED
with concurrent.futures.ThreadPoolExecutor(len(only)) as pool:
    list(pool.map(vendor, only))
