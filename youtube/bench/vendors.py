"""One class per API, each called as its own documentation says (read on 8 December 2026), with default settings
unless noted. search(q): one page of a video search; get(v): one video whole; transcript(v): one video's transcript;
comments(v): the first page of a video's comments. A method returns None when the API has no such call.
Some jobs take two calls (an id list, then the text): such a method returns {"calls": [answer, ...]}."""
import time
from common import call, env

WATCH = "https://www.youtube.com/watch?v="


# YouTube Data API v3 (Google): an API key, quota in units (developers.google.com/youtube/v3/determine_quota_cost).
# search.list: maxResults set to 20 (its default is 5) to match a page of youtube.com; videos.list with every part an
# API key may read; captions.list (50 units) then captions.download (200 units) for the first track; commentThreads.list
# (default 20 a page).
class google:
    BASE = "https://www.googleapis.com/youtube/v3/"

    def _get(path, q):
        return call("GET", google.BASE + path, params={**q, "key": env()["YOUTUBE_API_KEY"]})

    def search(q):
        return google._get("search", {"part": "snippet", "q": q, "type": "video", "maxResults": 20})

    def get(v):
        return google._get("videos", {"part": "snippet,contentDetails,statistics,status,topicDetails,"
                                               "recordingDetails,liveStreamingDetails,localizations,player", "id": v})

    def transcript(v):
        tracks = google._get("captions", {"part": "snippet", "videoId": v})
        items = (tracks.get("json") or {}).get("items") or []
        if not items:
            return {"calls": [tracks]}
        return {"calls": [tracks, google._get(f"captions/{items[0]['id']}", {})]}

    def comments(v):
        return google._get("commentThreads", {"part": "snippet,replies", "videoId": v})


# lobstr.io: api.lobstr.io/v2/run, youtube/videos/search, videos/get, transcripts/get, comments/list, 1 credit a call.
class lobstr:
    def _run(operation, options):
        return call("POST", "https://api.lobstr.io/v2/run", headers={"Authorization": f"Bearer {env()['LOBSTR_API_KEY']}"},
                    json={"source": "youtube", "operation": operation, "options": options})

    def search(q):
        return lobstr._run("videos/search", {"query": q})

    def get(v):
        return lobstr._run("videos/get", {"video": v})

    def transcript(v):
        return lobstr._run("transcripts/get", {"video": v})

    def comments(v):
        return lobstr._run("comments/list", {"video": v})


# SerpApi: engines youtube (search_query), youtube_video (v; its comments by the video's comments token),
# youtube_video_transcript (v); 1 search a call (serpapi.com/youtube-search-api, /youtube-video-api,
# /youtube-video-transcript).
class serpapi:
    def _get(q):
        return call("GET", "https://serpapi.com/search.json", params={**q, "api_key": env()["SERPAPI_API_KEY_2"]})

    def search(q):
        return serpapi._get({"engine": "youtube", "search_query": q})

    def get(v):
        return serpapi._get({"engine": "youtube_video", "v": v})

    def transcript(v):
        return serpapi._get({"engine": "youtube_video_transcript", "v": v})

    def comments(v):
        page = serpapi.get(v)
        token = (page.get("json") or {}).get("comments_next_page_token")
        if not token:
            return {"calls": [page]}
        return {"calls": [page, serpapi._get({"engine": "youtube_video", "v": v, "next_page_token": token})]}


# SearchApi: engines youtube (q), youtube_video (video_id), youtube_transcripts (video_id), youtube_comments
# (video_id); 1 search a call (searchapi.io/docs/youtube, /youtube-video, /youtube-transcripts, /youtube-comments).
class searchapi:
    def _get(q):
        return call("GET", "https://www.searchapi.io/api/v1/search",
                    params=q, headers={"Authorization": f"Bearer {env()['SEARCHAPI_API_KEY_2']}"})

    def search(q):
        return searchapi._get({"engine": "youtube", "q": q})

    def get(v):
        return searchapi._get({"engine": "youtube_video", "video_id": v})

    def transcript(v):
        return searchapi._get({"engine": "youtube_transcripts", "video_id": v})

    def comments(v):
        return searchapi._get({"engine": "youtube_comments", "video_id": v})


# Supadata: api.supadata.ai/v1, /youtube/search (query), /youtube/video (id), /transcript (url, mode auto: the
# video's own transcript, else one made by AI); no comments (docs.supadata.ai).
class supadata:
    def _get(path, q):
        return call("GET", f"https://api.supadata.ai/v1/{path}", params=q, headers={"x-api-key": env()["SUPADATA_API_KEY"]})

    def search(q):
        return supadata._get("youtube/search", {"query": q})

    def get(v):
        return supadata._get("youtube/video", {"id": v})

    def transcript(v):
        return supadata._get("transcript", {"url": WATCH + v})

    def comments(v):
        return None


