"""The videos of one answer, read where each API puts the search's video results: its main list. The page's Shorts
shelves, ads, channels and playlists are left apart (as in the YouTube article test); shorts() counts the shelves'
shorts, for the summary only."""


def _ok(a):
    return a.get("status") in (200, 201) and a.get("json") is not None


def ids(vendor, a):
    """Video ids of the main list, in the API's order (duplicates kept: report.py counts them as returned)."""
    if not _ok(a):
        return []
    j = a["json"]
    if vendor == "lobstr":
        # 1.2.0 (28/12) puts the Shorts shelves' videos in its list, in their place (`shelf`): left apart, as SerpApi's
        # and SearchApi's shelves are.
        return [x.get("id") for x in j.get("results") or [] if x.get("id") and not x.get("shelf")]
    if vendor == "google":
        return [(x.get("id") or {}).get("videoId") for x in j.get("items") or [] if (x.get("id") or {}).get("videoId")]
    if vendor == "serpapi":
        return [x.get("video_id") for x in j.get("video_results") or [] if x.get("video_id")]
    if vendor == "searchapi":
        return [x.get("id") for x in j.get("videos") or [] if x.get("id")]
    if vendor == "supadata":
        return [x.get("id") for x in j.get("results") or [] if x.get("type") == "video" and x.get("id")]
    if vendor == "transcriptapi":
        return [x.get("videoId") for x in j.get("results") or [] if x.get("type", "video") == "video" and x.get("videoId")]
    if vendor == "apify":
        items = j if isinstance(j, list) else []
        return [x.get("id") for x in items if isinstance(x, dict) and x.get("id") and x.get("type", "video") == "video"]
    raise KeyError(vendor)


def shorts(vendor, a):
    """Shorts the answer holds beside its main list (the page's Shorts shelves)."""
    if not _ok(a):
        return 0
    j = a["json"]
    if vendor == "serpapi":
        return sum(len(g.get("shorts") or []) for g in j.get("shorts_results") or [])
    if vendor == "searchapi":
        return sum(len(g.get("items") or []) for g in j.get("shorts") or [])
    if vendor == "lobstr":
        return sum(1 for x in j.get("results") or [] if x.get("shelf"))
    if vendor == "apify" and isinstance(j, list):
        return sum(1 for x in j if isinstance(x, dict) and x.get("type") == "shorts")
    return 0
