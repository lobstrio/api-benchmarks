"""The videos of each API's search page, read where each API puts them (its shorts, ads and channels left apart)."""
import json
from common import ROOT, video_id

WHERE = {"google": lambda j: j.get("items"), "lobstr": lambda j: j.get("results"),
         "serpapi": lambda j: j.get("video_results"), "searchapi": lambda j: j.get("videos"),
         "supadata": lambda j: [x for x in j.get("results") or [] if x.get("type", "video") == "video"],
         "transcriptapi": lambda j: j.get("results"), "scrapecreators": lambda j: j.get("videos"),
         "apify": lambda j: j, "brightdata": lambda j: j}


def search_videos(api):
    a = json.loads((ROOT / "raw" / api / "search" / "query-0.json").read_text())
    if a["status"] not in (200, 201):
        return a, []
    return a, [x for x in WHERE[api](a["json"]) or [] if video_id(x)]


def ids(api):
    out = []
    for x in search_videos(api)[1]:
        v = video_id(x)
        if v not in out:
            out.append(v)
    return out


if __name__ == "__main__":
    for api in WHERE:
        a, vs = search_videos(api)
        print(f"{api:15} {a['status']} {a['seconds']:7.1f}s videos={len(vs)} first3={ids(api)[:3]}")
