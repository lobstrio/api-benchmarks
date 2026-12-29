"""ScrapeBadger: scrapebadger.com/v1, x-api-key, 20 credits a call."""
from engine.http import call, key
from engine import read
from engine.vendors import serpapi

KEY = "SCRAPEBADGER_API_KEY"


class google_maps_places_search:
    """/v1/google/maps/search: q, ll, gl us, hl en."""
    def search(s):
        return call("GET", "https://scrapebadger.com/v1/google/maps/search",
                    params={"gl": "us", "hl": "en", "q": s["query"], "ll": read.ll(s)}, headers={"x-api-key": key(KEY)})

    records = serpapi.places
