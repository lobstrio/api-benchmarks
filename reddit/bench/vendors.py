"""One class per API, each called as its own documentation says (read on 16 December 2026), with default settings
unless noted. Three jobs (inputs.json): search(q), the first page of a post search for q; comments(url), the first
answer for a post's comments; subreddit(name), a subreddit's newest posts. following(api, job, previous answer) gives
the next page from the cursor the previous answer holds. A method returns None when the API has no such call."""
import json, time
from common import ROOT, call, env

INPUTS = json.loads((ROOT / "inputs.json").read_text())
SUB_URL = "https://www.reddit.com/r/{}/"


def _j(a):
    j = a.get("json") if isinstance(a, dict) else None
    return j if isinstance(j, dict) else {}


def apify_run(actor, body):
    """An actor run started, waited for (the synchronous endpoint gives up at 300 seconds), then its dataset read: the
    time runs from the request to the data. The answer is the dataset's items, with the run's status and usage."""
    t0 = time.perf_counter()
    tok = {"token": env()["APIFY_TOKEN"]}
    a = call("POST", f"https://api.apify.com/v2/acts/{actor}/runs", params={**tok, "waitForFinish": 60}, json=body)
    run = _j(a).get("data") or {}
    while run.get("status") in ("READY", "RUNNING") and time.perf_counter() - t0 < 1800:
        r = call("GET", f"https://api.apify.com/v2/actor-runs/{run['id']}", params={**tok, "waitForFinish": 60})
        run = _j(r).get("data") or run
    if not run.get("defaultDatasetId"):
        a["seconds"] = round(time.perf_counter() - t0, 3)
        return a
    d = call("GET", f"https://api.apify.com/v2/datasets/{run['defaultDatasetId']}/items", params={**tok, "format": "json"})
    d["seconds"] = round(time.perf_counter() - t0, 3)
    d["run"] = {k: run.get(k) for k in ("id", "status", "statusMessage", "usageTotalUsd", "stats")}
    return d


# lobstr.io: POST /v2/run, reddit/posts/search (query), reddit/comments/list (post), reddit/posts/list (subreddit,
# sort new). Each answer's `next` is the following call, as it is.
class lobstr:
    def _run(operation, options):
        return call("POST", "https://api.lobstr.io/v2/run", headers={"Authorization": f"Bearer {env()['LOBSTR_API_KEY']}"},
                    json={"source": "reddit", "operation": operation, "options": options})

    def search(q):
        return lobstr._run("posts/search", {"query": q})

    def comments(url):
        return lobstr._run("comments/list", {"post": url})

    def subreddit(name):
        return lobstr._run("posts/list", {"subreddit": name, "sort": "new"})

    def following(job, prev):
        n = _j(prev).get("next")
        return n and lobstr._run(n["operation"], n["options"])


# Apify, trudax/reddit-scraper-lite (the most used Reddit actor still listed): searches with posts only, sort
# relevance (Reddit's own default; the actor's is new), 25 posts; a post by its address with up to 1,000 comments; a
# subreddit's /new/ page, 25 posts, comments skipped. No session token (optional).
class apify_trudax:
    def _run(body):
        return apify_run("trudax~reddit-scraper-lite", body)

    def search(q):
        return apify_trudax._run({"searches": [q], "searchPosts": True, "searchComments": False, "searchCommunities": False,
                                  "searchUsers": False, "sort": "relevance", "maxItems": 25, "maxPostCount": 25,
                                  "skipComments": True})

    def comments(url):
        return apify_trudax._run({"startUrls": [{"url": url}], "maxComments": 1000, "maxItems": 1100, "maxPostCount": 1})

    def subreddit(name):
        return apify_trudax._run({"startUrls": [{"url": SUB_URL.format(name) + "new/"}], "maxPostCount": 25,
                                  "maxItems": 25, "skipComments": True, "skipCommunity": True})


