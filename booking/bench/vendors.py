"""One class per API, each called as its own documentation says (read on 31 December 2026), default settings unless the
job needs a parameter. Jobs (inputs.json), the same inputs for every API:
- 1, search(j): stays in San Diego, 12 to 14 February 2027, 2 adults, 1 room, prices in USD, page 1;
- 2, page2(j, prev): page 2 of the same search, the way the API pages (a cursor, a page token, an offset, or a row
  limit that covers two pages); prev is the API's own answer to job 1;
- 3, hotel(j): one hotel whole (DoubleTree by Hilton San Diego Del Mar), for the same dates: its rooms and prices
  where the API gives them;
- 4, reviews(j): the same hotel's reviews, first page, newest first where the API can sort.
A method returns one answer (a dict from common.call, or several calls joined by _steps). A job an API does not offer
is NOT_OFFERED and is not attempted."""
import json, time, urllib.parse
from common import RAW, call, env

NOT_OFFERED = "not offered"


def _j(a):
    j = a.get("json") if isinstance(a, dict) else None
    return j if isinstance(j, (dict, list)) else {}


def _failed(text, t0=None):
    return {"status": None, "seconds": round(time.perf_counter() - t0, 3) if t0 else 0, "bytes": 0, "json": None,
            "text": text}


def _steps(t0, named):
    """Several calls for one job (a lookup, then the data): the status of the last one, the steps' statuses, seconds and
    bytes, every step's JSON kept under its name."""
    last = named[-1][1]
    return {"status": last.get("status"), "seconds": round(time.perf_counter() - t0, 3),
            "bytes": sum(a.get("bytes") or 0 for _, a in named),
            "json": {name: a.get("json") for name, a in named},
            "text": next((f"{name}: {a.get('text')}" for name, a in named if a.get("text")), None),
            "steps": [{"step": name, "status": a.get("status"), "seconds": a.get("seconds"), "bytes": a.get("bytes")}
                      for name, a in named]}


def hotel_url_with_dates(j):
    """The hotel's page for the stay, as Booking.com writes a hotel address with dates (for the APIs that take only an
    address)."""
    return (f"{j['hotel_url']}?checkin={j['check_in']}&checkout={j['check_out']}&group_adults={j['adults']}"
            f"&no_rooms={j['rooms']}&group_children=0&selected_currency={j['currency']}")


# lobstr.io: POST https://api.lobstr.io/v2/run (source, operation, options), as each contract says
# (https://api.lobstr.io/v2/catalog/booking/<operation>): hotels/search (destination, check_in, check_out, adults, rooms,
# currency; up to 50 stays a page; an answer's `next` is the whole body of the following page's call, sent as it is),
# hotels/get (hotel, the same dates and guests), rooms/list (the same: every offer for the stay, live 31/12/2026),
# reviews/list (hotel, sort newest; 25 a page). 1 credit a call.
class lobstr:
    def _post(body):
        return call("POST", "https://api.lobstr.io/v2/run",
                    headers={"Authorization": f"Bearer {env()['LOBSTR_API_KEY']}"}, json=body)

    def _run(operation, options):
        return lobstr._post({"source": "booking", "operation": operation, "options": options})

    def _search(j):
        return {"destination": j["destination"], "check_in": j["check_in"], "check_out": j["check_out"],
                "adults": j["adults"], "rooms": j["rooms"], "currency": j["currency"]}

    def search(j):
        return lobstr._run("hotels/search", lobstr._search(j))

    def page2(j, prev):
        nxt = _j(prev).get("next")
        return lobstr._post(nxt) if nxt else _failed("page 1's answer has no next")

    def hotel(j):
        """The hotel (hotels/get), then every offer for the stay, one record per room and rate (rooms/list, live on
        31 December 2026 with hotels/get 1.1.0): two calls, as the store lists them."""
        t0 = time.perf_counter()
        o = {"hotel": j["hotel_url"], "check_in": j["check_in"], "check_out": j["check_out"], "adults": j["adults"],
             "rooms": j["rooms"], "currency": j["currency"]}
        return _steps(t0, [("hotels/get", lobstr._run("hotels/get", o)), ("rooms/list", lobstr._run("rooms/list", o))])

    def reviews(j):
        return lobstr._run("reviews/list", {"hotel": j["hotel_url"], "sort": "newest"})


