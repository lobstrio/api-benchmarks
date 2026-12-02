"""Google Places API (New): the official reference. Text Search for the 4 searches, Place Details for the places.
Docs: developers.google.com/maps/documentation/places/web-service (read 01/12/2026)."""
from common import call, env

FIELDS = ["id", "displayName", "formattedAddress", "location", "nationalPhoneNumber", "internationalPhoneNumber",
          "websiteUri", "rating", "userRatingCount", "regularOpeningHours", "types", "primaryTypeDisplayName",
          "googleMapsUri", "businessStatus"]


def search(s):
    k = env()["GOOGLE_MAPS_API_KEY"]
    return call("POST", "https://places.googleapis.com/v1/places:searchText",
                headers={"X-Goog-Api-Key": k, "X-Goog-FieldMask": ",".join("places." + f for f in FIELDS)},
                json={"textQuery": s["query"], "pageSize": 20, "languageCode": "en", "regionCode": "us",
                      "locationBias": {"circle": {"center": {"latitude": s["lat"], "longitude": s["lng"]},
                                                  "radius": 3000.0}}})


def get(place_id, reviews=False):
    k = env()["GOOGLE_MAPS_API_KEY"]
    fields = FIELDS + (["reviews"] if reviews else [])
    return call("GET", f"https://places.googleapis.com/v1/places/{place_id}",
                headers={"X-Goog-Api-Key": k, "X-Goog-FieldMask": ",".join(fields)}, params={"languageCode": "en"})


def photos(place_id):
    """The `photos` field of Place Details (IDs Only SKU): up to 10 photo references with size and author."""
    k = env()["GOOGLE_MAPS_API_KEY"]
    return call("GET", f"https://places.googleapis.com/v1/places/{place_id}",
                headers={"X-Goog-Api-Key": k, "X-Goog-FieldMask": "id,photos"}, params={"languageCode": "en"})