# Apify, automation-lab/reddit-scraper (the most started Reddit actor over the last 30 days): searchQuery, sort
# relevance, timeFilter all (Reddit's default; the actor's is week), 25 posts; a post with includeComments, up to 1,000
# comments, 10 levels; a subreddit sorted new, 25 posts.
class apify_automation:
    def _run(body):
        return apify_run("automation-lab~reddit-scraper", body)

    def search(q):
        return apify_automation._run({"searchQuery": q, "sort": "relevance", "timeFilter": "all", "maxPostsPerSource": 25})

    def comments(url):
        return apify_automation._run({"urls": [url], "includeComments": True, "maxCommentsPerPost": 1000,
                                      "commentDepth": 10, "maxPostsPerSource": 1})

    def subreddit(name):
        return apify_automation._run({"urls": [SUB_URL.format(name)], "sort": "new", "maxPostsPerSource": 25})


# Bright Data: Scraper API, Reddit posts dataset gd_lvz8ah06191smkebj4 (discover by keyword, 25 posts; discover by
# subreddit address, sorted New, 25 posts) and Reddit comments dataset gd_lvzdpsdlw09j6t702 (collect by the post's
# address); /datasets/v3/scrape, its snapshot polled when the collection outlasts the synchronous window.
class brightdata:
    POSTS, COMMENTS = "gd_lvz8ah06191smkebj4", "gd_lvzdpsdlw09j6t702"

    def _scrape(dataset, inputs, **params):
        t0 = time.perf_counter()
        auth = {"Authorization": f"Bearer {env()['BRIGHTDATA_API_TOKEN']}"}
        a = call("POST", "https://api.brightdata.com/datasets/v3/scrape", timeout=600, headers=auth, json={"input": inputs},
                 params={"dataset_id": dataset, "notify": "false", "include_errors": "true", "format": "json", **params})
        snap = _j(a).get("snapshot_id") if a["status"] == 202 else None
        polls = 0
        while snap and time.perf_counter() - t0 < 1800:
            time.sleep(10)
            polls += 1
            r = call("GET", f"https://api.brightdata.com/datasets/v3/snapshot/{snap}", params={"format": "json"}, headers=auth)
            if r["status"] != 202:
                a = r
                break
        a["seconds"] = round(time.perf_counter() - t0, 3)
        a["polls"] = polls
        return a

    def search(q):
        return brightdata._scrape(brightdata.POSTS, [{"keyword": q, "date": "All time", "num_of_posts": 25}],
                                  type="discover_new", discover_by="keyword", limit_per_input=25)

    def comments(url):
        return brightdata._scrape(brightdata.COMMENTS, [{"url": url}])

    def subreddit(name):
        return brightdata._scrape(brightdata.POSTS, [{"url": SUB_URL.format(name), "sort_by": "New", "num_of_posts": 25}],
                                  type="discover_new", discover_by="subreddit_url", limit_per_input=25)


# ScrapeCreators: GET /v1/reddit/search (query), /v1/reddit/post/comments (url; cursor), /v1/reddit/subreddit
# (subreddit, sort new; after); x-api-key.
class scrapecreators:
    def _get(path, q):
        return call("GET", f"https://api.scrapecreators.com/v1/reddit/{path}", params=q,
                    headers={"x-api-key": env()["SCRAPECREATORS_API_KEY_2"]})

    def search(q):
        return scrapecreators._get("search", {"query": q})

    def comments(url):
        return scrapecreators._get("post/comments", {"url": url})

    def subreddit(name):
        return scrapecreators._get("subreddit", {"subreddit": name, "sort": "new"})


# SociaVault: GET /v1/scrape/reddit/search (query), /post/comments (url; cursor), /subreddit (subreddit, sort new;
# after); X-API-Key.
class sociavault:
    def _get(path, q):
        return call("GET", f"https://api.sociavault.com/v1/scrape/reddit/{path}", params=q,
                    headers={"X-API-Key": env()["SOCIAVAULT_API_KEY"]})

    def search(q):
        return sociavault._get("search", {"query": q})

    def comments(url):
        return sociavault._get("post/comments", {"url": url})

    def subreddit(name):
        return sociavault._get("subreddit", {"subreddit": name, "sort": "new"})


