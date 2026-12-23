# Google Flights APIs compared: a quick test (22 and 23 December 2026)

Run by lobstr.io, which sells Google Flights data itself. This is not an independent benchmark: it is a small, open
test, so that anyone can check it or run it again with their own keys.

**Who**: 9 ways to get Google Flights' results as data: lobstr.io, SerpApi, SearchApi, Scrapingdog and HasData (each
an API with a Google Flights call), Bright Data's Google Flights scraper, RapidAPI's "Google Flights" by DataCrawler
(google-flights2, the most subscribed Google Flights API there), the Apify actor `lergassy/google-flights-scraper`
(the most used Google Flights actor of the last 30 days) and fast-flights, the open-source Python library. lobstr.io
was called through its public API like the others. Google itself has had no public flight search API since QPX
Express closed in 2018.

**What it is**: the same three jobs asked of each API, for 10 February 2027, 1 adult, economy, in US dollars, in
English, from the United States, one attempt per call (a second when the first failed), with each API's default
settings, from one computer. Seven APIs ran on 22 December 2026, 13:03 to 13:39 UTC. lobstr.io (flights/search 2.1.0,
its default `results` complete) and SearchApi (a new key: the first two had no searches left on 22 December) ran on
23 December 2026, 13:51 to 13:55 UTC. Google's lists move from one hour to the next: read the tables as what each API
returned at that time, not as a score. A last test, below, puts four APIs' "more results" options side by side with
lobstr.io at the same minute.

**What it is not**: a measure of success rates or of speed under load.

## Method

- **Jobs** (`inputs.json`): A, one way, JFK to LAX; B, one way, JFK to LHR; C, a round trip, JFK to LAX, 10 to 17
  February 2027, to its booking options: the search, then the return flights of its first departing itinerary, then
  the booking options of the first of those returns. A and B measure the search's first call: its itineraries, its
  cheapest price, its time and its cost. C counts the calls and the cost to reach the booking options, the return
  flights listed, the booking options, and the distinct sellers among them (the airline, travel agencies).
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

## Results (each API's default settings)

### A. One way, JFK to LAX, 10 February 2027: the search's first call

| API | Itineraries | Cheapest | Seconds | Cost of the call | Per 1,000 searches |
|---|---|---|---|---|---|
| lobstr.io | 189 | $145.74 | 11.2 | $0.0040 | $4.00 |
| SerpApi | 28 | $154.00 | 1.7 | $0.0250 | $25.00 |
| SearchApi | 28 | $154.00 | 5.9 | $0.0040 | $4.00 |
| Scrapingdog | failed (400, 400) | | 33.0, 20.6 | | |
| HasData | 28 | $154.00 | 18.9 | $0.0044 | $4.42 |
| Bright Data | failed (200, no data, 200, no data) | | 378.4, 295.2 | | |
| RapidAPI (DataCrawler) | 99 | $154.00 | 10.0 | $0.0003 | $0.32 |
| Apify (lergassy) | 99 | $154.00 | 10.8 | $0.0891 | $89.10 |
| fast-flights | 25 | $154.00 | 1.4 | $0.0000 | $0.00 |

### B. One way, JFK to LHR, 10 February 2027: the search's first call

| API | Itineraries | Cheapest | Seconds | Cost of the call | Per 1,000 searches |
|---|---|---|---|---|---|
| lobstr.io | 185 | $299.44 | 14.5 | $0.0040 | $4.00 |
| SerpApi | 18 | $315.00 | 2.9 | $0.0250 | $25.00 |
| SearchApi | 18 | $315.00 | 1.4 | $0.0040 | $4.00 |
| Scrapingdog | 18 | $315.00 | 2.6 | $0.0010 | $1.00 |
| HasData | 18 | $315.00 | 4.2 | $0.0044 | $4.42 |
| Bright Data | failed (200, no data, 200, no data) | | 383.5, 474.2 | | |
| RapidAPI (DataCrawler) | 0 | none | 20.9 | $0.0003 | $0.32 |
| Apify (lergassy) | 18 | $315.00 | 89.2 | $0.0162 | $16.20 |
| fast-flights | 13 | $315.00 | 1.5 | $0.0000 | $0.00 |

### C. Round trip, JFK to LAX, 10 to 17 February 2027, to the booking options

| API | Calls | Cost | Seconds | Departing itineraries | Return flights | Booking options | Sellers |
|---|---|---|---|---|---|---|---|
| lobstr.io | 3 | $0.0120 | 47.4 | 73 | 20 | 11 | 7 |
| SerpApi | 3 | $0.0750 | 36.2 | 28 | 11 | 13 | 9 |
| SearchApi | 3 | $0.0120 | 8.8 | 28 | 10 | 4 | 1 |
| Scrapingdog | failed (400, 400) | | | | | | |
| HasData | 3 | $0.0133 | 43.0 | 28 | 11 | 14 | 10 |
| Bright Data | failed (200, no data, 200, no data) | | | | | | |
| RapidAPI (DataCrawler) | 3 | $0.0010 | 15.0 | 42 | 10 | 5 | 1 |
| Apify (lergassy) | 1 | $0.0252 | 347.5 | 28 | 10 | 0 |  |
| fast-flights | 1 | $0.0000 | 1.7 | 25 | not offered | not offered |  |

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
| Apify (lergassy) | a flight row, $0.0009 | Starter, $19 a month (BRONZE price) | $89.10 at A's 99 rows |
| fast-flights | free | none: one's own IP, proxies extra | free |

