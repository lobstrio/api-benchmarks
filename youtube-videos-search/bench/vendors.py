"""One class per API, each called as its own documentation says (read on 28 December 2026), default settings unless
noted. search(s): the first page of a YouTube search for s["query"]. The adapters come from the YouTube article test
(../youtube/bench/vendors.py, 8 December 2026). Keys are read from .env by name, never written here."""
from common import call, env


# lobstr.io: api.lobstr.io/v2/run, youtube/videos/search (query; language en and country US by default), 1 credit a
# call (GET /v2/operations/youtube/videos/search).
class lobstr:
    def search(s):
        return call("POST", "https://api.lobstr.io/v2/run", headers={"Authorization": f"Bearer {env()['LOBSTR_API_KEY']}"},
                    json={"source": "youtube", "operation": "videos/search", "options": {"query": s["query"]}})


# YouTube Data API v3 (Google, the official API): search.list, part snippet, type video, regionCode US; maxResults set
# to 20 (its default is 5), the size of a page on youtube.com, as in the article test. 100 quota units a call
# (developers.google.com/youtube/v3/docs/search/list).
class google:
    def search(s):
        return call("GET", "https://www.googleapis.com/youtube/v3/search", params={
            "part": "snippet", "q": s["query"], "type": "video", "maxResults": 20, "regionCode": "US",
            "key": env()["YOUTUBE_API_KEY"]})


# Apify: streamers/youtube-scraper, the YouTube Actor with the most users (233,849, 20,170 in the last 30 days on
# 28 December 2026), searchQueries with maxResults 20 (a page), through run-sync-get-dataset-items
# (apify.com/streamers/youtube-scraper; h7sDV53CddomktSi5 is its id). Pay per video.
class apify:
    def search(s):
        return call("POST", "https://api.apify.com/v2/acts/h7sDV53CddomktSi5/run-sync-get-dataset-items",
                    params={"token": env()["APIFY_TOKEN"]}, json={"searchQueries": [s["query"]], "maxResults": 20},
                    timeout=600)


# SerpApi: engine youtube, search_query, gl us, hl en; 1 search a call (serpapi.com/youtube-search-api).
class serpapi:
    def search(s):
        return call("GET", "https://serpapi.com/search.json", params={
            "engine": "youtube", "search_query": s["query"], "gl": "us", "hl": "en", "api_key": env()["SERPAPI_API_KEY"]})


# SearchApi: engine youtube, q, gl us, hl en (its defaults); 1 search a call (searchapi.io/docs/youtube).
class searchapi:
    def search(s):
        return call("GET", "https://www.searchapi.io/api/v1/search", params={
            "engine": "youtube", "q": s["query"], "gl": "us", "hl": "en"},
            headers={"Authorization": f"Bearer {env()['SEARCHAPI_API_KEY']}"})


# Supadata: api.supadata.ai/v1/youtube/search, query, type all (its default), no limit (one page and its
# nextPageToken); 1 credit a search page (docs.supadata.ai/api-reference/endpoint/youtube/search, supadata.ai/pricing).
class supadata:
    def search(s):
        return call("GET", "https://api.supadata.ai/v1/youtube/search", params={"query": s["query"]},
                    headers={"x-api-key": env()["SUPADATA_API_KEY"]})


# TranscriptAPI: transcriptapi.com/api/v2/youtube/search, q, type video (its default); 1 credit a page
# (transcriptapi.com/openapi.json, transcriptapi.com/pricing).
class transcriptapi:
    def search(s):
        return call("GET", "https://transcriptapi.com/api/v2/youtube/search", params={"q": s["query"]},
                    headers={"Authorization": f"Bearer {env()['TRANSCRIPTAPI_API_KEY']}"})


ALL = {c.__name__: c for c in (lobstr, google, apify, serpapi, searchapi, supadata, transcriptapi)}
