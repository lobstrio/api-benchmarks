"""One fast-flights call, run by vendors.fast_flights in the library's own virtual environment:
    $FAST_FLIGHTS_PYTHON bench/fast_flights_call.py '{"origin": "JFK", "destination": "LAX", ...}'
fetch_flights_html() then parse(), as get_flights() does. Prints one JSON answer: status 200 when the page parsed,
"error" when it did not (the page's first 2,000 characters are kept, a consent or "unusual traffic" page as is)."""
import dataclasses, json, sys, time
from fast_flights import FlightQuery, Passengers, create_query, fetch_flights_html
from fast_flights.parser import parse

job = json.loads(sys.argv[1])
flights = [FlightQuery(date=job["departure_date"], from_airport=job["origin"], to_airport=job["destination"])]
if job.get("return_date"):
    flights.append(FlightQuery(date=job["return_date"], from_airport=job["destination"], to_airport=job["origin"]))
q = create_query(flights=flights, trip="round-trip" if job.get("return_date") else "one-way", seat=job["cabin"],
                 passengers=Passengers(adults=job["adults"]), language=job["language"], currency=job["currency"])
t0 = time.perf_counter()
try:
    html = fetch_flights_html(q)
except Exception as e:
    print(json.dumps({"status": None, "seconds": round(time.perf_counter() - t0, 3), "bytes": 0, "json": None,
                      "text": f"{type(e).__name__}: {str(e)[:300]}", "url": q.url()}))
    sys.exit()
try:
    res = parse(html)
    out = {"status": 200, "json": [dataclasses.asdict(f) for f in res], "text": None}
except Exception as e:
    out = {"status": "error", "json": None, "text": f"{type(e).__name__}: {str(e)[:300]} | page: {html[:2000]}"}
out.update({"seconds": round(time.perf_counter() - t0, 3), "bytes": len(html.encode()), "url": q.url()})
print(json.dumps(out))
