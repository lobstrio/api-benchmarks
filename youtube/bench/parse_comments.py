"""What each API's first page of comments holds, for the first video of videos.json: how many comments, and in how
many of them the same basket of fields: text, author, likes, replies count, date."""
import json
from common import ROOT
from parse_get import dig, present

FIELDS = ["text", "author", "likes", "replies", "date"]
WHERE = {  # the comments list of the answer (the last call of the job), then each field's path in a comment
    "google": ("items", ("snippet.topLevelComment.snippet.textDisplay", "snippet.topLevelComment.snippet.authorDisplayName",
                         "snippet.topLevelComment.snippet.likeCount", "snippet.totalReplyCount",
                         "snippet.topLevelComment.snippet.publishedAt")),
    "lobstr": ("results", ("text", "author.name", "likes", "reply_count", "published_text")),
    "serpapi": ("comments", ("content", "channel.name", "extracted_vote_count", "reply_count", "published_date")),
    "searchapi": ("comments", ("text", "channel.handle", "likes", "replies", "published_date")),
    "scrapecreators": ("comments", ("content", "author.name", "engagement.likes", "engagement.replies", "publishedTimeText")),
    "apify": (None, ("comment", "author", "voteCount", "replyCount", "publishedTimeText")),
    "brightdata": (None, ("comment_text", "username", "likes", "replies", "date")),
}


def comments(api, v):
    files = sorted((ROOT / "raw" / api / "comments").glob(f"{v}-*.json"))
    a = json.loads(files[-1].read_text())
    seconds = sum(json.loads(f.read_text())["seconds"] for f in files)
    if a["status"] not in (200, 201) or a["json"] is None:
        return a, seconds, len(files), []
    where = WHERE[api][0]
    return a, seconds, len(files), (a["json"] if where is None else dig(a["json"], where) if "." in where
                                    else a["json"].get(where)) or []


def table():
    v = json.loads((ROOT / "videos.json").read_text())[0]["id"]
    out = {}
    for api, (_, paths) in WHERE.items():
        a, secs, calls, cs = comments(api, v)
        out[api] = {"comments": len(cs), "calls": calls, "seconds": round(secs, 1),
                    "fields": {f: sum(present(dig(c, p)) for c in cs) for f, p in zip(FIELDS, paths)}}
    return v, out


if __name__ == "__main__":
    v, t = table()
    print("video", v)
    for api, r in t.items():
        print(f"{api:15} comments={r['comments']:5} calls={r['calls']} s={r['seconds']:6.1f} {r['fields']}")
