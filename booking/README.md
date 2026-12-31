# Booking.com APIs compared: a quick test (31 December 2026)

Run by lobstr.io, which sells web data itself. This is not an independent benchmark:
it is a small, open test, so that anyone can check it or run it again with their own keys.

**Who**: 7 APIs that return Booking.com stays as data: lobstr.io, Apify (the `voyager/booking-scraper` and
`voyager/booking-reviews-scraper` actors), Bright Data (its Web Scraper API, on its "Booking Listings Search",
"Booking Hotel Listings" and "Booking Reviews" scrapers), SerpApi (its Booking engine), HasData (its Booking Search
and Booking Property APIs), StayAPI and SearchApi (its `booking`, `booking_property` and `booking_reviews` engines).
lobstr.io is called through its public API like the others.

**Booking.com's own APIs were not called**: its Demand API is for its affiliate partners, its Connectivity APIs for
properties and their connectivity providers. This test compares the APIs a developer can sign up to.

**What it is**: four jobs asked of each API, one attempt per call (a second only when the first failed, never a
third), with each API's default settings, from one computer, on 31 December 2026 between 10:42 and 11:04 UTC. One
exception: lobstr.io's job 3 ran again at 14:33 UTC, once its new `booking/rooms/list` was live (Notes). The
seven APIs got each job at the same time (one thread per API), job after job. No Booking.com page was loaded for this
test: the tables compare the APIs with each other.

**What it is not**: a measure of success rates at scale, of speed under load, or of relevance. Booking.com's lists
move from one request to the next: read the tables as what each API returned at that time, not as a score.

## Method

- **Jobs** (`inputs.json`), the same inputs for every API: San Diego, 12 to 14 February 2027, 2 adults, 1 room, prices
  in USD.
  1. a search, page 1;
  2. page 2 of the same search, the way each API pages: lobstr.io sends back its answer's `next` as it is; SerpApi
     its `serpapi_pagination.next` (offset and `session_token`); HasData its `pagination.nextPageToken`; SearchApi
     `page=2`; StayAPI `offset=25`. Apify and Bright Data take no page, only a number of stays: asked for 50 (two
     pages of 25), the stays past their own first 25 are their page 2;
  3. one hotel whole, for the same dates: DoubleTree by Hilton San Diego Del Mar
     (`https://www.booking.com/hotel/us/doubletree-san-diego-del-mar.html`), given as its address, or as the id the
     API's own lookup gives (StayAPI: 29873). SerpApi has no hotel call: not offered;
  4. that hotel's reviews, first page, newest first. SerpApi and HasData have no review call: not offered.
- **APIs**: each called as its own documentation says (`bench/vendors.py`, one class per API). The Apify actors run
  with the smallest row limit that covers the job (25, 50, 1 hotel, 25 reviews) and a `maxTotalChargeUsd` guard; Bright
  Data with `limit_per_input` (25, 50, 1, 25). Asynchronous APIs (Apify, Bright Data) are polled: their time runs from
  the request to the data.
- **lobstr.io**: `booking/hotels/search` and its `next` for page 2, `booking/hotels/get` then `booking/rooms/list`
  with the dates (two calls), `booking/reviews/list` sorted newest first.
- **StayAPI** reads a hotel in separate calls, as its docs list them: `hotel/details`, `hotel/rooms`,
  `hotel/facilities`, `hotel/reviews/scores` and `hotel/price-calendar` (February 2027), after `hotel/url-to-id`. Its
  search needs a destination id first (`destinations/lookup`, kept for page 2).
- **Counting** (`bench/parse.py`, `bench/report.py`): the same fields for every API, as each names them. Jobs 1 and
  2 (10 fields): id or address, name, price, currency, stars, review score, review count, address, coordinates,
  distance. Job 3 (8): name, rooms, room prices, facilities, scores by topic, description, policies, price calendar.
  Job 4 (11): score, title, liked, disliked, date, reviewer's name, country, traveler type, stay dates, room, the
  hotel's reply. A field counts as given when one record holds a value; "Cells filled" is the share of records x
  fields that hold one (a guest who wrote no title or text leaves those cells empty for every API);
  `results/summary.json` gives each field's share of records.
- **Overlap**: the stays of each API's page 1 (job 1), compared pair by pair, by Booking.com's numeric id, the hotel
  page's name, or the hotel's name; the reviews of job 4 by reviewer, day and text.
