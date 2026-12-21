# Google Flights APIs compared: a quick test (21 December 2026)

Run by lobstr.io, which sells Google Flights data itself. This is not an independent benchmark: it is a small, open
test, so that anyone can check it or run it again with their own keys.

**Who**: 9 ways to get Google Flights' results as data: lobstr.io, SerpApi, SearchApi, Scrapingdog and HasData (each
an API with a Google Flights call), Bright Data's Google Flights scraper, RapidAPI's "Google Flights" by DataCrawler
(google-flights2, the most subscribed Google Flights API there), the Apify actor `lergassy/google-flights-scraper`
(the most used Google Flights actor of the last 30 days) and fast-flights, the open-source Python library. lobstr.io
was called through its public API like the others. Google itself has had no public flight search API since QPX
Express closed in 2018.

**What it is**: the same three jobs asked of each API, for 10 February 2027, 1 adult, economy, in US dollars, in
English, from the United States, one attempt per call (a second when the first failed), on 21 December 2026, from one
computer. One search does not rank anyone: read the tables as what each API returned that day, not as a score.

**What it is not**: a measure of success rates, of fares checked against Google's own page, or of speed under load.

**Three not tested past a first call**: the free searches or credits of our SerpApi, SearchApi and HasData accounts
were used up for the month. Their first call answered 429, 429 and 403 ("Your account has run out of searches", "You
have used all of the searches for the month", "not_enough_credits"); nothing was bought, and their other calls were
not made. Their prices are in the last table, read from their pricing pages.

## Method

- **Jobs** (`inputs.json`): A, one way, JFK to LAX; B, one way, JFK to LHR; C, a round trip, JFK to LAX, 10 to 17
  February 2027, to its booking options: the search, then the return flights of its first departing itinerary, then
  the booking options of the first of those returns. A and B measure the search's first call: its itineraries, its
  cheapest price, its time and its cost. C counts the calls and the cost to reach the booking options, the return
  flights listed, the booking options, and whether travel agencies sell the trip or only the airline.
- **APIs**: each called as its own documentation says (`bench/vendors.py`, one class per API), with default settings
  unless noted there. Asynchronous APIs (Apify, Bright Data) are polled; their time runs from the request to the
  data. An API with no call for a step of C is marked "not offered". fast-flights ran from this computer's own IP,
  with no proxy.
- **Prices** (`bench/report.py`): the list price of each API's entry paid plan, read on 21 December 2026, applied to
  what each call was billed: its credits (lobstr.io states them in each answer), searches, requests, records (Bright
  Data) or events (Apify, `results/apify_charges.json`). A failed call is counted as free; Bright Data billed none of
  its error records (`results/brightdata_billing.json`). "Per 1,000 searches" is a one-way search's first call times
  1,000.
- **Raw answers** stay private (`raw/`, not committed); `results/calls.jsonl` holds a line per call, its status,
  time and size, and `results/summary.json` the numbers of the tables.

## Results

### A. One way, JFK to LAX: the search's first call

| API | Itineraries | Cheapest | Seconds | Cost of the call | Per 1,000 searches |
|---|---|---|---|---|---|
| lobstr.io | 62 | $153.40 | 27.8 | $0.0040 | $4.00 |
| SerpApi | not tested (429, no searches left) | | 0.5 | | |
| SearchApi | not tested (429, no searches left) | | 0.3 | | |
| Scrapingdog | 28 | $154 | 9.9 | $0.0010 | $1.00 |
| HasData | not tested (403, no credits left) | | 0.6 | | |
| Bright Data | failed twice (400, then an error record) | | 1.3, 443.0 | | |
| RapidAPI (DataCrawler) | 104 | $154 | 6.2 | $0.0003 | $0.32 |
| Apify (lergassy) | 100 | $154 | 8.6 | $0.0900 | $90.00 |
| fast-flights | 24 | $154 | 1.0 | free | free |

### B. One way, JFK to LHR: the search's first call

| API | Itineraries | Cheapest | Seconds | Cost of the call | Per 1,000 searches |
|---|---|---|---|---|---|
| lobstr.io | 101 | $314.50 | 15.8 | $0.0040 | $4.00 |
| SerpApi | not tested | | | | |
| SearchApi | not tested | | | | |
| Scrapingdog | failed twice (400) | | 24.5, 36.1 | | |
| HasData | not tested | | | | |
| Bright Data | failed (an error record) | | 475.4 | | |
| RapidAPI (DataCrawler) | 98 | $315 | 8.5 | $0.0003 | $0.32 |
| Apify (lergassy) | not run (free usage left too small) | | | | |
| fast-flights | 13 | $315 | 1.4 | free | free |

### C. Round trip, JFK to LAX, 10 to 17 February 2027, to the booking options

| API | Calls | Cost | Seconds | Departing itineraries | Return flights | Booking options | Sold by |
|---|---|---|---|---|---|---|---|
| lobstr.io | 3 | $0.0120 | 53.1 | 46 | 81 | 4 | the airline only |
| SerpApi | not tested | | | | | | |
| SearchApi | not tested | | | | | | |
| Scrapingdog | failed twice (400) | | | | | | |
| HasData | not tested | | | | | | |
| Bright Data | failed (an error record) | | | | | | |
| RapidAPI (DataCrawler) | 3 | $0.0010 | 22.8 | 42 | 21 | 4 | the airline only |
| Apify (lergassy) | 1 | $0.0360 | 259.5 | 40 (maxResults 40) | 20 (21 found) | 4 | the airline only |
| fast-flights | 1 | free | 1.5 | 24 | not offered | not offered | |

### What each API bills, at its entry plan's list price (read on 21 December 2026)

| API | Billed | Entry paid plan | Per 1,000 searches |
|---|---|---|---|
| lobstr.io | 2 credits a call | Starter, $0.002 a credit | $4.00 |
| SerpApi | 1 search a call | Starter, $25 a month for 1,000 searches | $25.00 |
| SearchApi | 1 search a call | Developer, $40 a month for 10,000 searches | $4.00 |
| Scrapingdog | 5 credits a call | Lite, $40 a month for 200,000 credits | $1.00 |
| HasData | 15 credits a call | Startup, $59 a month billed monthly for 200,000 credits | $4.43 |
| Bright Data | a record | pay as you go, $1.50 per 1,000 records | no record came back |
| RapidAPI (DataCrawler) | 1 request a call, any endpoint | PRO, $12.99 a month for 40,000 requests | $0.32 |
| Apify (lergassy) | a flight row, $0.0009 | Starter, $19 a month (BRONZE price) | $90.00 at A's 100 rows |
| fast-flights | free | none: one's own IP, proxies extra | free |

A round trip to its booking options takes three calls on every API that chains tokens (lobstr.io, DataCrawler, and
by their documentation SerpApi, SearchApi, Scrapingdog and HasData): three times its search's price.

## Notes from the run

- **How many itineraries.** On A, the APIs that give flight numbers returned 104 itineraries in all, and DataCrawler
  returned all 104. Apify returned 100, its default `maxResults` (it says Google returns up to about 150), all among
  them. lobstr.io returned 62, all among them: the 42 it left out are all two-flight itineraries, from $206. Scrapingdog
  returned 28 and fast-flights 24. On B, lobstr.io returned 101 and DataCrawler 98, 94 of them the same flights.
- **fast-flights reads one of Google's two lists.** Its parser reads the "other flights" list of the page's data,
  not the top flights: none of Google's top flights (4 on A, 5 on B, 4 on C, as lobstr.io's `is_best` marks them) is
  in its answers. Its cheapest matched the others' all the same. It gives no flight numbers (an airline's name and
  times), and runs from one's own IP: no refusal from Google that day, in 1.0 to 1.5 seconds a call.
