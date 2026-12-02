"""One adapter per vendor, from each vendor's own docs (read 01/12/2026): search(s) for a search of inputs.json,
get(place) and reviews(place) for a place (Google's place id, plus its data id where the vendor needs it).
Each returns the raw answer of one call (common.call); parse.py reads them. Default settings, one attempt."""
import base64
from common import call, env


def ll(s):
    return f"@{s['lat']},{s['lng']},{s['zoom']}z"


# SerpApi: serpapi.com/google-maps-api, /maps-place-results, /google-maps-reviews-api
class serpapi:
    def photos(p):
        return call("GET", "https://serpapi.com/search.json", params={"engine": "google_maps_photos", "data_id": p["data_id"],
                    "hl": "en", "api_key": env()["SERPAPI_API_KEY"]})

    def search(s):
        return call("GET", "https://serpapi.com/search.json", params={"engine": "google_maps", "type": "search",
                    "q": s["query"], "ll": ll(s), "hl": "en", "gl": "us", "api_key": env()["SERPAPI_API_KEY"]})

    def get(p):
        return call("GET", "https://serpapi.com/search.json", params={"engine": "google_maps", "place_id": p["place_id"],
                    "hl": "en", "gl": "us", "api_key": env()["SERPAPI_API_KEY"]})

    def reviews(p):
        return call("GET", "https://serpapi.com/search.json", params={"engine": "google_maps_reviews",
                    "place_id": p["place_id"], "sort_by": "newestFirst", "hl": "en", "api_key": env()["SERPAPI_API_KEY"]})


# SearchApi.io: searchapi.io/docs/google-maps, /google-maps-place, /google-maps-reviews
class searchapi:
    URL = "https://www.searchapi.io/api/v1/search"

    def photos(p):
        return call("GET", searchapi.URL, params={"engine": "google_maps_photos", "data_id": p["data_id"], "hl": "en",
                    "api_key": env()["SEARCHAPI_API_KEY"]})

    def search(s):
        return call("GET", searchapi.URL, params={"engine": "google_maps", "q": s["query"], "ll": ll(s), "hl": "en",
                    "gl": "us", "api_key": env()["SEARCHAPI_API_KEY"]})

    def get(p):
        return call("GET", searchapi.URL, params={"engine": "google_maps_place", "place_id": p["place_id"], "hl": "en",
                    "gl": "us", "api_key": env()["SEARCHAPI_API_KEY"]})

    def reviews(p):
        return call("GET", searchapi.URL, params={"engine": "google_maps_reviews", "place_id": p["place_id"],
                    "sort_by": "newest", "hl": "en", "api_key": env()["SEARCHAPI_API_KEY"]})


# Serper: serper.dev (maps 3 credits, reviews 1 credit, per its playground)
class serper:
    def _post(path, body):
        return call("POST", f"https://google.serper.dev/{path}", headers={"X-API-KEY": env()["SERPER_API_KEY"]},
                    json={"gl": "us", "hl": "en", **body})

    def search(s):
        return serper._post("maps", {"q": s["query"], "ll": ll(s)})

    def get(p):
        return serper._post("maps", {"placeId": p["place_id"]})

    def reviews(p):
        return serper._post("reviews", {"placeId": p["place_id"], "sortBy": "newest"})


# Scrapingdog: scrapingdog.com/documentation/google-maps-api (5 credits a call)
class scrapingdog:
    def photos(p):
        return call("GET", "https://api.scrapingdog.com/google_maps/photos", params={"api_key": env()["SCRAPINGDOG_API_KEY"],
                    "data_id": p["data_id"]})

    def search(s):
        return call("GET", "https://api.scrapingdog.com/google_maps", params={"api_key": env()["SCRAPINGDOG_API_KEY"],
                    "query": s["query"], "ll": ll(s)})

    def get(p):
        return call("GET", "https://api.scrapingdog.com/google_maps/places", params={"api_key": env()["SCRAPINGDOG_API_KEY"],
                    "place_id": p["place_id"]})

    def reviews(p):
        q = {"api_key": env()["SCRAPINGDOG_API_KEY"], "sort_by": "newestFirst"}
        q.update({"data_id": p["data_id"]} if p.get("data_id") else {"place_id": p["place_id"]})
        return call("GET", "https://api.scrapingdog.com/google_maps/reviews", params=q)