- **Prices**: each API's best public plan (the lowest unit price it sells without a quote, paid monthly), read on its
  pricing page on 31 December 2026: per 1,000 hotels, a per-call price divided by the stays that API's page 1 held
  here, a per-record price times 1,000; per 1,000 reviews, the same on job 4; per hotel, the calls job 3 took. What
  each call was billed is in `results/calls.jsonl` (`billed`), Apify's events, counted after each run, in
  `results/apify_charges.json`, and the run's spend in `results/spent.json`.
- **Raw answers** stay private (`raw/`, not committed); `results/calls.jsonl` holds a line per call (status, seconds,
  bytes, records, billed), `results/summary.json` the numbers below.

## Results (each API's default settings)

<!-- tables: python3 bench/report.py readme -->
### Job 1: Search, page 1 (median 3.7 seconds)

| API | Answered | Seconds | Stays | Fields given (of 10) | Cells filled | Missing | Per 1,000 hotels (best plan) | Total stays it reports |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lobstr.io | yes | 3.4 | 50 (3 flagged as ads) | 10 | 99% | none | $0.010 | 615 |
| Apify (voyager) | yes | 127.4 | 25 | 9 | 74% | distance | $2.000 |  |
| Bright Data | yes | 176.3 | 25 | 10 | 98% | none | $1.300 | 615 |
| SerpApi | yes | 1.3 | 25 (3 flagged as ads) | 10 | 100% | none | $0.079 | 615 |
| HasData | yes | 4.1 | 25 | 10 | 99% | none | $0.033 | 615 |
| StayAPI | yes | 3.1 | 25 | 10 | 100% | none | $0.180 | 615 |
| SearchApi | yes | 3.7 | 19 (2 flagged as ads) | 10 | 100% | none | $0.053 | 615 |

### Job 2: Search, page 2 (median 2.7 seconds)

| API | Answered | Seconds | Stays | Fields given (of 10) | Cells filled | Missing | Per 1,000 hotels (best plan) | New on page 2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lobstr.io | yes | 3.2 | 50 | 10 | 99% | none | $0.010 | 47 |
| Apify (voyager) | yes | 133.0 | 25 | 9 | 81% | distance | $2.000 | 25 |
| Bright Data | yes | 36.2 | 25 | 10 | 100% | none | $1.300 | 22 |
| SerpApi | yes | 1.3 | 25 | 10 | 100% | none | $0.079 | 24 |
| HasData | yes | 2.7 | 25 | 10 | 100% | none | $0.033 | 24 |
| StayAPI | yes | 2.2 | 25 | 10 | 99% | none | $0.180 | 25 |
| SearchApi | yes | 1.5 | 25 | 10 | 100% | none | $0.053 | 23 |

### Job 3: One hotel whole, for the same dates (median 16.7 seconds)

| API | Answered | Seconds | Records | Fields given (of 8) | Cells filled | Missing | Per hotel (best plan) | Room types | Priced offers | Facilities | Scores by topic | Calendar days |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lobstr.io | yes | 23.6 | 1 | 8 | 100% | none | $0.0010 | 10 (+84 from partner sellers) | 40 | 57 | 7 | 31 |
| Apify (voyager) | yes | 76.8 | 1 | 6 | 75% | scores by topic, price calendar | $0.0021 | 8 | 48 | 67 |  |  |
| Bright Data | yes | 531.5 | 1 | 5 | 62% | rooms, room prices, price calendar | $0.0013 |  |  | 20 | 7 |  |
| SerpApi | not offered | | | | | | | | | | | |
| HasData | yes | 4.5 | 1 | 7 | 88% | price calendar | $0.0008 | 8 | 48 | 10 | 7 |  |
| StayAPI | yes | 9.9 | 1 | 8 | 100% | none | $0.0225 | 8 | 48 | 60 | 7 | 28 |
| SearchApi | yes | 4.4 | 1 | 7 | 88% | price calendar | $0.0010 | 8 | 48 | 9 | 7 |  |

### Job 4: The hotel's reviews, first page, newest first (median 4.7 seconds)

