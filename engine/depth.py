"""How far one search goes: the depth searches of inputs.json (`depth`), each paged from its first page until the API
stops (no next page, an empty page, a failed call, a call refused for our own account; one attempt each) or
DEPTH_PAGES pages, whichever comes first. An API whose depth is one run (an Apify Actor: depth(s, left) in its adapter)
runs once a search, while its budget leaves room for one more run (spec.API depth_budget). One thread per API, the
searches one after the other; a search already on disk is not asked again. Each page's answer in
raw/depth/<api>/<search>-<page>.json, the search's paging in raw/depth/<api>-<search>.json (never committed);
summary() makes results/depth.json of them (engine.report writes it).
--dry sends nothing and reads no key: it prints the requests of the first search (two pages: the first answered by the
run's answer on disk, the second by an empty page), one JSON line each.
Usage: python3 -m engine depth <op> [api,api] [--search <id>] [--dry]"""
import concurrent.futures, json, sys, time
from engine import http, spec
from engine.run import ask


def paged(op, name, s):
    adapter = op.adapter(name)
    api = op.apis.get(name)
    most = (api.depth_pages if api and api.depth_pages else op.DEPTH_PAGES)
    ids, seen, log, prev, stop = [], set(), [], None, f"{most} pages"
    for n in range(1, most + 1):
        a, _ = ask(lambda: adapter.page(s, n, prev))
        if a is None:
            stop = "no next page"
            break
        http.save(f"depth/{name}/{s['id']}-{n}.json", a)
        got = [r["id"] for r in spec.read(adapter, a) if r.get("id")]
        new = [x for x in dict.fromkeys(got) if x not in seen]
        log.append({"page": n, "status": a["status"], "seconds": a["seconds"], op.UNIT: len(set(got)), "new": len(new)})
        ids += got
        seen.update(got)
        if http.void(a):
            log[-1]["void"], stop = True, "refused for our own account"
            break
        if not http.ok(a):
            log[-1]["error"], stop = (a["text"] or str(a["json"]))[:200], f"status {a['status']}"
            break
        if not got:
            stop = "empty page"
            break
        if op.DEPTH_STOP_ON_REPEAT and not new:
            stop = "no new record"
            break
        prev = a
    return {"ids": ids, "calls": len(log), "stop": stop, "log": log}


def spent(d):
    return sum(x.get("usd") or 0 for x in d.get("log") or [])


def api(op, name, searches, most=None):
    adapter = op.adapter(name)
    a = op.apis.get(name)
    budget, per_run = (a.depth_budget if a and a.depth_budget else (None, None))
    if a and a.depth_reverse:
        searches = list(reversed(searches))
    searches = searches[:most]
    usd = 0.0
    for s in searches:
        f = op.raw / "depth" / f"{name}-{s['id']}.json"
        if http.DRY is None and f.exists():
            usd += spent(json.loads(f.read_text()))
            continue
        http.TAG = {"api": name, "search": s["id"]}
        t = time.time()
        if hasattr(adapter, "depth"):
            if budget is not None and usd + per_run > budget:
                print(f"{name:14} {s['id']}: not run, ${usd:.2f} spent, one more run could pass ${budget}", flush=True)
                continue
            http.QUEUE = []
            d = adapter.depth(s, None if budget is None else budget - usd)
        else:
            run = op.raw / name / "search" / f"{s['id']}.json"
            http.QUEUE = [json.loads(run.read_text())] if http.DRY is not None and run.exists() else []
            d = paged(op, name, s)
        usd += spent(d)
        if http.DRY is None:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(d))
            print(f"{name:14} {s['id']}: {len(set(d['ids']))} {op.UNIT} ({len(d['ids'])} rows) in {d['calls']} calls, "
                  f"stop: {d['stop']}, {time.time() - t:.0f} s", flush=True)


def main(args):
    dry = "--dry" in args
    sid = args[args.index("--search") + 1] if "--search" in args else None
    args = [a for i, a in enumerate(args) if a not in ("--dry", "--search") and (i == 0 or args[i - 1] != "--search")]
    op = spec.load(args[0], depth=True)
    only = args[1].split(",") if len(args) > 1 else [v for v in op.apis if hasattr(op.adapter(v), "page")
                                                     or hasattr(op.adapter(v), "depth")]
    searches = [op.search(x) for x in ([sid] if sid else op.depth_ids())]
    if dry:
        http.DRY = []
        for name in only:
            api(op, name, searches, most=1)
        print("\n".join(json.dumps(r) for r in http.DRY))
        return
    with concurrent.futures.ThreadPoolExecutor(len(only)) as pool:
        list(pool.map(lambda name: api(op, name, searches), only))


def summary(op):
    """results/depth.json, from raw/depth/: per API, each depth search's distinct records, rows (repeats included),
    calls, why it stopped and its pages (DEPTH_JSON says which), and their mean (over the searches whose first page
    answered: a first page that failed measures availability, which run.py counts, not depth)."""
    cfg = {**spec.DEFAULTS["DEPTH_JSON"], **op.DEPTH_JSON}
    found = {}
    for f in sorted((op.raw / "depth").glob("*.json")):
        if "-" in f.stem:
            v, sid = f.stem.split("-", 1)
            if sid in op.depth_ids():
                found.setdefault(v, {})[sid] = json.loads(f.read_text())
        elif f.stem in op.apis:  # one file for all the searches of an API (zillow-homes-search, 28 December 2026)
            found.setdefault(f.stem, {}).update(json.loads(f.read_text()))
    names = [v for v in op.apis if v in found] if cfg["order"] == "apis" else list(found)
    out = {}
    for v in names:
        full = {}
        for sid, d in found[v].items():
            calls = d.get("calls", d.get("pages"))
            full[sid] = {"unit": len(set(d["ids"])), "rows": len(d["ids"]), "calls": calls,
                         "stop": d.get("stop") or (f"{op.DEPTH_PAGES} pages" if calls >= op.DEPTH_PAGES else None),
                         "pages": d.get("log")}
        out[v] = {"searches": {sid: {(op.UNIT if k == "unit" else k): x[k] for k in cfg["fields"]} for sid, x in full.items()}}
        kept = list(full)
        if cfg["first_page_failed"]:
            kept = [sid for sid, x in full.items() if x["pages"] and x["pages"][0]["status"] in (200, 201)]
            out[v]["first_page_failed"] = [sid for sid in full if sid not in kept]
        xs = [full[sid] for sid in kept]
        for k in cfg["means"]:
            out[v][f"mean_{op.UNIT if k == 'unit' else k}"] = round(sum(x[k] for x in xs) / len(xs), 1) if xs else None
    return out


if __name__ == "__main__":
    main(sys.argv[1:])