# HasData: docs.hasdata.com/apis/google-maps (10 credits a call)
class hasdata:
    def photos(p):
        return hasdata._get("photos", {"dataId": p["data_id"]})

    def _get(path, q):
        return call("GET", f"https://api.hasdata.com/scrape/google-maps/{path}", params=q,
                    headers={"x-api-key": env()["HASDATA_API_KEY"], "Content-Type": "application/json"})

    def search(s):
        return hasdata._get("search", {"q": s["query"], "ll": ll(s)})

    def get(p):
        return hasdata._get("place", {"placeId": p["place_id"]})

    def reviews(p):
        return hasdata._get("reviews", {"placeId": p["place_id"], "sortBy": "newestFirst"})


# DataForSEO: docs.dataforseo.com/v3 (Maps SERP live; My Business Info live; Google Reviews task, no live mode)
class dataforseo:
    def _auth():
        k = env()
        return {"Authorization": "Basic " + base64.b64encode(f"{k['DATAFORSEO_LOGIN']}:{k['DATAFORSEO_PASSWORD']}".encode()).decode()}

    def search(s):
        return call("POST", "https://api.dataforseo.com/v3/serp/google/maps/live/advanced", headers=dataforseo._auth(),
                    json=[{"keyword": s["query"], "location_coordinate": f"{s['lat']},{s['lng']},{s['zoom']}z",
                           "language_code": "en", "depth": 20}])

    def get(p):
        return call("POST", "https://api.dataforseo.com/v3/business_data/google/my_business_info/live",
                    headers=dataforseo._auth(), json=[{"keyword": f"place_id:{p['place_id']}", "location_code": 2840,
                                                       "language_code": "en"}])


# Apify: compass/crawler-google-places and compass/Google-Maps-Reviews-Scraper, run synchronously
class apify:
    def photos(p):
        return apify._run("compass~crawler-google-places", {"placeIds": [p["place_id"]], "maxImages": 10, "language": "en"})

    def _run(actor, body):
        return call("POST", f"https://api.apify.com/v2/acts/{actor}/run-sync-get-dataset-items",
                    params={"token": env()["APIFY_TOKEN"]}, json=body, timeout=300)

    def search(s):
        return apify._run("compass~crawler-google-places", {"searchStringsArray": [s["query"]],
                          "customGeolocation": {"type": "Point", "coordinates": [s["lng"], s["lat"]], "radiusKm": 3},
                          "maxCrawledPlacesPerSearch": 20, "language": "en"})

    def get(p):
        return apify._run("compass~crawler-google-places", {"placeIds": [p["place_id"]], "language": "en"})

    def reviews(p):
        return apify._run("compass~Google-Maps-Reviews-Scraper", {"placeIds": [p["place_id"]], "maxReviews": 20,
                          "reviewsSort": "newest", "language": "en"})


# Outscraper: app.outscraper.com/api-docs (Python SDK: /google-maps-search, /maps/reviews-v3)
class outscraper:
    def photos(p):
        return call("GET", "https://api.app.outscraper.com/maps/photos-v3", headers={"X-API-KEY": env()["OUTSCRAPER_API_KEY"]},
                    params={"query": p["place_id"], "photosLimit": 10, "limit": 1, "language": "en", "async": "false"}, timeout=300)

    def search(s):
        return call("POST", "https://api.app.outscraper.com/google-maps-search", headers={"X-API-KEY": env()["OUTSCRAPER_API_KEY"]},
                    json={"query": [s["query"]], "limit": 20, "language": "en", "region": "US",
                          "coordinates": f"{s['lat']},{s['lng']}", "async": False}, timeout=300)

    def get(p):
        return call("POST", "https://api.app.outscraper.com/google-maps-search", headers={"X-API-KEY": env()["OUTSCRAPER_API_KEY"]},
                    json={"query": [p["place_id"]], "limit": 1, "language": "en", "region": "US", "async": False}, timeout=300)

    def reviews(p):
        return call("GET", "https://api.app.outscraper.com/maps/reviews-v3", headers={"X-API-KEY": env()["OUTSCRAPER_API_KEY"]},
                    params={"query": p["place_id"], "reviewsLimit": 20, "sort": "newest", "language": "en", "async": "false"},
                    timeout=300)


