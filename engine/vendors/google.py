"""Google's official APIs: Places API (New) and YouTube Data API v3, each with its own key."""
from engine.http import call, key
from engine import read
from engine.read import d

PLACES = ["id", "displayName", "formattedAddress", "location", "nationalPhoneNumber", "internationalPhoneNumber",
          "websiteUri", "rating", "userRatingCount", "regularOpeningHours", "types", "primaryTypeDisplayName",
          "googleMapsUri", "businessStatus"]


class google_maps_places_search:
    """Places API (New), Text Search: 20 places biased to a 3 km circle around the point, language en, region us
    (developers.google.com/maps/documentation/places/web-service, read 01/12/2026). The depth asks only the ids and
    pages by nextPageToken (Google stops at 60 places)."""
    URL = "https://places.googleapis.com/v1/places:searchText"

    def _body(s):
        return {"textQuery": s["query"], "pageSize": 20, "languageCode": "en", "regionCode": "us",
                "locationBias": {"circle": {"center": {"latitude": s["lat"], "longitude": s["lng"]}, "radius": 3000.0}}}

    def search(s):
        return call("POST", google_maps_places_search.URL,
                    headers={"X-Goog-Api-Key": key("GOOGLE_MAPS_API_KEY"),
                             "X-Goog-FieldMask": ",".join("places." + f for f in PLACES)},
                    json=google_maps_places_search._body(s))

    def page(s, n, prev):
        token = d(d(prev).get("json")).get("nextPageToken")
        if n > 1 and not token:
            return None
        body = google_maps_places_search._body(s)
        if n > 1:
            body["pageToken"] = token
        return call("POST", google_maps_places_search.URL, json=body, timeout=60,
                    headers={"X-Goog-Api-Key": key("GOOGLE_MAPS_API_KEY"), "X-Goog-FieldMask": "places.id,nextPageToken"})

    def records(j):
        out = []
        for r in j.get("places") or []:
            loc = r.get("location") or {}
            out.append({"id": r.get("id"), "data_id": None, "name": (r.get("displayName") or {}).get("text"),
                        "categories": r.get("types"), "address": r.get("formattedAddress"),
                        "coordinates": loc.get("latitude") is not None, "lat": loc.get("latitude"), "lng": loc.get("longitude"),
                        "rating_v": r.get("rating"), "count_v": r.get("userRatingCount"), "phone": r.get("nationalPhoneNumber"),
                        "website": r.get("websiteUri"),
                        "rating": r.get("rating") is not None and r.get("userRatingCount") is not None,
                        "hours": read.hours(r.get("regularOpeningHours"))})
        return out


class youtube_videos_search:
    """YouTube Data API v3, search.list: part snippet, type video, regionCode US, maxResults 20 (its default is 5), the
    size of a page on youtube.com; 100 quota units a call (developers.google.com/youtube/v3/docs/search/list). The next
    page: pageToken, the answer's nextPageToken."""
    def search(s):
        return youtube_videos_search.page(s, 1, None)

    def page(s, n, prev):
        token = d(d(prev).get("json")).get("nextPageToken")
        if n > 1 and not token:
            return None
        q = {"part": "snippet", "q": s["query"], "type": "video", "maxResults": 20, "regionCode": "US",
             "key": key("YOUTUBE_API_KEY")}
        if n > 1:
            q["pageToken"] = token
        return call("GET", "https://www.googleapis.com/youtube/v3/search", params=q)

    def records(j):
        return [{"id": (x.get("id") or {}).get("videoId")} for x in j.get("items") or [] if (x.get("id") or {}).get("videoId")]
