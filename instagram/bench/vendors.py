"""One class per API, each called as its own documentation says (read on 28 December 2026), with default settings unless
noted. Jobs (inputs.json), one call per item:
- P, profile(username): a profile;
- T, posts(username): the first page of a profile's posts;
- C, comments(post): the first page of a post's comments, the post given as {url, shortcode, media_id};
- H, search(word): the first page of posts for a word (each API's own route: Instagram's public /popular/ page,
  a hashtag's posts, or the connected account's search);
- F, followers(username): the first page of a profile's followers.
Where an API takes a count, it is capped at inputs.json page_cap (12, the first page of a profile's grid).
Group A (unipile) and lobstr.io's followers read with the same small Instagram test account, connected to each. Group
B (apify, brightdata, scrapecreators, hikerapi, rocketapi, hasdata) is asked for P, T, C and H only: data Instagram
shows a visitor signed out. lobstr.io reads P, T, C and H signed out too. A step an API does not offer is NOT_OFFERED;
a step not asked of group B is NOT_ASKED. Instagram's own API is not called: no developer app was opened."""
import json, time
from common import INPUTS, RAW, call, env

NOT_OFFERED = "not offered"
NOT_ASKED = "not asked: signed-in data"
CAP = INPUTS["page_cap"]


def _j(a):
    j = a.get("json") if isinstance(a, dict) else None
    return j if isinstance(j, (dict, list)) else {}


def profile_url(u):
    return f"https://www.instagram.com/{u}/"


def _from_raw(api, job, key, pick):
    """A value read from this API's own earlier answer (an internal id), newest attempt first."""
    for p in sorted((RAW / api / job).glob(f"{key}-*.json"), reverse=True):
        v = pick(json.loads(p.read_text()).get("json") or {})
        if v:
            return v
    return None


# lobstr.io: POST /v2/run, source instagram. profiles/get, posts/list (tab posts), comments/list and posts/search read
# signed out (no account); followers/list reads with the connected test account. 1 credit a call, stated in each
# answer (cost.credits).
class lobstr:
    def _run(operation, options):
        return call("POST", "https://api.lobstr.io/v2/run", headers={"Authorization": f"Bearer {env()['LOBSTR_API_KEY']}"},
                    json={"source": "instagram", "operation": operation, "options": options})

    def profile(u):
        return lobstr._run("profiles/get", {"profile": u})

    def posts(u):
        return lobstr._run("posts/list", {"profile": u})

    def comments(p):
        return lobstr._run("comments/list", {"post": p["url"]})

    def search(w):
        return lobstr._run("posts/search", {"query": w})

    def followers(u):
        return lobstr._run("followers/list", {"profile": u, "account": env()["LOBSTR_INSTAGRAM_ACCOUNT"]})


# Unipile, API v2 (https://api.unipile.com/v2, OpenAPI 2.87.0): X-API-KEY header, account id in the path. Profile: GET
# /users/{username}. Posts and followers: GET /users/{provider id}/posts|followers, the id from the P answer of the same
# profile (the username when there is none). Comments: GET /posts/{shortcode}/comments (Unipile names an Instagram
# post by its shortcode, as its posts answer does). Search: GET
# /instagram/search/posts?search_keyword= (the connected account's own search). Flat price per connected account.
class unipile:
    def _get(path, **q):
        e = env()
        return call("GET", f"{e['UNIPILE_DSN'].rstrip('/')}/{e['UNIPILE_ACCOUNT_ID']}{path}",
                    headers={"X-API-KEY": e["UNIPILE_API_KEY"], "accept": "application/json"}, params=q)

    def _id(u):
        return _from_raw("unipile", "P", u, lambda j: j.get("provider_id") or j.get("id")) or u

    def profile(u):
        return unipile._get(f"/users/{u}")

    def posts(u):
        return unipile._get(f"/users/{unipile._id(u)}/posts", limit=CAP)

    def comments(p):
        return unipile._get(f"/posts/{p['shortcode']}/comments", limit=CAP)

    def search(w):
        return unipile._get("/instagram/search/posts", search_keyword=w)

    def followers(u):
        return unipile._get(f"/users/{unipile._id(u)}/followers")


