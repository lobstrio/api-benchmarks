"""Each API's records for a job, under the same names for every API (FIELDS):
- jobs 1 and 2, one record per stay of the search: id (Booking's numeric id) or url, name, price (for the whole
  stay), currency, stars, review score, review count, address, coordinates, distance;
- job 3, the hotel: name, rooms (room types listed), room prices (rooms or offers with a price for the stay),
  facilities, scores by topic, description, policies (house rules, check-in and check-out times, cancellation or
  children's policy), price calendar (prices day by day);
- job 4, one record per review: score, title, liked text, disliked text, date, reviewer name, country, traveler type,
  stay dates, room, hotel response.
A field counts as given when one record of the API's answer holds a value; its share of records is in summary.json.
Every record also carries `key`, the hotel's page on Booking.com (country/name, from its address) when the API gives
an address, for the overlap of page 1 between APIs."""
import datetime, re

SEARCH = ["id_or_url", "name", "price", "currency", "stars", "review_score", "review_count", "address", "coordinates",
          "distance"]
HOTEL = ["name", "rooms", "room_prices", "facilities", "scores_by_topic", "description", "policies", "price_calendar"]
REVIEW = ["score", "title", "liked", "disliked", "date", "reviewer_name", "country", "traveler_type", "stay_dates", "room",
          "hotel_response"]
FIELDS = {"1": SEARCH, "2": SEARCH, "3": HOTEL, "4": REVIEW}
PAGE = 25  # the page of a search for the APIs that take a row limit (inputs.json page_size)


def g(d, *paths):
    """The first value found at one of the dotted paths ("a.b.0.c"), None when none holds one."""
    for p in paths:
        x = d
        for part in p.split("."):
            if isinstance(x, dict):
                x = x.get(part)
            elif isinstance(x, list) and part.isdigit() and int(part) < len(x):
                x = x[int(part)]
            else:
                x = None
            if x is None:
                break
        if x not in (None, "", [], {}):
            return x
    return None


def page_key(url):
    """A hotel's page on Booking.com, country and name (us/doubletree-san-diego-del-mar), from any of its addresses."""
    m = re.search(r"booking\.com/hotel/([a-z]{2})/([^./?#]+)", str(url or ""))
    return f"{m.group(1)}/{m.group(2)}" if m else None


def norm(name):
    return re.sub(r"[^a-z0-9]", "", str(name or "").lower()) or None


def coords(lat, lng):
    try:
        return (float(lat), float(lng)) if lat not in (None, "") and lng not in (None, "") else None
    except (TypeError, ValueError):
        return None


def num(v):
    """A number from a number or a text ("$1,292.85", "8.4")."""
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return v
    m = re.search(r"\d[\d,]*(?:\.\d+)?", str(v))
    return float(m.group(0).replace(",", "")) if m else None


def count(v):
    return len(v) if isinstance(v, (list, dict)) and v else None


def stay(r, **kw):
    out = {"id": kw.get("id"), "url": kw.get("url"), "name": kw.get("name"), "price": num(kw.get("price")),
           "currency": kw.get("currency"), "stars": kw.get("stars"), "review_score": num(kw.get("review_score")),
           "review_count": num(kw.get("review_count")), "address": kw.get("address"),
           "coordinates": kw.get("coordinates"), "distance": kw.get("distance")}
    out["id_or_url"] = out["id"] or out["url"]
    out["key"] = page_key(out["url"])
    out["norm_name"] = norm(out["name"])
    out["sponsored"] = kw.get("sponsored")
    return out


def review(**kw):
    out = {k: kw.get(k) for k in REVIEW}
    out["score"] = num(out["score"])
    # the same review twice in one answer (one API returned some reviews twice, with two date formats)
    text = re.sub(r"\W", "", str(out.get("liked") or "") + str(out.get("disliked") or "")).lower()[:60]
    out["dedup_key"] = (str(out.get("reviewer_name") or "").lower(), day(out.get("date")),
                        text or str(out.get("stay_dates")))
    return out


def day(v):
    """A date as YYYY-MM-DD, from an ISO date or time or from "22 December 2026"."""
    s = str(v or "")
    if re.match(r"\d{4}-\d{2}-\d{2}", s):
        return s[:10]
    try:
        return datetime.datetime.strptime(s.strip(), "%d %B %Y").strftime("%Y-%m-%d")
    except ValueError:
        return s or None


