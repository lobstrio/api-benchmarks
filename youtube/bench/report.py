"""results/*.json and results/summary.md from the raw answers (raw/, kept private), through the parse_*.py modules."""
import json, statistics
from common import ROOT
import parse_comments, parse_get, parse_search, parse_transcript

NAMES = {"google": "YouTube Data API", "lobstr": "lobstr.io", "serpapi": "SerpApi", "searchapi": "SearchApi",
         "supadata": "Supadata", "transcriptapi": "TranscriptAPI", "scrapecreators": "ScrapeCreators",
         "apify": "Apify", "brightdata": "Bright Data", "library": "youtube-transcript-api (library)"}


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def med(xs):
    return round(statistics.median(xs), 1) if xs else "-"


if __name__ == "__main__":
    R = ROOT / "results"
    search = {}
    for api in parse_search.WHERE:
        a, vs = parse_search.search_videos(api)
        search[api] = {"status": a["status"], "seconds": a["seconds"], "videos": len(vs),
                       "in_the_20": sum(v in [x["id"] for x in json.loads((ROOT / "videos.json").read_text())]
                                        for v in parse_search.ids(api))}
    vids, get = parse_get.table()
    _, tr = parse_transcript.table()
    first, com = parse_comments.table()
    for name, d in (("search", search), ("get", get), ("transcript", tr), ("comments", com)):
        (R / f"{name}.json").write_text(json.dumps(d, indent=1))

    md = ["# Results, 8 December 2026", "", '## A search: "how to make sourdough bread", the first page', ""]
    apis = list(search)
    md.append(table(["", *[NAMES[a] for a in apis]],
                    [["seconds", *[round(search[a]["seconds"], 1) for a in apis]],
                     ["videos", *[search[a]["videos"] for a in apis]],
                     ["of the 20 videos below", *[search[a]["in_the_20"] for a in apis]]]))
    md += ["", "Shorts, ads and channels in a search answer are left out of its videos.", "",
           "## 20 videos read whole: answered, median seconds, and how many hold each field", ""]
    apis = list(get)
    md.append(table(["", *[NAMES[a] for a in apis]],
                    [["answered", *[f"{get[a]['videos']}/20" for a in apis]],
                     ["median seconds", *[med(get[a]["seconds"]) for a in apis]],
                     *[[f.replace("_", " "), *[get[a]["fields"][f] for a in apis]] for f in parse_get.FIELDS]]))
    md += ["", "Tags: 15 of the 20 videos have some (YouTube's own page keywords, which one API returns for a video "
           "without tags, are not counted). Chapters: all 20 have them.", "",
           "## The same 20 videos' transcripts", ""]
    apis = list(tr)
    md.append(table(["", *[NAMES[a] for a in apis]],
                    [["transcripts", *[f"{tr[a]['transcripts']}/20" for a in apis]],
                     ["with each line's time", *[tr[a]["timed"] for a in apis]],
                     ["words, against the caption track", *[tr[a]["words_vs_track"] for a in apis]],
                     ["median seconds", *[med(tr[a]["seconds"]) for a in apis]]]))
    md += ["", "The YouTube Data API is not in this table: it lists a video's caption tracks (captions.list, 50 units),",
           "but its captions.download answered 401 \"API keys are not supported by this API. Expected OAuth2 access",
           "token\" for the 20 videos. Bright Data's transcript is a field of its video record (the 20 videos above).",
           "The one video Apify's transcript actor and the library missed has its English track as en-US, not en.", "",
           f"## A page of comments of the first video ({first})", ""]
    apis = list(com)
    md.append(table(["", *[NAMES[a] for a in apis]],
                    [["calls", *[com[a]["calls"] for a in apis]],
                     ["seconds", *[com[a]["seconds"] for a in apis]],
                     ["comments", *[com[a]["comments"] for a in apis]],
                     *[[f, *[com[a]["fields"][f] for a in apis]] for f in parse_comments.FIELDS]]))
    md += ["", "SerpApi reads a video's comments from a token in its video answer: two calls. Bright Data's comments",
           "collection returns every comment it reaches in one call (1,740 here), each billed as a record.",
           "Supadata and TranscriptAPI have no comments endpoint.", ""]
    (R / "summary.md").write_text("\n".join(md))
    print("\n".join(md))
