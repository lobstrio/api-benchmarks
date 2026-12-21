"""One class per API, each called as its own documentation says (read on 21 December 2026), with default settings
unless noted. Three jobs (inputs.json), all on 10 February 2027, 1 adult, economy, USD, English, United States:
- A: one way, JFK to LAX, and B: one way, JFK to LHR: a search's first call;
- C: a round trip, JFK to LAX, 10 to 17 February 2027, to its booking options: the search, then the return flights of
  its first departing itinerary, then the booking options of its first return.
Each class has search(job), returns(answer) and booking(answer), each making one call and returning its answer.
returns or booking is NOT_OFFERED when the API has no such step, IN_SEARCH when the search's own call gives it."""
import json, os, pathlib, subprocess, time
from common import ROOT, INPUTS, call, env
import parse

NOT_OFFERED = "not offered"
IN_SEARCH = "in the search's call"
I = INPUTS


def _j(a):
    j = a.get("json") if isinstance(a, dict) else None
    return j if isinstance(j, (dict, list)) else {}


def first(api, a):
    """The first itinerary of an answer, in its order (the top flights first where the API splits them)."""
    its = parse.itineraries(api, _j(a))
    return its[0] if its else {}


# lobstr.io: POST /v2/run, source google_flights, operation flights/search (origin, destination, departure_date,
# return_date for C; adults, cabin, currency, language and country as the job says, which are also its defaults); a
# departing record's returns_url given back as url lists its return flights; a return record's booking_url goes to
# offers/list. One call returns the whole list (no page size). 2 credits a call. The first call of A sent the
# operation's whole id ("google_flights/flights/search") and was refused (422); its error said to split it.
class lobstr:
    def _run(operation, options):
        return call("POST", "https://api.lobstr.io/v2/run", headers={"Authorization": f"Bearer {env()['LOBSTR_API_KEY']}"},
                    json={"source": "google_flights", "operation": operation, "options": options})

    def search(job):
        o = {"origin": job["origin"], "destination": job["destination"], "departure_date": job["departure_date"],
             "adults": I["adults"], "cabin": I["cabin"], "currency": I["currency"], "language": I["language"],
             "country": I["country"]}
        if job.get("return_date"):
            o["return_date"] = job["return_date"]
        return lobstr._run("flights/search", o)

    def returns(a):
        return lobstr._run("flights/search", {"url": first("lobstr", a)["returns_url"]})

    def booking(a):
        return lobstr._run("offers/list", {"url": first("lobstr", a)["booking_url"]})


# SerpApi: GET /search, engine google_flights (departure_id, arrival_id, outbound_date, type 2 for one way, type 1
# with return_date for a round trip; currency USD, hl en, gl us; travel_class and adults left at their defaults,
# economy and 1). The first itinerary's departure_token lists the return flights; a return's booking_token, its
# booking options. Each call is the search's parameters plus the token, as its documentation shows.
class serpapi:
    def _get(q):
        return call("GET", "https://serpapi.com/search", params={**q, "engine": "google_flights", "api_key": env()["SERPAPI_API_KEY"]})

    def _q(job):
        q = {"departure_id": job["origin"], "arrival_id": job["destination"], "outbound_date": job["departure_date"],
             "currency": I["currency"], "hl": I["language"], "gl": I["country"]}
        return {**q, "type": 1, "return_date": job["return_date"]} if job.get("return_date") else {**q, "type": 2}

    def search(job):
        return serpapi._get(serpapi._q(job))

    def returns(a):
        return serpapi._get({**serpapi._q(I["jobs"]["C"]), "departure_token": first("serpapi", a)["departure_token"]})

    def booking(a):
        return serpapi._get({**serpapi._q(I["jobs"]["C"]), "booking_token": first("serpapi", a)["booking_token"]})


