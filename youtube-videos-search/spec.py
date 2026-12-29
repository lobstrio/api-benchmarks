"""youtube/videos/search, 28 December 2026 (lobstr.io again on 29 December): 10 searches a marketer or a researcher
runs, in US English (inputs.json), the first page of results, default settings. Videos: the search's video results,
each API's main list; the page's Shorts shelves, ads, channels and playlists are left apart (as in the YouTube article
test, ../youtube), the shelves' shorts counted beside them (calls.ndjson: shorts_beside). Adapters: the
youtube_videos_search class of each module of engine/vendors/."""
import statistics
from engine.http import ok
from engine.spec import API
from engine.summary import order
from engine.vendors import apify, google, lobstr, searchapi, serpapi, supadata, transcriptapi

UNIT = "videos"

# Dollars for one search call on each API's best public plan: the lowest unit price one can buy without a quote,
# billed monthly where a plan offers both, read 2026-12-28 on each pricing page. Apify: dollars a video.
APIS = {
    "lobstr": API(lobstr.youtube_videos_search, "Team $500 a month for 1,000,000 credits, 1 credit a call",
                  "https://www.lobstr.io/pricing", call=0.0005),
    "google": API(google.youtube_videos_search, "No paid plan: a free quota of 10,000 units a day, 100 units a search "
                  "call; more quota through Google's quota audit, free", "https://developers.google.com/youtube/v3/determine_quota_cost"),
    "apify": API(apify.youtube_videos_search, "Business: $0.0024 a video (streamers/youtube-scraper, pay per video, no run fee)",
                 "https://apify.com/streamers/youtube-scraper", record=0.0024),
    "serpapi": API(serpapi.youtube_videos_search, "Cloud 54M $106,050 a month for 54,000,000 searches, 1 search a call",
                   "https://serpapi.com/pricing", call=106050 / 54_000_000),
    "searchapi": API(searchapi.youtube_videos_search, "Octo 5M $5,000 a month for 5,000,000 searches, 1 search a call",
                     "https://www.searchapi.io/pricing", call=0.001),
    "supadata": API(supadata.youtube_videos_search, "Supa $897 a month billed monthly for 1,000,000 credits, 1 credit a "
                    "search page", "https://supadata.ai/pricing", call=897 / 1_000_000),
    "transcriptapi": API(transcriptapi.youtube_videos_search, "Monthly $5 a month for 1,000 credits, then top-ups at $2.50 "
                         "per 1,000 credits, 1 credit a search page", "https://transcriptapi.com/pricing", call=0.0025),
}

# As the files of 28 December 2026 were written.
PRICES_HEADING = "## Prices used (read 2026-12-28)"
DEPTH_JSON = {"fields": ("unit", "rows", "calls", "stop"), "means": ("unit", "calls"), "first_page_failed": False,
              "order": "files"}


def call_fields(v, answer, records):
    shorts = getattr(APIS[v].adapter, "shorts", None)
    return {"shorts_beside": shorts(answer["json"]) if shorts and ok(answer) and answer["json"] is not None else 0}


def notes(res, ctx):
    vs = res["vendors"]
    shorts = {v: round(statistics.mean([c["shorts_beside"] for c in ctx.calls if c["vendor"] == v]), 1) for v in vs}
    return ["Videos: the search's video results, each API's main list, distinct by id. Beside them, a call of SerpApi, "
            "SearchApi or lobstr.io also returns the page's Shorts shelves (shorts a call, mean: " +
            ", ".join(f"{v} {shorts[v]}" for v in order(vs) if shorts[v]) + "), not counted.", "",
            "Depth: " + ", ".join(f'"{x}"' for x in res["depth_searches"]) + ", paged until the API stops or 10 pages. "
            "Apify's depth not measured: our free Apify credit ran out."]