# SearchApi: engines reddit_search (q), reddit_comments (url), reddit_subreddit (subreddit, sort_by new); each pages
# with next_page_token.
class searchapi:
    def _get(q):
        return call("GET", "https://www.searchapi.io/api/v1/search", params={**q, "api_key": env()["SEARCHAPI_API_KEY_3"]})

    def search(q):
        return searchapi._get({"engine": "reddit_search", "q": q})

    def comments(url):
        return searchapi._get({"engine": "reddit_comments", "url": url})

    def subreddit(name):
        return searchapi._get({"engine": "reddit_subreddit", "subreddit": name, "sort_by": "new"})


# CaptAPI: GET /v1/reddit/search (q, limit 25: its docs' default), /v1/reddit/post-comments (url, limit 500: its
# maximum), /v1/reddit/subreddit-posts (url, sort new, limit 25); Bearer key; cursor for the following page.
class captapi:
    def _get(path, q):
        return call("GET", f"https://api.captapi.com/v1/reddit/{path}", params=q,
                    headers={"Authorization": f"Bearer {env()['CAPTAPI_API_KEY']}"})

    def search(q):
        return captapi._get("search", {"q": q, "limit": 25})

    def comments(url):
        return captapi._get("post-comments", {"url": url, "limit": 500})

    def subreddit(name):
        return captapi._get("subreddit-posts", {"url": SUB_URL.format(name), "sort": "new", "limit": 25})


# redditapis.com: GET /api/reddit/search (q, limit 25: its default), /api/reddit/comments (url; the full tree it can
# read in one call), /api/reddit/posts (subreddit, sort new, limit 25); Bearer key; after for the following page.
class redditapis:
    def _get(path, q):
        return call("GET", f"https://api.redditapis.com/api/reddit/{path}", params=q, timeout=300,
                    headers={"Authorization": f"Bearer {env()['REDDITAPIS_API_KEY']}"})

    def search(q):
        return redditapis._get("search", {"q": q, "limit": 25})

    def comments(url):
        return redditapis._get("comments", {"url": url})

    def subreddit(name):
        return redditapis._get("posts", {"subreddit": name, "sort": "new", "limit": 25})


# apidirect.io: GET /v1/reddit/posts (query, page), /v1/reddit/post/comments (url, pages 80: every page of 50 it
# reads, billed by the pages returned), /v1/reddit/subreddit/posts (subreddit, sort_by most_recent, pages 1); X-API-Key.
class apidirect:
    def _get(path, q):
        return call("GET", f"https://apidirect.io/v1/reddit/{path}", params=q, timeout=300,
                    headers={"X-API-Key": env()["APIDIRECT_API_KEY"]})

    def search(q, page=1):
        return apidirect._get("posts", {"query": q, "page": page})

    def comments(url):
        return apidirect._get("post/comments", {"url": url, "pages": 10})

    def subreddit(name):
        return apidirect._get("subreddit/posts", {"subreddit": name, "sort_by": "most_recent", "pages": 1})


# RapidAPI, "Reddit" by SteadyAPI.com (reddit3; the most subscribed, reddit34, has no free plan): GET
# /v1/reddit/search (search), /v1/reddit/post (url: the post with its comments), /v1/reddit/posts (url: the
# subreddit's address, filter new); x-rapidapi-key and -host; meta.cursor for the following page.
class rapidapi:
    HOST = "reddit3.p.rapidapi.com"

    def _get(path, q):
        return call("GET", f"https://{rapidapi.HOST}/v1/reddit/{path}", params=q,
                    headers={"x-rapidapi-key": env()["RAPIDAPI_KEY"], "x-rapidapi-host": rapidapi.HOST})

    def search(q):
        return rapidapi._get("search", {"search": q})

    def comments(url):
        return rapidapi._get("post", {"url": url})

    def subreddit(name):
        return rapidapi._get("posts", {"url": SUB_URL.format(name), "filter": "new"})


ALL = {c.__name__: c for c in (lobstr, apify_trudax, apify_automation, brightdata, scrapecreators, sociavault,
                                searchapi, captapi, redditapis, apidirect, rapidapi)}


