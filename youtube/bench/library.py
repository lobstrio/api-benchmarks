"""The free Python library youtube-transcript-api (1.2.6, MIT), run from this computer (a home connection, no proxy)
on the 20 videos of videos.json, one attempt each: its own README says YouTube blocks most cloud providers' IPs.
    pip install youtube-transcript-api==1.2.6 && python3 bench/library.py"""
import json, time
from youtube_transcript_api import YouTubeTranscriptApi
from common import ROOT, save
from run import log

if __name__ == "__main__":
    api = YouTubeTranscriptApi()
    for v in json.loads((ROOT / "videos.json").read_text()):
        t0 = time.perf_counter()
        try:
            t = api.fetch(v["id"])
            out = {"status": 200, "json": {"language": t.language_code, "generated": t.is_generated,
                                           "snippets": [{"text": s.text, "start": s.start, "duration": s.duration}
                                                        for s in t.snippets]}}
        except Exception as e:
            out = {"status": None, "json": None, "text": f"{type(e).__name__}: {str(e)[:300]}"}
        out["seconds"], out["bytes"] = round(time.perf_counter() - t0, 3), len(json.dumps(out.get("json") or ""))
        save("library", "transcript", f"{v['id']}-0", out)
        log({"api": "library", "job": "transcript", "target": v["id"], "call": 0, "status": out["status"],
             "seconds": out["seconds"], "bytes": out["bytes"], "items": None,
             "error": out.get("text"), "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())})
