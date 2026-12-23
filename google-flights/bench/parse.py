"""Reads each API's answer, as it gives it:
    itineraries(api, json): the answer's itineraries, in its order (the top flights first where the API splits them);
    price(api, itinerary): an itinerary's price in USD, or None when the answer gives none;
    options(api, json): a trip's booking options;
    is_airline(api, option): True when the airline sells it, False for a travel agency, None when the answer does not
    say;
    seller(api, option): the name of who sells a booking option, as the answer gives it."""


def _list(x):
    return x if isinstance(x, list) else []


def itineraries(api, j):
    if api == "lobstr":
        return _list(j.get("results"))
    if api in ("serpapi", "searchapi", "scrapingdog"):
        return _list(j.get("best_flights")) + _list(j.get("other_flights"))
    if api == "hasdata":
        return _list(j.get("bestFlights")) + _list(j.get("otherFlights"))
    if api == "rapidapi":
        its = ((j.get("data") or {}).get("itineraries") or {}) if isinstance(j, dict) else {}
        return _list(its.get("topFlights")) + _list(its.get("otherFlights"))
    if api == "apify":
        return [r for r in _list(j) if r.get("type") in (None, "flight")]
    if api == "brightdata":
        return [f for r in _list(j) for f in _list(r.get("flights"))]
    if api == "fast_flights":
        return _list(j)
    return []


def price(api, it):
    p = it.get("price")
    if isinstance(p, dict):
        p = p.get("amount")
    if isinstance(p, str):
        p = p.replace("$", "").replace(",", "").strip()
        try:
            p = float(p)
        except ValueError:
            p = None
    return float(p) if isinstance(p, (int, float)) and p > 0 else None


def options(api, j):
    if api == "lobstr":
        return _list(j.get("results"))
    if api in ("serpapi", "searchapi", "scrapingdog"):
        return _list(j.get("booking_options"))
    if api == "hasdata":
        return _list(j.get("bookingOptions"))
    if api == "rapidapi":
        return _list(j.get("data")) if isinstance(j, dict) else []
    if api == "apify":
        its = itineraries(api, j)
        return _list(its[0].get("bookingOptions")) if its else []
    return []


def is_airline(api, o):
    if api == "lobstr":
        return all(s.get("is_airline") for s in o.get("sellers") or [])
    if api in ("serpapi", "searchapi", "scrapingdog"):
        t = o.get("together") or o
        return t.get("airline") if isinstance(t.get("airline"), bool) else None
    if api == "apify":
        return o.get("isAirline")
    if api == "rapidapi":
        return o.get("is_airline")
    return None


def seller(api, o):
    if api == "lobstr":
        return " + ".join(s.get("name") or "" for s in o.get("sellers") or []) or None
    if api in ("serpapi", "searchapi", "scrapingdog"):
        return (o.get("together") or o).get("book_with")
    if api == "hasdata":
        return (o.get("together") or o).get("bookWith")
    if api == "rapidapi":
        return o.get("title")
    if api == "apify":
        return o.get("seller") or o.get("name")
    return None