# The following answers, from the cursors an answer holds. search: the next page (3 in all). comments: every cursor
# the API gives, the post's next comments and a thread's folded replies alike, until none is left. subreddit: the next
# page while fewer than 25 posts came. The Apify actors and Bright Data take a number of items, not pages; apidirect
# reads its pages of comments in one call; redditapis reads the rest of a thread in one more call (`/expanded`).
def _d(a):
    j = _j(a)
    return j.get("data") if isinstance(j.get("data"), dict) else j


def _reply_cursors(comments):
    """ScrapeCreators' and SociaVault's folded replies: each comment's replies.more.cursor, at any depth."""
    out = []
    for c in (comments.values() if isinstance(comments, dict) else comments or []):
        rep = c.get("replies") if isinstance(c, dict) else None
        if isinstance(rep, dict):
            m = rep.get("more") or {}
            if m.get("has_more") and m.get("cursor"):
                out.append(m["cursor"])
            out += _reply_cursors(rep.get("items") or [])
    return out


def cursors(api, job, a):
    """The calls an answer leads to, as functions (none when the API has no following call)."""
    d, q = _d(a), INPUTS
    if a is None or a.get("status") not in (200, 201):
        return []
    if api == "lobstr":
        n = d.get("next")
        return [lambda n=n: lobstr._run(n["operation"], n["options"])] if n else []
    if api in ("scrapecreators", "sociavault"):
        c = ALL[api]
        if job == "comments":
            out = [(d.get("more") or {}).get("cursor")] if (d.get("more") or {}).get("has_more") else []
            out += _reply_cursors(d.get("comments"))
            return [lambda x=x: c._get("post/comments", {"url": q["post"], "cursor": x}) for x in out if x]
        after = d.get("after")
        if not after:
            return []
        if job == "search":
            return [lambda: c._get("search", {"query": q["search"], "after": after})]
        return [lambda: c._get("subreddit", {"subreddit": q["subreddit"], "sort": "new", "after": after})]
    if api == "searchapi":
        t = (d.get("pagination") or {}).get("next_page_token")
        base = {"search": {"engine": "reddit_search", "q": q["search"]},
                "comments": {"engine": "reddit_comments", "url": q["post"]},
                "subreddit": {"engine": "reddit_subreddit", "subreddit": q["subreddit"], "sort_by": "new"}}[job]
        out = [lambda: searchapi._get({**base, "next_page_token": t})] if t else []
        if job == "comments":  # a thread's hidden replies, as its docs say: replies_next_page_token
            for c in d.get("comments") or []:
                rt = c.get("replies_next_page_token")
                if rt:
                    out.append(lambda rt=rt: searchapi._get({**base, "next_page_token": rt}))
        return out
    if api == "captapi":
        cur = d.get("nextCursor") if d.get("hasMore") else None
        if not cur:
            return []
        path, base = {"search": ("search", {"q": q["search"], "limit": 25}),
                      "comments": ("post-comments", {"url": q["post"], "limit": 500}),
                      "subreddit": ("subreddit-posts", {"url": SUB_URL.format(q["subreddit"]), "sort": "new", "limit": 25})}[job]
        return [lambda: captapi._get(path, {**base, "cursor": cur})]
    if api == "redditapis":
        if job == "comments":
            if d.get("listing_status") == "truncated" and not a.get("expanded"):
                def expanded():
                    r = redditapis._get(f"post/{q['post_id']}/comments/expanded", {})
                    r["expanded"] = True
                    return r
                return [expanded]
            return []
        after = d.get("after")
        if not after:
            return []
        if job == "search":
            return [lambda: redditapis._get("search", {"q": q["search"], "limit": 25, "after": after})]
        return [lambda: redditapis._get("posts", {"subreddit": q["subreddit"], "sort": "new", "limit": 25, "after": after})]
    if api == "rapidapi":
        cur = (_j(a).get("meta") or {}).get("cursor")
        if not cur or job == "comments":
            return []
        if job == "search":
            return [lambda: rapidapi._get("search", {"search": q["search"], "cursor": cur})]
        return [lambda: rapidapi._get("posts", {"url": SUB_URL.format(q["subreddit"]), "filter": "new", "cursor": cur})]
    if api == "apidirect" and job == "search":
        page = (d.get("page") or 1) + 1
        return [lambda: apidirect.search(q["search"], page=page)] if d.get("count") else []
    return []