def records(api, job, j):
    try:
        return _records(api, job, j) or []
    except (AttributeError, TypeError, KeyError, IndexError, ValueError):
        return []


def _items(j):
    """An actor's or a dataset's rows, without its error rows."""
    return [i for i in j if isinstance(i, dict) and not i.get("error") and not i.get("error_code")] \
        if isinstance(j, list) else []


def _page2(job, rows):
    """For the APIs that take a row limit, job 2 asked for two pages: its page 2 is the rows past the first page."""
    return rows[PAGE:] if job == "2" else rows


def _records(api, job, j):
    if api == "lobstr":  # field names from the contracts (https://api.lobstr.io/v2/catalog/booking/<operation>)
        rs = j.get("results") or ([j["result"]] if isinstance(j.get("result"), dict) else [])
        if job in "12":
            return [stay(r, id=r.get("id"), url=r.get("url"), name=r.get("name"), price=g(r, "price.amount"),
                         currency=g(r, "price.currency"), stars=g(r, "stars.value"), review_score=g(r, "rating.value"),
                         review_count=g(r, "rating.count"), address=g(r, "location.address"),
                         coordinates=coords(g(r, "location.latitude"), g(r, "location.longitude")),
                         distance=g(r, "location.distance"), sponsored=r.get("ad")) for r in rs]
        if job == "3":  # rooms: Booking's own room types (those partners sell on Booking apart); priced offers from
            # rooms/list when the answer holds it (two calls since 31/12), else hotels/get's one priced offer
            offers = None
            if "hotels/get" in j:
                offers = (j.get("rooms/list") or {}).get("results") or []
                j = j.get("hotels/get") or {}
                rs = j.get("results") or []
            return [{"name": r.get("name"),
                     "rooms": sum(1 for x in r.get("rooms") or [] if x.get("source") != "partner") or None,
                     "partner_rooms": sum(1 for x in r.get("rooms") or [] if x.get("source") == "partner"),
                     "priced_room_types": len({g(o, "room.id", "room.name") for o in offers
                                               if g(o, "price.amount") is not None}) if offers is not None else None,
                     "room_prices": (sum(1 for o in offers if g(o, "price.amount") is not None) or None)
                     if offers is not None else (1 if g(r, "price.amount") is not None else None),
                     "facilities": count(r.get("facilities")), "scores_by_topic": count(r.get("review_scores")),
                     "description": r.get("description"),
                     "policies": g(r, "house_rules", "policies", "children.rules", "offer.free_cancellation_until"),
                     "price_calendar": count(g(r, "calendar.days")), "url": r.get("url")} for r in rs]
        return [review(score=g(r, "rating.value"), title=r.get("title"), liked=g(r, "text.liked"),
                       disliked=g(r, "text.disliked"), date=r.get("created_at"), reviewer_name=g(r, "reviewer.name"),
                       country=g(r, "reviewer.country.code", "reviewer.country.name"),
                       traveler_type=g(r, "traveler.type", "traveler.text"),
                       stay_dates=g(r, "stay.check_in"), room=g(r, "stay.room.name"),
                       hotel_response=g(r, "response.text")) for r in rs]

    if api == "serpapi":
        return [stay(r, id=r.get("property_id"), url=r.get("link"), name=r.get("name"),
                     price=r.get("extracted_price") or r.get("price"), currency=r.get("currency"),
                     stars=r.get("hotel_class"), review_score=r.get("rating"), review_count=r.get("reviews"),
                     address=r.get("address") or r.get("location"),
                     coordinates=coords(g(r, "gps_coordinates.latitude"), g(r, "gps_coordinates.longitude")),
                     distance=r.get("distance"), sponsored=r.get("sponsored"))
                for r in j.get("properties") or []]

    if api == "searchapi":
        if job in "12":
            return [stay(r, id=r.get("property_id"), url=r.get("link"), name=r.get("title"),
                         price=r.get("extracted_price") or r.get("price"), currency=r.get("currency"),
                         stars=r.get("hotel_class"), review_score=r.get("rating"), review_count=r.get("reviews"),
                         address=r.get("street") or r.get("address"),
                         coordinates=coords(g(r, "gps_coordinates.latitude"), g(r, "gps_coordinates.longitude")),
                         distance=r.get("distance"), sponsored=r.get("is_sponsored"))
                    for r in j.get("properties") or []]
        if job == "3":
            p = j.get("property_information") or {}
            rooms = j.get("rooms") or []
            return [{"name": p.get("name"), "rooms": len({x.get("name") for x in rooms}) or None,
                     "room_prices": sum(1 for x in rooms if x.get("extracted_price") is not None) or None,
                     "facilities": count(j.get("amenities")), "scores_by_topic": count(p.get("review_breakdown")),
                     "description": p.get("description"), "policies": g(j, "house_rules", "fine_print"),
                     "price_calendar": None, "url": p.get("url")}] if p or rooms else []
        return [review(score=r.get("rating"), title=r.get("title"), liked=r.get("liked"), disliked=r.get("disliked"),
                       date=r.get("date") or r.get("iso_date"), reviewer_name=g(r, "author.name"),
                       country=g(r, "author.country", "author.country_code"),
                       traveler_type=r.get("travel_type") or g(r, "author.traveler_type"),
                       stay_dates=g(r, "stay.check_in_date", "stay.date", "stay.month", "stay.nights"),
                       room=g(r, "stay.room_type", "stay.room"), hotel_response=g(r, "reply.text", "reply"))
                for r in j.get("reviews") or []]

    if api == "hasdata":
        if job in "12":
            return [stay(r, id=r.get("hotelId"), url=r.get("url"), name=r.get("title"),
                         price=g(r, "price.pricePerStayParsed"), currency=g(r, "price.currency"), stars=r.get("rating"),
                         review_score=g(r, "reviews.score"), review_count=g(r, "reviews.count"),
                         address=g(r, "location.address"),
                         coordinates=coords(g(r, "location.latitude"), g(r, "location.longitude")),
                         distance=g(r, "location.mainDistance")) for r in j.get("results") or []]
        p = j.get("overview") or {}
        rooms = j.get("rooms") or []
        desc = " ".join(x.get("text") or "" for x in p.get("description") or [] if isinstance(x, dict)).strip()
        return [{"name": p.get("title"), "rooms": count(rooms),
                 "room_prices": sum(1 for x in rooms for v in x.get("variants") or []
                                    if g(v, "prices.totalParsed", "prices.currentPriceParsed") is not None) or None,
                 "facilities": count(j.get("facilities")),
                 "scores_by_topic": sum(1 for x in j.get("ratings") or [] if x.get("value") is not None) or None,
                 "description": desc or None, "policies": j.get("houseRules"), "price_calendar": None,
                 "url": None}] if p else []

    if api == "stayapi":
        if job in "12":
            rs = g(j, "search.data.hotels") or []
            return [stay(r, id=r.get("hotel_id"), url=r.get("url"), name=r.get("name"), price=g(r, "price.amount"),
                         currency=g(r, "price.currency"), stars=r.get("star_rating"), review_score=g(r, "rating.score"),
                         review_count=g(r, "rating.review_count"), address=r.get("address"),
                         coordinates=coords(r.get("latitude"), r.get("longitude")), distance=r.get("distance"))
                    for r in rs]
        if job == "3":
            d = g(j, "hotel/details.data") or {}
            rm = g(j, "hotel/rooms.data") or {}
            rates = rm.get("rates") or []
            fac = g(j, "hotel/facilities.data.facilities") or {}
            sc = {k: v for k, v in (g(j, "hotel/reviews/scores.data.scores") or {}).items() if k != "overall"}
            if not d and not rm:
                return []
            return [{"name": d.get("hotel_name"), "rooms": count(rm.get("rooms")),
                     "room_prices": sum(1 for x in rates if g(x, "price.total") is not None) or None,
                     "facilities": sum(len(v) for v in fac.values() if isinstance(v, list)) or None,
                     "scores_by_topic": len(sc) or None, "description": d.get("description"),
                     "policies": g(d, "check_in_time", "check_out_time") or
                     (g(rates[0], "cancellation_policy_title", "cancellation_policy") if rates else None),
                     "price_calendar": count(g(j, "hotel/price-calendar.dates")), "url": None}]
        rs = g(j, "hotel/reviews.data.reviews") or []
        return [review(score=r.get("score"), title=g(r, "review.title"), liked=g(r, "review.positive"),
                       disliked=g(r, "review.negative"), date=r.get("reviewed_date"), reviewer_name=g(r, "guest.name"),
                       country=g(r, "guest.country", "guest.country_code"), traveler_type=g(r, "guest.traveler_type"),
                       stay_dates=g(r, "stay_details.checkin"), room=g(r, "stay_details.room_type"),
                       hotel_response=r.get("partner_reply")) for r in rs]

    if api == "apify":
        rows = _items(j)
        if job in "12":  # its dataset in the order the pages were read; `order` is the stay's place in the search
            rows = sorted(rows, key=lambda r: r.get("order") if isinstance(r.get("order"), int) else 10 ** 6)
            return [stay(r, id=r.get("hotelId") or r.get("id"), url=r.get("url"), name=r.get("name"),
                         price=r.get("price"), currency=r.get("currency"), stars=r.get("stars"),
                         review_score=r.get("rating"), review_count=r.get("reviews"),
                         address=g(r, "address.full", "address.street"),
                         coordinates=coords(g(r, "location.lat"), g(r, "location.lng")),
                         distance=g(r, "distanceFromCenter", "distance")) for r in _page2(job, rows)]
        if job == "3":
            return [{"name": r.get("name"), "rooms": len({x.get("roomType") for x in r.get("rooms") or []}) or None,
                     "room_prices": sum(1 for x in r.get("rooms") or [] for o in x.get("options") or []
                                        if o.get("price") is not None) or None,
                     "facilities": sum(len(x.get("facilities") or []) for x in r.get("facilities") or []
                                       if isinstance(x, dict)) or None,
                     "scores_by_topic": count(r.get("categoryReviews")), "description": r.get("description"),
                     "policies": g(r, "checkIn", "checkOut", "policies", "finePrint"),
                     "price_calendar": None, "url": r.get("url")} for r in rows[:1]]
        return [review(score=r.get("rating"), title=r.get("reviewTitle"), liked=g(r, "likedText", "reviewTextParts.Liked"),
                       disliked=g(r, "dislikedText", "reviewTextParts.Disliked"), date=r.get("reviewDate"),
                       reviewer_name=r.get("userName"), country=r.get("userLocation"),
                       traveler_type=g(r, "travelerType", "travellerType"), stay_dates=g(r, "checkInDate", "stayDate"),
                       room=r.get("roomInfo"), hotel_response=g(r, "hotelResponse", "propertyResponse"))
                for r in rows]

    if api == "brightdata":
        rows = _items(j)
        if job in "12":  # hotel_rank: the stay's place in the search
            rows = sorted(rows, key=lambda r: r.get("hotel_rank") if isinstance(r.get("hotel_rank"), int) else 10 ** 6)
            return [stay(r, id=r.get("id"), url=r.get("url"), name=r.get("title"), price=r.get("final_price"),
                         currency=r.get("currency"), stars=r.get("star_rating"), review_score=r.get("review_score"),
                         review_count=r.get("review_count"), address=r.get("address"),
                         coordinates=coords(g(r, "map_coordinates.lat"), g(r, "map_coordinates.lon")),
                         distance=g(r, "full_location.main_distance", "full_location.description"))
                    for r in _page2(job, rows)]
        if job == "3":
            return [{"name": r.get("title"), "rooms": count(r.get("availability")),
                     "room_prices": sum(1 for x in r.get("availability") or []
                                        if g(x, "price", "final_price", "total_price") is not None) or None,
                     "facilities": count(r.get("most_popular_facilities") or r.get("popular_facilities")),
                     "scores_by_topic": count(r.get("category_review_scores") or r.get("reviews_scores")),
                     "description": r.get("description"), "policies": g(r, "house_rules", "fine_print"),
                     "price_calendar": None, "url": r.get("url")} for r in rows[:1]]
        return [review(score=r.get("rating"), title=r.get("review_title"), liked=r.get("review_positive"),
                       disliked=r.get("review_negative"), date=r.get("review_posted_date"),
                       reviewer_name=r.get("author_name"), country=g(r, "reviewer_country", "country_code"),
                       traveler_type=r.get("traveller_type"), stay_dates=r.get("stay_date"), room=r.get("room_type"),
                       hotel_response=r.get("owner_reply")) for r in rows]
    return []