| API | Answered | Seconds | Reviews | Fields given (of 11) | Cells filled | Missing | Per 1,000 reviews (best plan) | Newest, oldest |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lobstr.io | yes | 2.5 | 25 | 11 | 78% | none | $0.020 | 2026-12-30, 2026-12-12 |
| Apify (voyager) | yes | 41.4 | 25 | 11 | 84% | none | $0.900 | 2026-12-30, 2026-12-12 |
| Bright Data | yes | 81.1 | 25 (15 different) | 11 | 92% | none | $1.300 | 2026-12-22, 2026-08-09 |
| SerpApi | not offered | | | | | | | |
| HasData | not offered | | | | | | | |
| StayAPI | yes | 4.7 | 25 | 11 | 78% | none | $0.180 | 2026-12-30, 2026-12-12 |
| SearchApi | yes | 2.9 | 10 | 11 | 81% | none | $0.100 | 2026-12-30, 2026-12-26 |

### Price, best public plan

| API | Plan | Per 1,000 hotels | Per 1,000 reviews | Per hotel |
| --- | --- | --- | --- | --- |
| lobstr.io | Team, $500 a month for 1,000,000 credits; 1 credit a call | $0.010 | $0.020 | $0.0010 |
| Apify (voyager) | Business ($999 a month), the actors' GOLD prices: $0.002 a hotel, $0.001 the rooms add-on, $0.0009 a review, $0.00005 an actor start per GB (2 GB) | $2.000 | $0.900 | $0.0021 |
| Bright Data | Scale, $499 a month for 384,000 records; 1 record a hotel or a review | $1.300 | $1.300 | $0.0013 |
| SerpApi | Cloud 54M, $106,050 a month for 54,000,000 searches; 1 search a call | $0.079 |  |  |
| HasData | $1,660 a month for 20,000,000 credits; 10 credits a request | $0.033 |  | $0.0008 |
| StayAPI | Scale, $450 a month (a promotion; $900 listed) for 100,000 requests; 1 credit a request | $0.180 | $0.180 | $0.0225 |
| SearchApi | $5,000 a month for 5,000,000 searches; 1 search a call | $0.053 | $0.100 | $0.0010 |

### Page 1 overlap (stays in common)

| Pair | Stays in common |
| --- | --- |
| lobstr.io (50) / Apify (voyager) (25) | 0 |
| lobstr.io (50) / Bright Data (25) | 19 |
| lobstr.io (50) / SerpApi (25) | 20 |
| lobstr.io (50) / HasData (25) | 21 |
| lobstr.io (50) / StayAPI (25) | 9 |
| lobstr.io (50) / SearchApi (19) | 8 |
| Apify (voyager) (25) / Bright Data (25) | 0 |
| Apify (voyager) (25) / SerpApi (25) | 0 |
| Apify (voyager) (25) / HasData (25) | 0 |
| Apify (voyager) (25) / StayAPI (25) | 1 |
| Apify (voyager) (25) / SearchApi (19) | 0 |
| Bright Data (25) / SerpApi (25) | 12 |
| Bright Data (25) / HasData (25) | 12 |
| Bright Data (25) / StayAPI (25) | 2 |
| Bright Data (25) / SearchApi (19) | 6 |
| SerpApi (25) / HasData (25) | 24 |
| SerpApi (25) / StayAPI (25) | 5 |
| SerpApi (25) / SearchApi (19) | 7 |
| HasData (25) / StayAPI (25) | 5 |
| HasData (25) / SearchApi (19) | 7 |
| StayAPI (25) / SearchApi (19) | 7 |
<!-- /tables -->

"Stays" counts every stay of the answer, ads included: lobstr.io, SerpApi and SearchApi flag theirs; the others flag
none. lobstr.io's page holds 50 stays, SearchApi's page 1 held 19 (its page 2, 25), the others' 25. Per 1,000 hotels,
SerpApi's price is $0.079 at its default 25 stays a search, $0.020 with `limit=100` (the depth run below).

Bright Data's 25 review rows hold 15 different reviews (below): per 1,000 different reviews, $2.17.

## Which stays each API returns

The seven APIs were asked the same search in the same minute (10:42 UTC). Their page 1 held 194 stays, 103 of them
different; none was on all seven, **1 on six** (Hard Rock Hotel San Diego: all but Apify), 5 on five, 8 on four, 10 on
three, 22 on two, 57 on one API only. Every API that gives a count of the search's stays gave the same, 615 (Apify's
answer has none).

