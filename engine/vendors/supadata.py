"""Supadata: api.supadata.ai/v1, x-api-key, 1 credit a search page (supadata.ai/pricing)."""
from engine.http import call, key
from engine.read import d

KEY = "SUPADATA_API_KEY"


def balance():
    j = d(call("GET", "https://api.supadata.ai/v1/me", headers={"x-api-key": key(KEY)}, timeout=30)["json"])
    return {"plan": j.get("plan"), "max_credits": j.get("maxCredits"), "used_credits": j.get("usedCredits")}


class youtube_videos_search:
    """/v1/youtube/search: query, type all (its default), no limit (one page and its nextPageToken)
    (docs.supadata.ai/api-reference/endpoint/youtube/search)."""
    def search(s):
        return youtube_videos_search.page(s, 1, None)

    def page(s, n, prev):
        token = d(d(prev).get("json")).get("nextPageToken")
        if n > 1 and not token:
            return None
        return call("GET", "https://api.supadata.ai/v1/youtube/search", headers={"x-api-key": key(KEY)},
                    params={"query": s["query"], **({"nextPageToken": token} if n > 1 else {})})

    def records(j):
        return [{"id": x.get("id")} for x in j.get("results") or [] if x.get("type") == "video" and x.get("id")]