A round trip to its booking options takes three calls on every API that chains tokens: three times its search's
price.

## With every "more results" option on (22 December 2026, 18:52 UTC, job A, same minute)

Each API's documentation was read for options that return more than its first list (22 December 2026), and each was
called once with them, started together with lobstr.io. Itineraries are matched by their flight numbers.

| Call | Options | Seconds | Itineraries | Cheapest | Self transfers |
|---|---|---|---|---|---|
| lobstr.io flights/search 2.0.2 | none (its default) | 13.8 | 201 | $145.52 | 26, labelled |
| SearchApi | none | 1.7 | 28 | $154 | 0 |
| SearchApi | show_cheapest_flights | 1.4 | 28 | $154 | 0 |
| SearchApi | show_hidden_flights | 3.0 | 104 | $154 | 0 |
| SearchApi | show_cheapest_flights, show_hidden_flights | 2.2 | 104 | $154 | 0 |
| SearchApi | show_cheapest_flights, show_hidden_flights, expanded_search | 14.4 | 201 | $146 | 26, not labelled |

The same day, about 18:45 UTC, one call each: SerpApi with `show_hidden` and `deep_search` (3.4 s), HasData with
`deepSearch` and `showHidden` (11.0 s), DataCrawler with `show_hidden` (11.8 s) and Apify with `maxResults` 300 (14.3 s)
each returned 104 itineraries, cheapest $154, no self transfer, all 104 among lobstr.io's. Scrapingdog and fast-flights
document no such option.

With its three options together, SearchApi returned the same 201 itineraries as lobstr.io at the same minute. What
differs: lobstr.io marks the self transfers (`has_separate_tickets`, `is_self_transfer`), which SearchApi's answer does
not say anywhere, and gives prices to the cent where SearchApi rounds them to the dollar.

## Notes from the run

- **Two lists on Google's page.** Google Flights opens on its "Best" tab; its "Cheapest" tab, expanded, holds about
  twice as many itineraries, self transfers included (separate tickets Google combines). Every API's default returned
  the Best tab's first list (18 to 28 itineraries) or its "View more flights" list (99 with DataCrawler and Apify);
  lobstr.io's default returns the Cheapest tab's whole list (189 on A, 185 on B, 29 and 14 of them self transfers). Its
  `results` normal returns the Best tab's list instead, faster.
- **The cheapest fare.** On A, the cheapest itinerary every API found was $154; lobstr.io's was $145.74, a self
  transfer (Alaska AS631, then Frontier F9 3308), and $147.70 without separate tickets.
- **Prices to the cent.** lobstr.io gives each price to the cent; the others round it to the dollar, as Google's page
  shows it.
- **The same trip at the end of C.** lobstr.io, SerpApi, HasData and DataCrawler reached JetBlue's B6 2223 out and B6
  724 back: $299.02 for lobstr.io on 23 December, $307 for the others on 22 December. Its booking options: lobstr.io 11
  from 7 sellers (JetBlue, wego, Super.com, Priceline, EaseMyTrip, ly.com, kiss&fly), SerpApi 13 from 9, HasData 14
  from 10, DataCrawler 5 and SearchApi 4, JetBlue's own only. Apify returned none.
- **Return flights of C.** For B6 2223, lobstr.io listed 20 return flights on 23 December, all JetBlue, as Google's
  own page showed them that day (checked in a browser, sorted by top flights and by price); the others listed 10 or
  11 on 22 December. On 22 December, lobstr.io's 2.0.1 listed 61 for the same departure: those 20 and 41 Alaska returns
  on separate tickets, which Google no longer showed the next day.
- **Refusals and retries.** lobstr.io's first calls of B and C were refused by Google (503 `site_unavailable`, not
  charged), the second attempts are the ones measured. Scrapingdog answered 400 "Something went wrong, please try
  again" on both attempts of A and C (free); B came on its second attempt. DataCrawler's B returned 0 itineraries
  with a success status, and its first booking call of C answered "Invalid booking token"; the second is measured.
  fast-flights' first call of A got a Google verification page from this computer's IP; its second is measured.
- **Bright Data.** Its "discover by input filters" refused `trip_type` one_way and `cabin` economy (400, "This value
  is not allowed"), the values its documentation lists. Its "collect by URL", given each search's Google Flights
  address, answered after 5 to 8 minutes with no data on A, B and C, twice each, and billed nothing.
- **Apify** sets `maxResults` to 100 by default (up to 300; its README says Google returns up to about 150): 99 on A.