- SerpApi and HasData share 24 stays of 25; their first 10 are the same, in the same order. lobstr.io's first 25 stays hold 18 of SerpApi's
  page 1, 18 of HasData's, 14 of Bright Data's, 6 of SearchApi's, 5 of StayAPI's; its 50 hold 21 of HasData's.
- Apify's page 1 shares no stay with five of the others, and 1 with StayAPI: the actor orders by distance from the
  searched place by default (`sortBy: distance_from_search`). 24 of its 25 stays are in lobstr.io's whole list of the
  search (the depth run below), between its 102nd and 467th stay.
- The hotel of job 3 was on no API's page 1.

## Notes from the run

- **lobstr.io** answered jobs 1, 2 and 4 in 2.5 to 3.4 seconds, 1 credit a call; job 3, two calls, in 23.6. Its
  search pages hold 50 stays, each with
  its price for the stay, stars, rating and review count, address, coordinates and distance; 3 on page 1 are flagged
  as ads (`ad`), 2 of which come again unflagged on later pages. Page 2 (`next`, sent as it is) gave 47 stays page 1 did not
  have. Job 3 ran again at 14:33 UTC, once `booking/hotels/get` 1.1.0 and `booking/rooms/list` 1.0.0 were live (the
  first answer, at 10:50, stays in `results/calls.jsonl` as attempt 1: one priced offer, the stay's lowest, and a null
  `description`). Two calls, 23.6 seconds, 2 credits: `hotels/get` gave 94 rooms (Booking.com's 10 room types, with
  their sizes, beds and photos, and 84 rooms from partner sellers, `source: partner`), the description (110 words),
  57 facilities, 7 scores by topic, the children and bed policies, a 31-day price calendar, 115 photos, 7 questions and
  answers and 29 places around; `rooms/list` gave 40 offers for two adults, 8 rooms with 5 rates each ($471.76 to
  $775 for two nights, taxes apart), each with its meal plan, cancellation and prepayment terms and units left.
  HasData's 48 options for the same rooms: 40 for two guests (32 at lobstr.io's price) and one for one guest per
  room. Job 4: 25 reviews, newest first.
- **Apify** (`voyager/booking-scraper`) reads each stay of a search whole: page 1 took 127 seconds, page 2 (50 stays)
  133. Its search records have no distance; 4 of its 25 page-1 stays have stars, 15 a review score. On job 1 our client
  stopped waiting for the run's start request after 180 seconds (`ReadTimeout`) while the run went on and succeeded:
  its run and dataset were read afterwards, no second run was started (`raw/`, and the line marked `recovered` in
  `results/calls.jsonl`); its time is the run's 126 seconds plus the dataset read. `bench/vendors.py` now starts runs
  without waiting and polls them. Job 3 by the hotel's address: 8 rooms with 48 priced options (taxes included), 67
  facilities in 18 groups, description, check-in and check-out, fine print; no scores by topic (`categoryReviews`
  empty), no calendar. The add-on asked for (`extractAdditionalHotelData`: `surroundings`, `roomOfferings`) returned
  neither field and was not charged. `voyager/booking-reviews-scraper` gave 25 reviews newest first
  (`f_recent_desc`), the same 25 as lobstr.io and StayAPI; it fills every review's title, with the score's word
  ("Exceptional") when the guest wrote none.
- **Bright Data** took 176 seconds for page 1 and 36 for page 2 (50 stays, the stays past the first 25 its page 2;
  ordered by its `hotel_rank`). Job 3 took 532 seconds: description, 20 popular facilities, 7 scores by topic, 9
  house rules, fine print, 10 places around, 10 top reviews; its `availability` list was empty, so no rooms or prices
  for the dates. Job 4: 25 rows, the first 10 of which come again among the next 15 with another id and date format
  (`Janny_22_December_2026` and `01a00d0c81773295`): 15 different reviews, from 22 December back to 9 August 2026.
  `sort_by` was left at its default, `""`: its docs give no value for newest first. Every snapshot stayed within its
  `limit_per_input`.
- **SerpApi** answered each search in 1.3 seconds: 25 stays, 3 of them sponsored on page 1; page 2 gave 24 stays page
  1 did not have. No hotel or review call.
- **HasData** answered in 2.7 to 4.5 seconds. Its first answer to job 1 was a 422 (`currency: enum validation
  failed`): our call sent `USD`, its API takes `usd`. The second attempt, with `usd`, answered (200). Its balance moved
  by 30 credits, the three answered requests. Job 3 (`booking/place`): 8 rooms with 48 priced variants, 10
  facilities, 7 scores by topic, 8 house rules, 10 featured reviews, 20 questions and answers; no calendar. No review
  call.