def apify_run(actor, body, max_usd):
    """An actor run started, waited for, then its dataset read: the time runs from the request to the data. Its cost is
    capped by maxTotalChargeUsd. The run is started without waiting (on job 1, a start request that waited for the run
    did not answer within 180 seconds), then polled; if the start request itself gets no answer, the run it started is
    looked up among the actor's runs, never started again."""
    t0 = time.perf_counter()
    started = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime())
    tok = {"token": env()["APIFY_TOKEN"]}
    a = call("POST", f"https://api.apify.com/v2/acts/{actor}/runs", params={**tok, "maxTotalChargeUsd": max_usd},
             json=body, timeout=120)
    run = _j(a).get("data") or {}
    if not run.get("id") and a.get("status") is None:
        time.sleep(10)
        last = (_j(call("GET", f"https://api.apify.com/v2/acts/{actor}/runs", params={**tok, "desc": 1, "limit": 1}))
                .get("data") or {}).get("items") or []
        if last and str(last[0].get("startedAt", "")) >= started:
            run = last[0]
    while run.get("status") in ("READY", "RUNNING") and time.perf_counter() - t0 < 1800:
        r = call("GET", f"https://api.apify.com/v2/actor-runs/{run['id']}", params={**tok, "waitForFinish": 60},
                 timeout=120)
        run = _j(r).get("data") or run
    if not run.get("defaultDatasetId"):
        a["seconds"] = round(time.perf_counter() - t0, 3)
        return a
    d = call("GET", f"https://api.apify.com/v2/datasets/{run['defaultDatasetId']}/items", params={**tok, "format": "json"})
    d["seconds"] = round(time.perf_counter() - t0, 3)
    d["run"] = {k: run.get(k) for k in ("id", "status", "statusMessage", "usageTotalUsd", "stats", "chargedEventCounts",
                                        "options", "pricingInfo")}
    return d


# Apify, voyager/booking-scraper (the most used Booking.com actor: 12,993 users) for jobs 1 to 3, and
# voyager/booking-reviews-scraper (4,772 users) for job 4. Inputs from each actor's input schema (build 0.0.225 and
# 0.0.209): search, checkIn, checkOut, adults, rooms, children, currency, maxItems; startUrls with a hotel's address and
# extractAdditionalHotelData (its rooms and surroundings, a paid add-on) for one hotel; startUrls, maxReviewsPerHotel and
# sortReviewsBy (f_recent_desc: newest first) for reviews. The scraper takes no page: its depth is maxItems, so job 2
# asks for 50 and its hotels 26 to 50 are its page 2. Its default order is distance_from_search (its sortBy has no "top
# picks"). Pay per event, Free tier: $0.005 a hotel, $0.005 the add-on, $0.002 a review, $0.00005 an actor start per GB.
class apify:
    SEARCH = "oeiQgfg5fsmIJB7Cn"   # voyager/booking-scraper, by its id
    REVIEWS = "PbMHke3jW25J6hSOA"  # voyager/booking-reviews-scraper, by its id
    # The most each run may charge (maxTotalChargeUsd), at the account's Free-tier prices: the whole run stays under
    # the $0.45 set aside for Apify.
    CAP = {"1": 0.126, "2": 0.251, "3": 0.011, "4": 0.051}

    def _search(j, n, cap):
        return apify_run(apify.SEARCH, {"search": j["destination"], "checkIn": j["check_in"], "checkOut": j["check_out"],
                                        "adults": j["adults"], "rooms": j["rooms"], "children": 0,
                                        "currency": j["currency"], "maxItems": n}, max_usd=cap)

    def search(j):
        return apify._search(j, j["page_size"], apify.CAP["1"])

    def page2(j, prev):
        return apify._search(j, 2 * j["page_size"], apify.CAP["2"])

    def hotel(j):
        return apify_run(apify.SEARCH, {"startUrls": [{"url": j["hotel_url"]}], "checkIn": j["check_in"],
                                        "checkOut": j["check_out"], "adults": j["adults"], "rooms": j["rooms"],
                                        "children": 0, "currency": j["currency"], "maxItems": 1,
                                        "extractAdditionalHotelData": True}, max_usd=apify.CAP["3"])

    def reviews(j):
        return apify_run(apify.REVIEWS, {"startUrls": [{"url": j["hotel_url"]}], "maxReviewsPerHotel": j["page_size"],
                                         "sortReviewsBy": "f_recent_desc"}, max_usd=apify.CAP["4"])