def apify_run(actor, body, **opts):
    """An actor run started, waited for, then its dataset read: the time runs from the request to the data."""
    t0 = time.perf_counter()
    tok = {"token": env()["APIFY_TOKEN"]}
    a = call("POST", f"https://api.apify.com/v2/acts/{actor}/runs", params={**tok, "waitForFinish": 60,
             "maxTotalChargeUsd": 0.5, **opts}, json=body)
    run = (_j(a) or {}).get("data") or {}
    while run.get("status") in ("READY", "RUNNING") and time.perf_counter() - t0 < 1800:
        r = call("GET", f"https://api.apify.com/v2/actor-runs/{run['id']}", params={**tok, "waitForFinish": 60})
        run = (_j(r) or {}).get("data") or run
    if not run.get("defaultDatasetId"):
        a["seconds"] = round(time.perf_counter() - t0, 3)
        return a
    d = call("GET", f"https://api.apify.com/v2/datasets/{run['defaultDatasetId']}/items", params={**tok, "format": "json"})
    d["seconds"] = round(time.perf_counter() - t0, 3)
    d["run"] = {k: run.get(k) for k in ("id", "status", "statusMessage", "usageTotalUsd", "stats", "chargedEventCounts",
                                        "options")}
    return d


# Apify, its own actors (apify/instagram-*): profile-scraper (usernames), post-scraper (username, resultsLimit, its
# default detail level), comment-scraper (directUrls, resultsLimit), hashtag-scraper (hashtags, resultsLimit). Pay per
# event, Starter plan prices (BRONZE).
class apify:
    def profile(u):
        return apify_run("apify~instagram-profile-scraper", {"usernames": [u]})

    def posts(u):
        return apify_run("apify~instagram-post-scraper", {"username": [u], "resultsLimit": CAP})

    def comments(p):
        return apify_run("apify~instagram-comment-scraper", {"directUrls": [p["url"]], "resultsLimit": CAP})

    def search(w):
        return apify_run("apify~instagram-hashtag-scraper", {"hashtags": [w], "resultsLimit": CAP})

    followers = NOT_ASKED


# Bright Data Web Scraper API: POST /datasets/v3/scrape (sync, falls back to a snapshot polled every 10 s). Profiles
# gd_l1vikfch901nx3by4 by URL; posts gd_lk5ns7kz21pck8jpis discovered by profile URL, num_of_posts 12; comments
# gd_ltppn085pokosxh13 by post URL. No search. $1.5 per 1,000 records, pay as you go.
class brightdata:
    def _scrape(ds, inputs, **params):
        t0 = time.perf_counter()
        auth = {"Authorization": f"Bearer {env()['BRIGHTDATA_API_TOKEN']}"}
        a = call("POST", "https://api.brightdata.com/datasets/v3/scrape", timeout=600, headers=auth, json={"input": inputs},
                 params={"dataset_id": ds, "notify": "false", "include_errors": "true", "format": "json", **params})
        snap = (_j(a) or {}).get("snapshot_id") if a["status"] == 202 else None
        polls = 0
        while snap and time.perf_counter() - t0 < 1800:
            time.sleep(10)
            polls += 1
            r = call("GET", f"https://api.brightdata.com/datasets/v3/snapshot/{snap}", params={"format": "json"},
                     headers=auth)
            if r["status"] != 202:
                a = r
                break
        a["seconds"] = round(time.perf_counter() - t0, 3)
        a["polls"] = polls
        a["snapshot_id"] = snap
        return a

    def profile(u):
        return brightdata._scrape("gd_l1vikfch901nx3by4", [{"url": profile_url(u)}])

    def posts(u):
        return brightdata._scrape("gd_lk5ns7kz21pck8jpis", [{"url": profile_url(u), "num_of_posts": CAP}],
                                  type="discover_new", discover_by="url")

    def comments(p):
        return brightdata._scrape("gd_ltppn085pokosxh13", [{"url": p["url"]}])

    search = NOT_OFFERED
    followers = NOT_ASKED


# ScrapeCreators: GET https://api.scrapecreators.com, x-api-key header, 1 credit a request. Profile /v1/instagram/profile
# (handle); posts /v2/instagram/user/posts (handle); comments /v2/instagram/post/comments (url); search
# /v1/instagram/search/popular (query: Instagram's public /popular/ page).
class scrapecreators:
    def _get(path, **q):
        return call("GET", f"https://api.scrapecreators.com{path}", headers={"x-api-key": env()["SCRAPECREATORS_API_KEY"]},
                    params=q)

    def profile(u):
        return scrapecreators._get("/v1/instagram/profile", handle=u)

    def posts(u):
        return scrapecreators._get("/v2/instagram/user/posts", handle=u)

    def comments(p):
        return scrapecreators._get("/v2/instagram/post/comments", url=p["url"])

    def search(w):
        return scrapecreators._get("/v1/instagram/search/popular", query=w)

    followers = NOT_ASKED