- **Prices to the cent.** lobstr.io gives each price to the cent ($153.40); the others round it to the dollar ($154),
  as Google's page shows it.
- **The same trip at the end of C.** lobstr.io, DataCrawler and Apify all reached American's AA1 out and AA238 back,
  $306.80 (lobstr.io) or $307, and the same 4 fares, all sold by American itself (Basic Economy to Main Select): no
  travel agency sold that trip that day. lobstr.io listed 81 return flights for AA1, DataCrawler 21 (20 of them among
  lobstr.io's), Apify 21 found and 20 kept (`maxReturnOptions`). Apify resolves an outbound's booking options with its
  cheapest return, AA238 here, in the search's own run: one call, 259 seconds.
- **Links to book.** lobstr.io's and Apify's booking options carry Google's link to the seller; DataCrawler's carry a
  token, and the link is one more call per option (`getBookingURL`, not made here).
- **Apify's budget.** The Apify account's free monthly usage ($5) had $0.066 left after A: C ran with `maxResults` 40,
  not 100 (its return flights and booking options are its top itineraries', which a shorter list keeps), and B was
  not run.
- **Bright Data.** Its "discover by input filters" refused `trip_type` one_way and `cabin` economy (400, "This value
  is not allowed"), the values its documentation lists. Its "collect by URL", given each search's Google Flights
  address, answered after 7 to 8 minutes with one error record ("Crawler error: Timeout waiting for field
  'bookingResults' value") on A, B and C, and billed nothing. The sample on its product page has one record per
  itinerary, each a booking page.
- **Scrapingdog** answered 400 "Something went wrong, please try again" on 5 of its 6 calls (free); its one answer
  (A, second attempt) gives, on 13 of its 28 itineraries, a `difference_percent` of emissions equal to the emissions
  in grams (381000), and times on the hour without their minutes ("2027-02-10 6").
- **DataCrawler** gives `stops` 0 on every itinerary, the two- and three-flight ones too (their `layovers` are
  filled), and a price of "unavailable" on 3 itineraries of B. lobstr.io gives those 3 a price of 0.0 where its
  contract says null, and lists one itinerary of B twice (TP210 and TP1356, at $335.30 and $342.00).
- **lobstr.io's first call of A** was refused (422) for our own request body, which gave the operation's whole id;
  its error said how to split it, and the second attempt is the one measured.