# Bright Data, Web Scraper API (no zone): POST https://api.brightdata.com/datasets/v3/trigger, then
# /datasets/v3/progress/<snapshot> until ready, then /datasets/v3/snapshot/<snapshot>. Its Booking scrapers
# (https://brightdata.com/products/web-scraper/booking, their curl examples): "Booking Listings Search"
# (gd_m4bf7a917zfezv9d5: url https://www.booking.com, location, check_in, check_out, adults, rooms, currency, country),
# "Booking Hotel Listings" (gd_m5mbdl081229ln6t4a: a hotel's address; the stay's dates in the address, as Booking.com
# writes them) and "Booking Reviews" (gd_mrdhjs2bbrqyjog99: a hotel's address, sort_by, its default ""; no documented
# value for newest first). A search takes no page: its depth is limit_per_input, the records wanted for one input
# (documented on /trigger), 25 for page 1, 50 for two pages, 25 reviews. Billed per record delivered ($1.50 per 1,000 pay
# as you go; records that fail on a wrong input are billed too, its FAQ).
class brightdata:
    SEARCH = "gd_m4bf7a917zfezv9d5"
    HOTEL = "gd_m5mbdl081229ln6t4a"
    REVIEWS = "gd_mrdhjs2bbrqyjog99"
    BASE = "https://api.brightdata.com/datasets/v3"
    CAP = {"1": 25, "2": 50, "3": 1, "4": 25}  # records asked (limit_per_input)

    def _collect(dataset, inp, limit):
        """A collection, polled until ready. If its progress counts more records than asked (the limit not applied),
        the snapshot is cancelled at once, so that no job can be billed far past its limit."""
        t0 = time.perf_counter()
        h = {"Authorization": f"Bearer {env()['BRIGHTDATA_API_TOKEN']}"}
        a = call("POST", f"{brightdata.BASE}/trigger", headers=h, json={"input": [inp], "limit_per_input": limit},
                 params={"dataset_id": dataset, "include_errors": "true", "format": "json"})
        sid = _j(a).get("snapshot_id") if isinstance(_j(a), dict) else None
        if not sid:
            a["seconds"] = round(time.perf_counter() - t0, 3)
            return a
        p, cancelled = {}, None
        while time.perf_counter() - t0 < 1800:
            time.sleep(5)
            p = _j(call("GET", f"{brightdata.BASE}/progress/{sid}", headers=h, timeout=60))
            n = p.get("records") or 0
            if isinstance(n, (int, float)) and n > limit + 10 and not cancelled:
                c = call("POST", f"{brightdata.BASE}/snapshot/{sid}/cancel", headers=h, timeout=60)
                cancelled = {"at_records": n, "status": c.get("status")}
            if p.get("status") not in ("starting", "running", "building", None):
                break
        if p.get("status") != "ready":
            return {"status": None, "seconds": round(time.perf_counter() - t0, 3), "bytes": 0, "json": None,
                    "text": f"snapshot {sid}: {p}", "snapshot": {"id": sid, "progress": p, "cancelled": cancelled}}
        for _ in range(30):
            d = call("GET", f"{brightdata.BASE}/snapshot/{sid}", headers=h, params={"format": "json"}, timeout=120)
            if d.get("status") != 202:  # 202: the file is still being written
                break
            time.sleep(5)
        d["seconds"] = round(time.perf_counter() - t0, 3)
        d["snapshot"] = {"id": sid, "progress": p, "cancelled": cancelled}
        return d

    def _search(j, n):
        return brightdata._collect(brightdata.SEARCH, {
            "url": "https://www.booking.com", "location": j["destination"],
            "check_in": f"{j['check_in']}T00:00:00.000Z", "check_out": f"{j['check_out']}T00:00:00.000Z",
            "adults": j["adults"], "rooms": j["rooms"], "currency": j["currency"], "country": "US"}, n)

    def search(j):
        return brightdata._search(j, brightdata.CAP["1"])

    def page2(j, prev):
        return brightdata._search(j, brightdata.CAP["2"])

    def hotel(j):
        return brightdata._collect(brightdata.HOTEL, {"url": hotel_url_with_dates(j)}, brightdata.CAP["3"])

    def reviews(j):
        return brightdata._collect(brightdata.REVIEWS, {"url": j["hotel_url"], "sort_by": ""}, brightdata.CAP["4"])


# SerpApi: GET https://serpapi.com/search.json, engine booking (https://serpapi.com/booking-api): q, check_in_date,
# check_out_date, adults, rooms, currency; limit defaults to 25 ("like on Booking.com"). Page 2: serpapi_pagination.next,
# whose link carries the session_token that "keeps the same Booking.com visitor between searches" (offset 25).
# no_cache so the call reads Booking.com now. No hotel or review engine. 1 search a call.
class serpapi:
    KEY = "SERPAPI_API_KEY"
    URL = "https://serpapi.com/search.json"

    def params(j):
        return {"engine": "booking", "q": j["destination"], "check_in_date": j["check_in"],
                "check_out_date": j["check_out"], "adults": j["adults"], "rooms": j["rooms"], "currency": j["currency"],
                "no_cache": "true"}

    def search(j):
        return call("GET", serpapi.URL, params={**serpapi.params(j), "api_key": env()[serpapi.KEY]})

    def page2(j, prev):
        nxt = (_j(prev).get("serpapi_pagination") or {}).get("next")
        if not nxt:
            return _failed("page 1's answer has no serpapi_pagination.next")
        q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(nxt).query))
        q.pop("api_key", None)
        return call("GET", serpapi.URL, params={**q, "no_cache": "true", "api_key": env()[serpapi.KEY]})

    hotel = NOT_OFFERED
    reviews = NOT_OFFERED