# SearchApi.io: GET /api/v1/search, engine google_flights (departure_id, arrival_id, outbound_date, flight_type
# one_way, or round_trip, its default, with return_date; currency USD, hl en, gl us); Bearer key. Return flights by
# departure_token, booking options by booking_token, with the search's parameters.
class searchapi:
    def _get(q):
        return call("GET", "https://www.searchapi.io/api/v1/search", params={**q, "engine": "google_flights"},
                    headers={"Authorization": f"Bearer {env()['SEARCHAPI_API_KEY']}"})

    def _q(job):
        q = {"departure_id": job["origin"], "arrival_id": job["destination"], "outbound_date": job["departure_date"],
             "currency": I["currency"], "hl": I["language"], "gl": I["country"]}
        if job.get("return_date"):
            return {**q, "flight_type": "round_trip", "return_date": job["return_date"]}
        return {**q, "flight_type": "one_way"}

    def search(job):
        return searchapi._get(searchapi._q(job))

    def returns(a):
        return searchapi._get({**searchapi._q(I["jobs"]["C"]), "departure_token": first("searchapi", a)["departure_token"]})

    def booking(a):
        return searchapi._get({**searchapi._q(I["jobs"]["C"]), "booking_token": first("searchapi", a)["booking_token"]})


# Scrapingdog: GET /google_flights (departure_id, arrival_id, outbound_date, type 2 for one way, type 1, its default,
# with return_date; country us, language en, currency USD, its defaults). Return flights by departure_token, booking
# options by booking_token, with the search's parameters. 5 credits a call.
class scrapingdog:
    def _get(q):
        return call("GET", "https://api.scrapingdog.com/google_flights", params={**q, "api_key": env()["SCRAPINGDOG_API_KEY"]})

    def _q(job):
        q = {"departure_id": job["origin"], "arrival_id": job["destination"], "outbound_date": job["departure_date"],
             "country": I["country"], "language": I["language"], "currency": I["currency"]}
        return {**q, "type": 1, "return_date": job["return_date"]} if job.get("return_date") else {**q, "type": 2}

    def search(job):
        return scrapingdog._get(scrapingdog._q(job))

    def returns(a):
        return scrapingdog._get({**scrapingdog._q(I["jobs"]["C"]), "departure_token": first("scrapingdog", a)["departure_token"]})

    def booking(a):
        return scrapingdog._get({**scrapingdog._q(I["jobs"]["C"]), "booking_token": first("scrapingdog", a)["booking_token"]})


# HasData: GET /scrape/google/flights (departureId, arrivalId, outboundDate, type oneWay, or roundTrip, its default,
# with returnDate; gl us, hl en, currency USD); x-api-key. Return flights by departureToken, booking options by
# bookingToken, with the search's parameters. 15 credits a call.
class hasdata:
    def _get(q):
        return call("GET", "https://api.hasdata.com/scrape/google/flights", params=q, headers={"x-api-key": env()["HASDATA_API_KEY"]})

    def _q(job):
        q = {"departureId": job["origin"], "arrivalId": job["destination"], "outboundDate": job["departure_date"],
             "gl": I["country"], "hl": I["language"], "currency": I["currency"]}
        return {**q, "type": "roundTrip", "returnDate": job["return_date"]} if job.get("return_date") else {**q, "type": "oneWay"}

    def search(job):
        return hasdata._get(hasdata._q(job))

    def returns(a):
        return hasdata._get({**hasdata._q(I["jobs"]["C"]), "departureToken": first("hasdata", a)["departureToken"]})

    def booking(a):
        return hasdata._get({**hasdata._q(I["jobs"]["C"]), "bookingToken": first("hasdata", a)["bookingToken"]})


