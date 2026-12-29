"""TranscriptAPI: transcriptapi.com/api/v2, Bearer key, 1 credit a page (transcriptapi.com/openapi.json,
transcriptapi.com/pricing). No balance route."""
from engine.http import call, key
from engine.read import d

KEY = "TRANSCRIPTAPI_API_KEY"


class youtube_videos_search:
    """/api/v2/youtube/search: q, type video (its default); the next page: continuation, the answer's
    continuation_token while has_more."""
    def search(s):
        return youtube_videos_search.page(s, 1, None)

    def page(s, n, prev):
        j = d(d(prev).get("json"))
        token = j.get("continuation_token") if j.get("has_more") else None
        if n > 1 and not token:
            return None
        return call("GET", "https://transcriptapi.com/api/v2/youtube/search", headers={"Authorization": f"Bearer {key(KEY)}"},
                    params={"continuation": token} if n > 1 else {"q": s["query"]})

    def records(j):
        return [{"id": x.get("videoId")} for x in j.get("results") or [] if x.get("type", "video") == "video" and x.get("videoId")]