# TranscriptAPI: transcriptapi.com/api/v2/youtube, /search (q), /video/metadata (video_url), /transcript
# (video_url); 1 credit a call; no comments (transcriptapi.com/openapi.json).
class transcriptapi:
    def _get(path, q):
        return call("GET", f"https://transcriptapi.com/api/v2/youtube/{path}", params=q,
                    headers={"Authorization": f"Bearer {env()['TRANSCRIPTAPI_API_KEY']}"})

    def search(q):
        return transcriptapi._get("search", {"q": q})

    def get(v):
        return transcriptapi._get("video/metadata", {"video_url": v})

    def transcript(v):
        return transcriptapi._get("transcript", {"video_url": v})

    def comments(v):
        return None


# ScrapeCreators: api.scrapecreators.com/v1/youtube, /search (query), /video (url), /video/transcript (url),
# /video/comments (url); 1 credit a call (docs.scrapecreators.com).
class scrapecreators:
    def _get(path, q):
        return call("GET", f"https://api.scrapecreators.com/v1/youtube/{path}", params=q,
                    headers={"x-api-key": env()["SCRAPECREATORS_API_KEY"]})

    def search(q):
        return scrapecreators._get("search", {"query": q})

    def get(v):
        return scrapecreators._get("video", {"url": WATCH + v})

    def transcript(v):
        return scrapecreators._get("video/transcript", {"url": WATCH + v})

    def comments(v):
        return scrapecreators._get("video/comments", {"url": WATCH + v})


# Apify: streamers/youtube-scraper (searchQueries + maxResults 20 for a search; startUrls for a video),
# johnvc/YoutubeTranscripts (youtube_url; the transcript actor with the most users in the last 30 days),
# streamers/youtube-comments-scraper (startUrls, maxComments 20); run-sync-get-dataset-items.
class apify:
    def _run(actor, body):
        return call("POST", f"https://api.apify.com/v2/acts/{actor}/run-sync-get-dataset-items",
                    params={"token": env()["APIFY_TOKEN"]}, json=body, timeout=600)

    def search(q):
        return apify._run("streamers~youtube-scraper", {"searchQueries": [q], "maxResults": 20})

    def get(v):
        return apify._run("streamers~youtube-scraper", {"startUrls": [{"url": WATCH + v}]})

    def transcript(v):
        return apify._run("johnvc~YoutubeTranscripts", {"youtube_url": WATCH + v})

    def comments(v):
        return apify._run("streamers~youtube-comments-scraper", {"startUrls": [{"url": WATCH + v}], "maxComments": 20})


# Bright Data: Scraper API, "Youtube - Videos posts" (gd_lk56epmy2i5g7lzu0k: a video by URL, or discovered by
# keyword; its transcript is a field of the video) and "Youtube - Comments" (gd_lk9q0ew71spt1mxywf, by video URL);
# synchronous /datasets/v3/scrape, its snapshot polled when the collection outlasts the synchronous window.
class brightdata:
    VIDEOS, COMMENTS = "gd_lk56epmy2i5g7lzu0k", "gd_lk9q0ew71spt1mxywf"

    def _scrape(dataset, inputs, **params):
        t0 = time.perf_counter()
        auth = {"Authorization": f"Bearer {env()['BRIGHTDATA_API_TOKEN']}"}
        a = call("POST", "https://api.brightdata.com/datasets/v3/scrape", timeout=600, headers=auth, json={"input": inputs},
                 params={"dataset_id": dataset, "notify": "false", "include_errors": "true", "format": "json", **params})
        snap = (a.get("json") or {}).get("snapshot_id") if a["status"] == 202 and isinstance(a.get("json"), dict) else None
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
        return brightdata._scrape(brightdata.VIDEOS, [{"keyword": q, "num_of_posts": 20}], type="discover_new",
                                  discover_by="keyword")

    def get(v):
        return brightdata._scrape(brightdata.VIDEOS, [{"url": WATCH + v}])

    def transcript(v):
        return None  # the transcript is a field of get's video record

    def comments(v):
        return brightdata._scrape(brightdata.COMMENTS, [{"url": WATCH + v}])


ALL = {c.__name__: c for c in (google, lobstr, serpapi, searchapi, supadata, transcriptapi, scrapecreators, apify,
                                brightdata)}