# Piloterr: docs.piloterr.com/google-maps (3 credits a call; search only)
class piloterr:
    def search(s):
        return call("GET", "https://api.piloterr.com/v2/google/maps", headers={"x-api-key": env()["PILOTERR_API_KEY"]},
                    params={"query": f"{s['query']} {s['city']}"})


# ScrapeBadger: scrapebadger.com /v1/google/maps/{search,place,reviews} (20 credits a call)
class scrapebadger:
    def photos(p):
        return scrapebadger._get("photos", {"data_id": p["data_id"]})

    def _get(path, q):
        return call("GET", f"https://scrapebadger.com/v1/google/maps/{path}", params={"gl": "us", "hl": "en", **q},
                    headers={"x-api-key": env()["SCRAPEBADGER_API_KEY"]})

    def search(s):
        return scrapebadger._get("search", {"q": s["query"], "ll": ll(s)})

    def get(p):
        return scrapebadger._get("place", {"place_id": p["place_id"]})

    def reviews(p):
        return scrapebadger._get("reviews", {"data_id": p.get("data_id"), "sort_by": "newestFirst"})


# lobstr.io: api.lobstr.io/v2/catalog (google_maps/places/search, places/get, reviews/list; 1 credit a call each)
class lobstr:
    def photos(p):
        return lobstr._run("photos/list", {"place": p["place_id"], "language": "en"})

    def _run(operation, options):
        return call("POST", "https://api.lobstr.io/v2/run", headers={"Authorization": f"Bearer {env()['LOBSTR_API_KEY']}"},
                    json={"source": "google_maps", "operation": operation, "options": options})

    def search(s):
        return lobstr._run("places/search", {"query": s["query"], "near": {"lat": s["lat"], "lng": s["lng"]},
                           "zoom": s["zoom"], "language": "en", "country": "us"})

    def get(p):
        return lobstr._run("places/get", {"place": p["place_id"], "language": "en", "country": "us"})

    def reviews(p):
        return lobstr._run("reviews/list", {"place": p["place_id"], "sort": "newest", "language": "en"})


# Bright Data: Scraper API, Google Maps full info (gd_m8ebnr0q2qlklc02fz) and reviews (gd_luzfs1dn2oa0teb81), by URL,
# synchronous /datasets/v3/scrape (docs.brightdata.com, read 01/12/2026). No search by point in these datasets.
class brightdata:
    def _scrape(dataset, inputs):
        return call("POST", "https://api.brightdata.com/datasets/v3/scrape", timeout=300,
                    params={"dataset_id": dataset, "notify": "false", "include_errors": "true", "format": "json"},
                    headers={"Authorization": f"Bearer {env()['BRIGHTDATA_API_TOKEN']}"}, json={"input": inputs})

    def url(p):
        return f"https://www.google.com/maps/place/?q=place_id:{p['place_id']}"

    def get(p):
        return brightdata._scrape("gd_m8ebnr0q2qlklc02fz", [{"url": brightdata.url(p)}])

    def reviews(p):
        return brightdata._scrape("gd_luzfs1dn2oa0teb81", [{"url": brightdata.url(p), "days_limit": 3650}])


# Google Places API (New), the official API: Text Search, Place Details, and Place Details with `reviews` (5 at most).
class google:
    def photos(p):
        import google as g
        return g.photos(p["place_id"])

    def search(s):
        import google as g
        return g.search(s)

    def get(p):
        import google as g
        return g.get(p["place_id"])

    def reviews(p):
        import google as g
        return g.get(p["place_id"], reviews=True)


ALL = {c.__name__: c for c in (serpapi, searchapi, serper, scrapingdog, hasdata, dataforseo, apify, outscraper,
                               piloterr, scrapebadger, lobstr, brightdata, google)}