- **StayAPI** answered each call in 2 to 5 seconds. Its search took a destination lookup first (2 requests for page 1,
  1 for page 2). Job 3 was read in two parts: details and rooms at 10:50 UTC (with `hotel/url-to-id`), then
  facilities, scores and calendar at 10:52 UTC, once its docs showed they are separate calls; 6 requests, 9.9 seconds
  of calls in all: 8 rooms and 48 rates, 60 facilities, 7 scores by topic, check-in and check-out times, a 28-day
  calendar (February 2027). Job 4: 25 reviews newest first (`recent_desc`), the same 25 as lobstr.io.
- **SearchApi** answered in 1.5 to 4.4 seconds. Page 1 held 19 stays (2 sponsored), page 2 25. Job 3
  (`booking_property`): 48 rates over 8 room types, 9 amenities, 7 scores by topic, house rules, fine print, 20
  questions and answers, a description cut with "..."; no calendar. Job 4 (`booking_reviews`, `sort_by=newest`): 10
  reviews a page, the same first 10 as lobstr.io; 119 pages for this hotel.

## How far one search goes, and all the reviews

Job 1's search and job 4's reviews, followed to their end (`bench/depth.py`; `results/depth.json`), on 31 December
2026 between 10:55 and 11:03 UTC:

| API | What | Pages | Records | Different | Count it reports | Seconds of calls | Cost |
| --- | --- | --- | --- | --- | --- | --- | --- |
| lobstr.io | the search, `next` to the end | 13 | 615 | 570 | 615 | 90.5 | 13 credits |
| SerpApi | the search, `limit=100`, `offset` | 8 (the last empty) | 615 | 602 | 615 | 18.9 | 8 searches |
| lobstr.io | the hotel's reviews, newest first, `next` to the end | 48 | 1,187 | 1,187 | 1,187 | 327.8 | 48 credits |

Both reached the search's 615 stays. lobstr.io's 615 hold 570 different stays: 2 of its page-1 ads come again
unflagged on a later page, and 43 other stays come on two of its pages; SerpApi's 615 hold 602. The two
lists share 569 stays, 603 in all. lobstr.io's reviews reached the hotel's 1,187, each once.

## What the run spent

`results/spent.json`, from each account's balance before (10:41 UTC) and after (11:04 UTC):

| API | Spent | Account |
| --- | --- | --- |
| lobstr.io | 65 credits: 4 jobs, 13 search pages and 48 review pages (its answers' `cost`) | shared team account |
| Apify | $0.4304: search $0.1251 (25 stays) and $0.2501 (50), hotel $0.0051, reviews $0.0501 (25) | free plan credit |
| Bright Data | 101 records ($0.1515 at its pay-as-you-go price): 25 + 50 stays, 1 hotel, 25 reviews | paid account |
| SerpApi | 10 searches: 2 jobs, 8 depth pages | free plan |
| HasData | 30 credits (3 requests; the 422 was not billed) | free plan |
| StayAPI | 10 requests: search 3, hotel 6, reviews 1 | free plan |
| SearchApi | 4 searches | free plan |

## Run it again

Write your own keys in `.env` (`LOBSTR_API_KEY`, `APIFY_TOKEN`, `BRIGHTDATA_API_TOKEN`, `SERPAPI_API_KEY`,
`HASDATA_API_KEY`, `STAYAPI_API_KEY`, `SEARCHAPI_API_KEY`: the names `bench/vendors.py` reads), then:

```
python3 bench/balances.py before
python3 bench/run.py 1 lobstr apify brightdata serpapi hasdata stayapi searchapi
python3 bench/run.py 2 ...; python3 bench/run.py 3 ...; python3 bench/run.py 4 ...
python3 bench/depth.py lobstr_search lobstr_reviews serpapi
python3 bench/apify_charges.py
python3 bench/balances.py after
python3 bench/report.py
```

`bench/recount.py` counts each line's records again from the kept answers with the final `parse.py`;
`bench/complete_stayapi_hotel.py` is the one-off that read StayAPI's facilities, scores and calendar for job 3
(`bench/vendors.py` now reads them in the hotel call).