# HasData: Booking.com Search Scraper API, GET https://api.hasdata.com/scrape/booking/search (keyword, checkInDate,
# checkOutDate, rooms, adults, children, currency; nextPageToken, "Recommended way to paginate": the answer's
# pagination.nextPageToken), and Booking.com Place Scraper API, GET https://api.hasdata.com/scrape/booking/place (url,
# the same dates and guests). "Booking.com returns 25 results per page". 10 credits a request. No reviews endpoint.
# Its currency is a lowercase code ("usd"): its first answer to job 1, a 422, listed the values it takes.
class hasdata:
    KEY = "HASDATA_API_KEY"

    def _get(path, **q):
        return call("GET", f"https://api.hasdata.com/scrape/booking/{path}", params=q,
                    headers={"x-api-key": env()[hasdata.KEY]})

    def _stay(j):
        return {"checkInDate": j["check_in"], "checkOutDate": j["check_out"], "rooms": j["rooms"],
                "adults": j["adults"], "children": 0, "currency": j["currency"].lower()}

    def search(j):
        return hasdata._get("search", keyword=j["destination"], **hasdata._stay(j))

    def page2(j, prev):
        tok = (_j(prev).get("pagination") or {}).get("nextPageToken")
        if not tok:
            return _failed("page 1's answer has no pagination.nextPageToken")
        return hasdata._get("search", keyword=j["destination"], **hasdata._stay(j), nextPageToken=tok)

    def hotel(j):
        return hasdata._get("place", url=j["hotel_url"], **hasdata._stay(j))

    reviews = NOT_OFFERED


