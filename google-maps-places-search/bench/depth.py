"""How many places one search can reach: page until the API stops (Google, SerpApi, lobstr.io; Apify through one
search URL, which it caps at 300). Writes raw/depth/<vendor>-<search>.json (never committed)."""
import json, sys, time
import httpx
sys.path.insert(0, ".")
import common, google
from vendors import ll

k = common.env()
OUT = common.RAW / "depth"
OUT.mkdir(parents=True, exist_ok=True)


def lobstr(s):
    ids, pages, options = [], 0, {"query": s["query"], "near": {"lat": s["lat"], "lng": s["lng"]}, "zoom": s["zoom"],
                                  "language": "en", "country": "us"}
    while pages < 25:
        r = httpx.post("https://api.lobstr.io/v2/run", headers={"Authorization": f"Bearer {k['LOBSTR_API_KEY']}"},
                       json={"source": "google_maps", "operation": "places/search", "options": options}, timeout=120).json()
        pages += 1
        ids += [x["id"] for x in r.get("results") or []]
        nxt = r.get("next")
        if not nxt or not r.get("results"):
            break
        options = nxt["options"]
    return ids, pages


def google_api(s):
    ids, pages, token = [], 0, None
    while pages < 10:
        body = {"textQuery": s["query"], "pageSize": 20, "languageCode": "en", "regionCode": "us",
                "locationBias": {"circle": {"center": {"latitude": s["lat"], "longitude": s["lng"]}, "radius": 3000.0}}}
        if token:
            body["pageToken"] = token
        r = httpx.post("https://places.googleapis.com/v1/places:searchText", json=body, timeout=60,
                       headers={"X-Goog-Api-Key": k["GOOGLE_MAPS_API_KEY"], "X-Goog-FieldMask": "places.id,nextPageToken"}).json()
        pages += 1
        ids += [x["id"] for x in r.get("places") or []]
        token = r.get("nextPageToken")
        if not token:
            break
    return ids, pages


def serpapi(s):
    ids, pages = [], 0
    for start in range(0, 400, 20):
        r = httpx.get("https://serpapi.com/search.json", timeout=120, params={
            "engine": "google_maps", "type": "search", "q": s["query"], "ll": ll(s), "hl": "en", "gl": "us",
            "start": start, "api_key": k["SERPAPI_API_KEY"]}).json()
        pages += 1
        got = [x.get("place_id") for x in r.get("local_results") or []]
        if not got:
            break
        ids += got
    return ids, pages


def apify(s):
    # One Google Maps search URL, no place cap: the Actor reads the search's list and stops at 300 (its docs).
    url = f"https://www.google.com/maps/search/{s['query'].replace(' ', '+')}/@{s['lat']},{s['lng']},{s['zoom']}z?hl=en"
    token = {"token": k["APIFY_TOKEN_DEPTH"]}
    run = httpx.post("https://api.apify.com/v2/acts/compass~crawler-google-places/runs", params=token, timeout=60,
                     json={"startUrls": [{"url": url}], "language": "en"}).json()["data"]
    while run["status"] in ("READY", "RUNNING"):
        time.sleep(10)
        run = httpx.get(f"https://api.apify.com/v2/actor-runs/{run['id']}", params=token, timeout=60).json()["data"]
    items = httpx.get(f"https://api.apify.com/v2/datasets/{run['defaultDatasetId']}/items", params=token, timeout=120).json()
    (OUT / f"apify-run-{s['id']}.json").write_text(json.dumps({"status": run["status"], "usd": run.get("usageTotalUsd"),
                                                              "stats": run.get("stats"), "url": url}))
    return [x.get("placeId") for x in items], 1


if sys.argv[1] == "summary":
    # results/depth.json: per API, the distinct places each search reached, the calls it took, and their mean.
    out = {}
    for f in sorted(OUT.glob("*-dentist-*.json")):
        if f.name.startswith("apify-run-"):
            continue
        v, sid = f.stem.split("-", 1)
        d = json.loads(f.read_text())
        out.setdefault(v, {"searches": {}})["searches"][sid] = {"places": len(set(d["ids"])), "rows": len(d["ids"]),
                                                               "calls": d["pages"]}
    for v in out.values():
        v["mean_places"] = round(sum(x["places"] for x in v["searches"].values()) / len(v["searches"]), 1)
    (common.RAW.parent / "results" / "depth.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({v: d["mean_places"] for v, d in out.items()}))
    sys.exit()

s = next(x for x in json.load(open("../inputs.json"))["searches"] if x["id"] == sys.argv[1])
for name in sys.argv[2].split(","):
    t = time.time()
    ids, pages = {"lobstr": lobstr, "google": google_api, "serpapi": serpapi, "apify": apify}[name](s)
    (OUT / f"{name}-{s['id']}.json").write_text(json.dumps({"ids": ids, "pages": pages}))
    print(f"{name:8} {s['id']}: {len(set(ids))} places ({len(ids)} rows) in {pages} calls, {time.time() - t:.0f} s")