# Bright Data: Web Scraper API, dataset gd_mhng7wen1rw0a3gvpf. Its "discover by input filters", called first as its
# documentation shows (origin, destination, departure, trip_type one_way, adults 1, children and infants 0, cabin
# economy; search_by_filters below), refused trip_type one_way and cabin economy on 21 December 2026 (400, "This value
# is not allowed"), the values its documentation lists. Every call after that uses its other documented route,
# "collect by URL": the search's Google Flights address (inputs.json, google_flights_url: one way or round trip, 1
# adult, economy, hl en, gl us, curr USD). No limit_per_input (its example sends 10: left out, so the default
# applies). /datasets/v3/scrape, its snapshot polled every 10 s when the collection outlasts the synchronous window;
# the time runs from the request to the data. It bills each record. Its records carry no token or address that it
# takes back for a round trip's return flights: returns and booking options are not offered.
class brightdata:
    DS = "gd_mhng7wen1rw0a3gvpf"

    def _scrape(inputs, **params):
        t0 = time.perf_counter()
        auth = {"Authorization": f"Bearer {env()['BRIGHTDATA_API_TOKEN']}"}
        a = call("POST", "https://api.brightdata.com/datasets/v3/scrape", timeout=600, headers=auth, json={"input": inputs},
                 params={"dataset_id": brightdata.DS, "notify": "false", "include_errors": "true", "format": "json", **params})
        snap = (_j(a) or {}).get("snapshot_id") if a["status"] == 202 else None
        polls = 0
        while snap and time.perf_counter() - t0 < 1800:
            time.sleep(10)
            polls += 1
            r = call("GET", f"https://api.brightdata.com/datasets/v3/snapshot/{snap}", params={"format": "json"}, headers=auth)
            if r["status"] != 202:
                a = r
                break
        a["seconds"] = round(time.perf_counter() - t0, 3)
        a["polls"] = polls
        a["snapshot_id"] = snap
        return a

    def search_by_filters(job):
        i = {"origin": job["origin"], "destination": job["destination"], "departure": job["departure_date"],
             "trip_type": "one_way", "adults": I["adults"], "children": 0, "infants_in_seat": 0, "infants_on_lap": 0,
             "cabin": I["cabin"]}
        if job.get("return_date"):
            i.update({"return": job["return_date"], "trip_type": "round_trip"})
        return brightdata._scrape([i], type="discover_new", discover_by="input_filters")

    def search(job):
        return brightdata._scrape([{"url": job["google_flights_url"]}])

    returns = NOT_OFFERED
    booking = NOT_OFFERED


# RapidAPI, DataCrawler "Google Flights" (google-flights2, the most subscribed Google Flights API there): GET
# /api/v1/searchFlights (departure_id, arrival_id, outbound_date, return_date for C; currency USD, language_code en-US,
# country_code US; travel_class and adults left at their defaults, ECONOMY and 1); a departing itinerary's next_token
# to /api/v1/getNextFlights for the return flights; a return's booking_token to /api/v1/getBookingDetails for the
# booking options. x-rapidapi-key and -host. 1 request a call, whatever the endpoint.
class rapidapi:
    HOST = "google-flights2.p.rapidapi.com"

    def _get(path, q):
        return call("GET", f"https://{rapidapi.HOST}/api/v1/{path}", params=q,
                    headers={"x-rapidapi-key": env()["RAPIDAPI_KEY"], "x-rapidapi-host": rapidapi.HOST})

    def search(job):
        q = {"departure_id": job["origin"], "arrival_id": job["destination"], "outbound_date": job["departure_date"],
             "currency": I["currency"], "language_code": "en-US", "country_code": "US"}
        if job.get("return_date"):
            q["return_date"] = job["return_date"]
        return rapidapi._get("searchFlights", q)

    def returns(a):
        return rapidapi._get("getNextFlights", {"next_token": first("rapidapi", a)["next_token"], "currency": I["currency"],
                                                "language_code": "en-US", "country_code": "US"})

    def booking(a):
        return rapidapi._get("getBookingDetails", {"booking_token": first("rapidapi", a)["booking_token"],
                                                   "currency": I["currency"], "language_code": "en-US", "country_code": "US"})


