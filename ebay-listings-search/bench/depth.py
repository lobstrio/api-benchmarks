"""How far one search goes: 3 of the searches, each paged from its first page until the API stops (no next page, an
empty page or a failed call, one attempt each) or 10 pages, whichever comes first. Distinct listings by their eBay item
number. Writes raw/depth/<vendor>-<search>.json (never committed), and with `summary`, results/depth.json: per API,
the mean of the distinct listings and of the calls over the searches whose first page answered.
Apify is left out: its Actor takes no page, and one run reading 10 of eBay's pages (600 rows) costs $1.82, over this
test's $1 cap for a depth search.
Usage: python3 depth.py <search id> <vendor,vendor>   then   python3 depth.py summary"""
import json, sys, time
sys.path.insert(0, ".")
import common, parse, vendors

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
