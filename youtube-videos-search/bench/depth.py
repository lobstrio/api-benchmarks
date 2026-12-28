"""How many videos one search can reach: page until the API stops, or 10 pages, whichever comes first; distinct videos
by their id (parse.ids: the main list of each page). One attempt per call: a page that fails ends the paging (its
error is kept). Apify takes no page: one run with maxResults 80, the most a $1 depth budget buys at its price on our
plan ($0.004 a video, 3 searches), a floor; not run on 28 December 2026 (no credit left on our Apify accounts).
Writes raw/depth/<vendor>-<search>.json (never committed); "summary" writes results/depth.json.
Usage: python3 depth.py <search id> <api,api>   then   python3 depth.py summary"""
import json, sys, time
sys.path.insert(0, ".")
import common, parse
from common import call

k = common.env()
OUT = common.RAW / "depth"
OUT.mkdir(parents=True, exist_ok=True)
PAGES = 10
SEARCHES = ["how-to-start-a-podcast", "email-marketing-tips", "home-workout-for-beginners"]
APIFY_MAX = 80


def lobstr(s):
    options, pages, ids = {"query": s["query"]}, 0, []
    while pages < PAGES:
        a = call("POST", "https://api.lobstr.io/v2/run", headers={"Authorization": f"Bearer {k['LOBSTR_API_KEY']}"},
                 json={"source": "youtube", "operation": "videos/search", "options": options})
        pages += 1
        got = parse.ids("lobstr", a)
        ids += got
        nxt = (a.get("json") or {}).get("next")
        if not got or not nxt:
            break
        options = nxt["options"]
    return ids, pages, a


def google(s):
    token, pages, ids = None, 0, []
    while pages < PAGES:
        q = {"part": "snippet", "q": s["query"], "type": "video", "maxResults": 20, "regionCode": "US",
             "key": k["YOUTUBE_API_KEY"]}
        if token:
            q["pageToken"] = token
        a = call("GET", "https://www.googleapis.com/youtube/v3/search", params=q)
        pages += 1
        got = parse.ids("google", a)
        ids += got
        token = (a.get("json") or {}).get("nextPageToken")
        if not got or not token:
            break
    return ids, pages, a


def _sp(vendor, url, base, auth, token_of):
    # SerpApi and SearchApi: the next page is the same request with sp set to the answer's next_page_token.
    token, pages, ids = None, 0, []
    while pages < PAGES:
        a = call("GET", url, params={**base, **({"sp": token} if token else {})}, **auth)
        pages += 1
        got = parse.ids(vendor, a)
        ids += got
        token = token_of(a.get("json") or {})
        if not got or not token:
            break
    return ids, pages, a


def serpapi(s):
    return _sp("serpapi", "https://serpapi.com/search.json",
               {"engine": "youtube", "search_query": s["query"], "gl": "us", "hl": "en", "api_key": k["SERPAPI_API_KEY"]},
               {}, lambda j: (j.get("serpapi_pagination") or {}).get("next_page_token"))


def searchapi(s):
    return _sp("searchapi", "https://www.searchapi.io/api/v1/search",
               {"engine": "youtube", "q": s["query"], "gl": "us", "hl": "en"},
               {"headers": {"Authorization": f"Bearer {k['SEARCHAPI_API_KEY']}"}},
               lambda j: (j.get("pagination") or {}).get("next_page_token"))


def supadata(s):
    token, pages, ids = None, 0, []
    while pages < PAGES:
        a = call("GET", "https://api.supadata.ai/v1/youtube/search", headers={"x-api-key": k["SUPADATA_API_KEY"]},
                 params={"query": s["query"], **({"nextPageToken": token} if token else {})})
        pages += 1
        got = parse.ids("supadata", a)
        ids += got
        token = (a.get("json") or {}).get("nextPageToken")
        if not got or not token:
            break
    return ids, pages, a


def transcriptapi(s):
    token, pages, ids = None, 0, []
    while pages < PAGES:
        a = call("GET", "https://transcriptapi.com/api/v2/youtube/search",
                 headers={"Authorization": f"Bearer {k['TRANSCRIPTAPI_API_KEY']}"},
                 params={"continuation": token} if token else {"q": s["query"]})
        pages += 1
        got = parse.ids("transcriptapi", a)
        ids += got
        j = a.get("json") or {}
        token = j.get("continuation_token") if j.get("has_more") else None
        if not got or not token:
            break
    return ids, pages, a


def apify(s):
    a = call("POST", "https://api.apify.com/v2/acts/h7sDV53CddomktSi5/run-sync-get-dataset-items",
             params={"token": k["APIFY_TOKEN"]}, json={"searchQueries": [s["query"]], "maxResults": APIFY_MAX},
             timeout=900)
    return parse.ids("apify", a), 1, a


if sys.argv[1] == "summary":
    out = {}
    for f in sorted(OUT.glob("*.json")):
        v, sid = f.stem.split("-", 1)
        d = json.loads(f.read_text())
        out.setdefault(v, {"searches": {}})["searches"][sid] = {"videos": len(set(d["ids"])), "rows": len(d["ids"]),
                                                               "calls": d["pages"], "stop": d.get("stop") or ("10 pages" if d["pages"] >= PAGES else None)}
    for v in out.values():
        n = len(v["searches"])
        v["mean_videos"] = round(sum(x["videos"] for x in v["searches"].values()) / n, 1)
        v["mean_calls"] = round(sum(x["calls"] for x in v["searches"].values()) / n, 1)
    (common.ROOT / "results" / "depth.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({v: (d["mean_videos"], d["mean_calls"]) for v, d in out.items()}))
    sys.exit()

s = next(x for x in common.inputs()["searches"] if x["id"] == sys.argv[1])
for name in sys.argv[2].split(","):
    t = time.time()
    ids, pages, last = globals()[name](s)
    # Why it stopped: 10 pages, or the last answer (an error, a page without video, or no next page).
    stop = ("10 pages" if pages >= PAGES and parse.ids(name, last) else f"status {last.get('status')}"
            if last.get("status") not in (200, 201) else "empty page" if not parse.ids(name, last) else "no next page")
    (OUT / f"{name}-{s['id']}.json").write_text(json.dumps({"ids": ids, "pages": pages, "stop": stop,
                                                            "last_error": None if last.get("status") in (200, 201) else
                                                            (last.get("json") or last.get("text"))}))
    print(f"{name:14} {s['id']}: {len(set(ids))} videos ({len(ids)} rows) in {pages} calls, stop: {stop}, "
          f"{time.time() - t:.0f} s", flush=True)