def apify_run(actor, body, **opts):
    """An actor run started, waited for, then its dataset read: the time runs from the request to the data. The answer
    is the dataset's items, with the run's status and usage."""
    t0 = time.perf_counter()
    tok = {"token": env()["APIFY_TOKEN"]}
    a = call("POST", f"https://api.apify.com/v2/acts/{actor}/runs", params={**tok, "waitForFinish": 60, **opts}, json=body)
    run = (_j(a) or {}).get("data") or {}
    while run.get("status") in ("READY", "RUNNING") and time.perf_counter() - t0 < 1800:
        r = call("GET", f"https://api.apify.com/v2/actor-runs/{run['id']}", params={**tok, "waitForFinish": 60})
        run = (_j(r) or {}).get("data") or run
    if not run.get("defaultDatasetId"):
        a["seconds"] = round(time.perf_counter() - t0, 3)
        return a
    d = call("GET", f"https://api.apify.com/v2/datasets/{run['defaultDatasetId']}/items", params={**tok, "format": "json"})
    d["seconds"] = round(time.perf_counter() - t0, 3)
    d["run"] = {k: run.get(k) for k in ("id", "status", "statusMessage", "usageTotalUsd", "stats", "chargedEventCounts",
                                        "options")}
    return d


# Apify, lergassy/google-flights-scraper (the most used Google Flights actor of the last 30 days): origin,
# destination, departureDate, returnDate for C, adults 1, cabinClass economy, currency USD, language en, its defaults,
# and market US (its default is empty, Google's own). maxResults left at its default, 100 itineraries. For C,
# resolveReturnFlights and resolveBookingOptions on (both off by default): the same run lists the return flights of
# its top outbound itineraries (maxReturnResolutions 10, maxReturnOptions 20, its defaults) and the booking options of
# its top flights (maxBookingResolutions 10), for an outbound and its cheapest return. It bills each itinerary row.
# C ran with maxResults 40, not 100: the account's free monthly usage ($5) had $0.066 left after A, and B was not run.
# The return flights and booking options it resolves are its top itineraries', which a shorter list keeps.
class apify:
    A = "5wus03lsx69fdRbig"  # lergassy/google-flights-scraper, by its id

    def search(job):
        b = {"origin": job["origin"], "destination": job["destination"], "departureDate": job["departure_date"],
             "adults": I["adults"], "cabinClass": I["cabin"], "currency": I["currency"], "language": I["language"],
             "market": I["country"].upper()}
        if job.get("return_date"):
            b.update({"returnDate": job["return_date"], "resolveReturnFlights": True, "resolveBookingOptions": True,
                      "maxResults": 40})
        return apify_run(apify.A, b)

    returns = IN_SEARCH
    booking = IN_SEARCH


# fast-flights 3.1.0 (AWeirdDev/flights, MIT): get_flights(create_query(...)), here as fetch_flights_html() then
# parse(), which is what get_flights() does, so the page's size is kept. Run from this computer's own IP, with no
# proxy, in its own virtual environment (FAST_FLIGHTS_PYTHON, outside the repo), by bench/fast_flights_call.py. Its
# default fetcher, left as is, sends a Chrome 145 on macOS TLS fingerprint (primp's impersonate). It takes language
# and currency, not a country. A round trip's departing flights only: no call for return flights or booking options
# (booking options come with its paid SearchApi integration, not tested).
class fast_flights:
    def search(job):
        py = os.environ.get("FAST_FLIGHTS_PYTHON", "python3")
        t0 = time.perf_counter()
        p = subprocess.run([py, str(ROOT / "bench" / "fast_flights_call.py"), json.dumps({**job, **{k: I[k] for k in
                            ("adults", "cabin", "currency", "language")}})], capture_output=True, text=True, timeout=300)
        try:
            a = json.loads(p.stdout)
        except Exception:
            a = {"status": None, "seconds": round(time.perf_counter() - t0, 3), "bytes": 0, "json": None,
                 "text": (p.stderr or p.stdout)[-2000:]}
        return a

    returns = NOT_OFFERED
    booking = NOT_OFFERED


ALL = {c.__name__: c for c in (lobstr, serpapi, searchapi, scrapingdog, hasdata, brightdata, rapidapi, apify,
                               fast_flights)}