# HikerAPI: GET https://api.hikerapi.com, x-access-key header, 1 request a call for these routes. Profile
# /v2/user/by/username; posts /g2/user/posts (username); comments /v2/media/comments (media id); search
# /g2/hashtag/medias (name: the word as a hashtag).
class hikerapi:
    def _get(path, **q):
        return call("GET", f"https://api.hikerapi.com{path}", headers={"x-access-key": env()["HIKERAPI_API_KEY"]},
                    params=q)

    def profile(u):
        return hikerapi._get("/v2/user/by/username", username=u)

    def posts(u):
        return hikerapi._get("/g2/user/posts", username=u)

    def comments(p):
        return hikerapi._get("/v2/media/comments", id=p["media_id"])

    def search(w):
        return hikerapi._get("/g2/hashtag/medias", name=w)

    followers = NOT_ASKED


# RocketAPI: POST https://v1.rocketapi.io/instagram/..., Authorization: Token header, 1 request a call. Profile
# user/get_info_by_username; posts user/get_media (the user id from the P answer, count 12, its maximum); comments
# media/get_comments (media id); search hashtag/get_media (name).
class rocketapi:
    def _post(path, body):
        return call("POST", f"https://v1.rocketapi.io/instagram/{path}",
                    headers={"Authorization": f"Token {env()['ROCKETAPI_API_KEY']}"}, json=body)

    def _uid(u):
        def pick(j):
            body = ((j.get("response") or {}).get("body") or {}) if isinstance(j, dict) else {}
            user = body.get("user") or (body.get("data") or {}).get("user") or {}
            return user.get("pk") or user.get("id")
        return _from_raw("rocketapi", "P", u, pick)

    def profile(u):
        return rocketapi._post("user/get_info_by_username", {"username": u})

    def posts(u):
        return rocketapi._post("user/get_media", {"id": int(rocketapi._uid(u)), "count": CAP})

    def comments(p):
        return rocketapi._post("media/get_comments", {"id": p["media_id"]})

    def search(w):
        return rocketapi._post("hashtag/get_media", {"name": w})

    followers = NOT_ASKED


# HasData: GET https://api.hasdata.com/scrape/instagram/..., x-api-key header, 10 credits a request. Profile (handle);
# posts (handle, limit 12, its maximum); comments (url); search /popular (keyword: Instagram's public /popular/ page).
class hasdata:
    def _get(path, **q):
        return call("GET", f"https://api.hasdata.com/scrape/instagram/{path}", headers={"x-api-key": env()["HASDATA_API_KEY"]},
                    params=q)

    def profile(u):
        return hasdata._get("profile", handle=u)

    def posts(u):
        return hasdata._get("posts", handle=u, limit=CAP)

    def comments(p):
        return hasdata._get("comments", url=p["url"])

    def search(w):
        return hasdata._get("popular", keyword=w)

    followers = NOT_ASKED


# SocialGrid API: POST https://api.socialgridapi.social/v1/instagram/..., Authorization: Bearer header, 1 call per request
# ($0.35-$0.70 / 1,000 calls, $0 on 429/5xx, signed-out Group B). Profile (/profile); posts (/posts, limit 12);
# comments (/comments, shortcode); search (/hashtag, tag).
class socialgrid:
    def _post(path, body):
        return call("POST", f"https://api.socialgridapi.social/v1/instagram/{path}",
                    headers={"Authorization": f"Bearer {env()['SOCIALGRID_API_KEY']}"}, json=body)

    def profile(u):
        return socialgrid._post("profile", {"username": u})

    def posts(u):
        return socialgrid._post("posts", {"username": u, "limit": CAP})

    def comments(p):
        return socialgrid._post("comments", {"shortcode": p["shortcode"]})

    def search(w):
        return socialgrid._post("hashtag", {"tag": w})

    followers = NOT_ASKED


ALL = {"lobstr": lobstr, "unipile": unipile, "apify": apify, "brightdata": brightdata, "scrapecreators": scrapecreators,
       "hikerapi": hikerapi, "rocketapi": rocketapi, "hasdata": hasdata, "socialgrid": socialgrid}
