"""OpenWeb Ninja: api.openwebninja.com, x-api-key, 1 request a call. No balance route: its quota headers are kept with
each answer."""
from engine.http import call, key
from engine import read

KEY = "OPENWEBNINJA_API_KEY"


class zillow_homes_search:
    """Real-Time Zillow Data, /search: location, home_status FOR_SALE, page (openwebninja.com/api/real-time-zillow-data).
    Its answer has no next link: the depth stops on an empty page."""
    def search(s):
        return zillow_homes_search.page(s, 1, None)

    def page(s, n, prev):
        return call("GET", "https://api.openwebninja.com/realtime-zillow-data/search",
                    params={"location": s["location"], "home_status": "FOR_SALE", "page": n}, headers={"x-api-key": key(KEY)})

    def records(j):
        d = (j or {}).get("data") if isinstance(j, dict) else None
        return read.homes((x.get("zpid"), x) for x in d if isinstance(x, dict)) if isinstance(d, list) else []