# StayAPI (https://stayapi.com/developers): GET https://api.stayapi.com/v1/booking/search takes Booking's dest_id, from
# GET /v1/booking/destinations/lookup (query) first, as its docs' "Two-Step Hotel Search" says; checkin, checkout,
# adults, rooms, currency; rows_per_page defaults to 25, offset 25 for page 2. One hotel: its numeric id from
# GET /v1/booking/hotel/url-to-id (url), then GET /v2/booking/hotel/details (hotel_id), GET /v1/booking/hotel/rooms
# (hotel_id, the stay's dates and guests: rooms and rates), and the rest of the hotel on its own endpoints:
# /v1/booking/hotel/facilities, /v1/booking/hotel/reviews/scores, /v1/booking/hotel/price-calendar (the check-in's
# month). Reviews: GET /v1/booking/hotel/reviews (hotel_id, sort recent_desc for newest first, per_page 25, its maximum,
# include_stay_dates). Ids looked up once are kept (its docs: "Cache destination IDs on your end"). 1 credit a request.
class stayapi:
    KEY = "STAYAPI_API_KEY"
    BASE = "https://api.stayapi.com"
    IDS = RAW / "stayapi" / "ids.json"

    def _get(path, **q):
        return call("GET", f"{stayapi.BASE}{path}", params=q, headers={"x-api-key": env()[stayapi.KEY]})

    def _ids():
        return json.loads(stayapi.IDS.read_text()) if stayapi.IDS.exists() else {}

    def _keep(k, v):
        ids = stayapi._ids()
        ids[k] = v
        stayapi.IDS.parent.mkdir(parents=True, exist_ok=True)
        stayapi.IDS.write_text(json.dumps(ids, indent=1))

    def _dest(j, steps):
        ids = stayapi._ids()
        if ids.get("dest"):
            return ids["dest"]
        a = stayapi._get("/v1/booking/destinations/lookup", query=j["destination"])
        steps.append(("destinations/lookup", a))
        d = _j(a)
        if a.get("status") == 200 and d.get("dest_id"):
            stayapi._keep("dest", {"dest_id": d["dest_id"], "dest_type": d.get("dest_type"),
                                   "normalized_query": d.get("normalized_query")})
            return stayapi._ids()["dest"]
        return None

    def _hotel_id(j, steps):
        ids = stayapi._ids()
        if ids.get("hotel_id"):
            return ids["hotel_id"]
        a = stayapi._get("/v1/booking/hotel/url-to-id", url=j["hotel_url"])
        steps.append(("hotel/url-to-id", a))
        if a.get("status") == 200 and _j(a).get("hotel_id"):
            stayapi._keep("hotel_id", _j(a)["hotel_id"])
            return _j(a)["hotel_id"]
        return None

    def _search(j, offset):
        t0, steps = time.perf_counter(), []
        dest = stayapi._dest(j, steps)
        if dest:
            q = {"dest_id": dest["dest_id"], "checkin": j["check_in"], "checkout": j["check_out"],
                 "adults": j["adults"], "rooms": j["rooms"], "currency": j["currency"]}
            if dest.get("dest_type"):
                q["dest_type"] = dest["dest_type"]
            if offset:
                q["offset"] = offset
            steps.append(("search", stayapi._get("/v1/booking/search", **q)))
        return _steps(t0, steps) if steps else _failed("no destination id")

    def search(j):
        return stayapi._search(j, 0)

    def page2(j, prev):
        return stayapi._search(j, j["page_size"])

    def hotel(j):
        t0, steps = time.perf_counter(), []
        hid = stayapi._hotel_id(j, steps)
        if hid:
            steps.append(("hotel/details", stayapi._get("/v2/booking/hotel/details", hotel_id=hid)))
            steps.append(("hotel/rooms", stayapi._get("/v1/booking/hotel/rooms", hotel_id=hid, checkin=j["check_in"],
                                                      checkout=j["check_out"], adults=j["adults"], rooms=j["rooms"],
                                                      currency=j["currency"])))
            steps += stayapi._rest(j, hid)
        return _steps(t0, steps) if steps else _failed("no hotel id")

    def _rest(j, hid):
        """The rest of the hotel, each on its own endpoint: its facilities, its review scores by topic, its prices
        day by day over the check-in's month (date_from, date_to: up to 61 dates)."""
        month = j["check_in"][:8]
        return [("hotel/facilities", stayapi._get("/v1/booking/hotel/facilities", hotel_id=hid)),
                ("hotel/reviews/scores", stayapi._get("/v1/booking/hotel/reviews/scores", hotel_id=hid)),
                ("hotel/price-calendar", stayapi._get("/v1/booking/hotel/price-calendar", hotel_id=hid,
                                                      date_from=f"{month}01", date_to=f"{month}28",
                                                      adults=j["adults"], rooms=j["rooms"], currency=j["currency"]))]

    def reviews(j):
        t0, steps = time.perf_counter(), []
        hid = stayapi._hotel_id(j, steps)
        if hid:
            steps.append(("hotel/reviews", stayapi._get("/v1/booking/hotel/reviews", hotel_id=hid, sort="recent_desc",
                                                        per_page=j["page_size"], page=1, include_stay_dates="true")))
        return _steps(t0, steps) if steps else _failed("no hotel id")


# SearchApi: GET https://www.searchapi.io/api/v1/search (its OpenAPI files): engine booking (q, check_in_date,
# check_out_date, adults, rooms, currency; 25 stays a page, page 2 from pagination.next_page),
# booking_property (url, the same dates and guests: the property, its rooms and prices) and booking_reviews (url,
# sort_by newest; "10 per page"). Bearer authentication. 1 search a call.
class searchapi:
    KEY = "SEARCHAPI_API_KEY"
    URL = "https://www.searchapi.io/api/v1/search"

    def _get(**q):
        return call("GET", searchapi.URL, params=q, headers={"Authorization": f"Bearer {env()[searchapi.KEY]}"})

    def _stay(j):
        return {"check_in_date": j["check_in"], "check_out_date": j["check_out"], "adults": j["adults"],
                "rooms": j["rooms"], "currency": j["currency"]}

    def search(j):
        return searchapi._get(engine="booking", q=j["destination"], **searchapi._stay(j))

    def page2(j, prev):
        n = (_j(prev).get("pagination") or {}).get("next_page")
        if not n:
            return _failed("page 1's answer has no pagination.next_page")
        return searchapi._get(engine="booking", q=j["destination"], **searchapi._stay(j), page=n)

    def hotel(j):
        return searchapi._get(engine="booking_property", url=j["hotel_url"], **searchapi._stay(j))

    def reviews(j):
        return searchapi._get(engine="booking_reviews", url=j["hotel_url"], sort_by="newest")


ALL = {"lobstr": lobstr, "apify": apify, "brightdata": brightdata, "serpapi": serpapi, "hasdata": hasdata,
       "stayapi": stayapi, "searchapi": searchapi}
