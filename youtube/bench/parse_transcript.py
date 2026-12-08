"""What each API's transcript answer holds: its lines (with their start time when given) and its words. The words are
compared with those of the video's caption track as the free youtube-transcript-api library read it from this
computer (`library`), when it read one."""
import json, re, statistics
from common import ROOT


def segs(api, j):
    """[(start_seconds or None, text)] of a transcript answer."""
    if api == "lobstr":
        r = (j.get("results") or [{}])[0]
        return [(s.get("start_ms", 0) / 1000, s.get("text") or "") for s in r.get("segments") or []]
    if api == "serpapi":
        return [(s.get("start_ms", 0) / 1000, s.get("snippet") or "") for s in j.get("transcript") or []]
    if api == "searchapi":
        return [(s.get("start"), s.get("text") or "") for s in j.get("transcripts") or []]
    if api == "supadata":
        c = j.get("content")
        if isinstance(c, str):
            return [(None, c)]
        return [(s.get("offset", 0) / 1000, s.get("text") or "") for s in c or []]
    if api == "transcriptapi":
        t = j.get("transcript")
        if isinstance(t, str):
            return [(None, t)]
        return [(s.get("start"), s.get("text") or "") for s in t or []]
    if api == "scrapecreators":
        return [(int(s.get("startMs") or 0) / 1000, s.get("text") or "") for s in j.get("transcript") or []]
    if api == "apify":
        r = j[0] if isinstance(j, list) and j else {}
        if not r.get("success", True):
            return []
        return [(s.get("start"), s.get("text") or "") for s in r.get("timestamped") or []]
    if api == "brightdata":
        r = j[0] if isinstance(j, list) and j else {}
        f = r.get("formatted_transcript")
        if f:
            return [(s.get("start_time"), s.get("text") or "") for s in f]
        return [(None, r["transcript"])] if r.get("transcript") else []
    if api == "library":
        return [(s["start"], s["text"]) for s in j.get("snippets") or []]
    return []


def words(ss):
    return len(re.findall(r"[A-Za-z0-9']+", " ".join(t for _, t in ss)))


def answer(api, v):
    job = "get" if api == "brightdata" else "transcript"
    f = ROOT / "raw" / api / job / f"{v}-0.json"
    a = json.loads(f.read_text())
    if a["status"] not in (200, 201) or a["json"] is None:
        return a, []
    return a, segs(api, a["json"])


APIS = ["lobstr", "serpapi", "searchapi", "supadata", "transcriptapi", "scrapecreators", "apify", "brightdata",
        "library"]


def table():
    vids = [v["id"] for v in json.loads((ROOT / "videos.json").read_text())]
    ref = {v: words(answer("library", v)[1]) for v in vids}
    out = {}
    for api in APIS:
        got, timed, ratio, secs = 0, 0, [], []
        for v in vids:
            a, ss = answer(api, v)
            secs.append(a["seconds"])
            w = words(ss)
            if not w:
                continue
            got += 1
            timed += all(s is not None for s, _ in ss) and len(ss) > 1
            if ref[v]:
                ratio.append(w / ref[v])
        out[api] = {"transcripts": got, "timed": timed, "words_vs_track": round(statistics.median(ratio), 2) if ratio
                    else None, "seconds": secs}
    return vids, out


if __name__ == "__main__":
    vids, t = table()
    for api, r in t.items():
        print(f"{api:15} transcripts={r['transcripts']:2}/20 timed={r['timed']:2} words_vs_track={r['words_vs_track']}"
              f" med_s={statistics.median(r['seconds']):.1f}")
