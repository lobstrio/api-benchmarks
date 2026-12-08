"""What each API's video answer holds: the same basket of fields for every API, read where each puts them. A field
counts for a video when the answer holds a non-empty value for it (a count of 0 counts)."""
import json
from common import ROOT


def dig(o, path):
    for k in path.split("."):
        if isinstance(o, list):
            o = o[0] if o else None
        if not isinstance(o, dict):
            return None
        o = o.get(k)
    return o


FIELDS = ["title", "description", "views", "likes", "comments", "duration", "published", "channel", "subscribers",
          "tags", "category", "chapters", "most_replayed", "transcript_languages"]

# Where each API puts each field; None = the answer has no such field.
PATHS = {
    "google": ("items.snippet.title", "items.snippet.description", "items.statistics.viewCount",
               "items.statistics.likeCount", "items.statistics.commentCount", "items.contentDetails.duration",
               "items.snippet.publishedAt", "items.snippet.channelTitle", None, "items.snippet.tags",
               "items.snippet.categoryId", None, None, None),
    "lobstr": ("results.title", "results.description", "results.views", "results.likes", "results.comments_count",
               "results.duration_seconds", "results.published_at", "results.channel.title",
               "results.channel.subscribers", "results.keywords", "results.category", "results.chapters",
               "results.most_replayed", "results.captions"),
    "serpapi": ("title", "description.content", "extracted_views", "extracted_likes", "extracted_comment_count",
                "length_seconds",
                "published_date", "channel.name", "channel.extracted_subscribers", "keywords", "category", "chapters",
                "most_replayed", None),
    "searchapi": ("video.title", "video.description", "video.views", "video.likes", "comment.total",
                  "video.length_seconds", "video.published_time", "channel.name", "channel.subscribers",
                  "video.keywords", "video.category", "chapters", None, "available_transcripts_languages"),
    "supadata": ("title", "description", "viewCount", "likeCount", None, "duration", "uploadDate", "channel.name", None,
                 "tags", None, None, None, "transcriptLanguages"),
    "transcriptapi": ("title", "description", "viewCountText", "likeCountText", None, None, "publishDate",
                      "channel.name", "channel.subscriberCountText", None, None, None, None, None),
    "scrapecreators": ("title", "description", "viewCountInt", "likeCountInt", "commentCountInt", "durationMs",
                       "publishDate", "channel.title", "ownerByline.subscriberCountText", "keywords", "genre",
                       "chapters", "most_replayed", "captionTracks"),
    "apify": ("title", "text", "viewCount", "likes", "commentsCount", "duration", "date", "channelName",
              "numberOfSubscribers", None, None, None, None, "subtitles"),
    "brightdata": ("title", "description", "views", "likes", "num_comments", "video_length", "date_posted", "youtuber",
                   "subscribers", "tags", "category", "chapters", None, "transcript_language"),
}


# youtube.com's own page keywords, which an answer may carry for a video without tags: not the video's tags.
GENERIC = ["video", "sharing", "camera phone", "video phone", "free", "upload"]


def present(v):
    if v is None or v is False or v == GENERIC:
        return False
    if isinstance(v, (str, list, dict)):
        return len(v) > 0
    return True


def record(api, v):
    """The video's record in the answer, or None when the call failed or returned no video."""
    f = ROOT / "raw" / api / "get" / f"{v}-0.json"
    a = json.loads(f.read_text())
    if a["status"] not in (200, 201) or a["json"] is None:
        return a, None
    j = a["json"]
    if isinstance(j, list):
        j = j[0] if j and isinstance(j[0], dict) and not j[0].get("error") else None
    elif api == "google" and not j.get("items"):
        j = None
    return a, j


def table():
    vids = [v["id"] for v in json.loads((ROOT / "videos.json").read_text())]
    out = {}
    for api, paths in PATHS.items():
        got = {f: 0 for f in FIELDS}
        ok, secs, size = 0, [], []
        for v in vids:
            a, j = record(api, v)
            secs.append(a["seconds"])
            if j is None:
                continue
            ok += 1
            size.append(a["bytes"])
            for f, p in zip(FIELDS, paths):
                if p and present(dig(j, p)):
                    got[f] += 1
        out[api] = {"videos": ok, "fields": got, "seconds": secs, "bytes": size}
    return vids, out


if __name__ == "__main__":
    import statistics
    vids, t = table()
    print("api".ljust(15), "ok ", " ".join(f[:6].rjust(6) for f in FIELDS), " med_s")
    for api, r in t.items():
        print(api.ljust(15), str(r["videos"]).rjust(2), " ", " ".join(str(r["fields"][f]).rjust(6) for f in FIELDS),
              f"{statistics.median(r['seconds']):6.1f}")
