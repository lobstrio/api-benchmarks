# Expedia review APIs compared: a quick test (21 December 2026)

Run by lobstr.io, which sells Expedia review data itself. This is not an independent benchmark: it is a small, open
test, so that anyone can check it or run it again with their own keys.

**Who**: 7 APIs that read Expedia's reviews with calls made for it: lobstr.io, Outscraper, Wextractor, StayAPI and
three Apify actors (`memo23/expedia-scraper`, the most users in all and over the last 30 days;
`h_reviews/expedia-hotels-com-reviews-scraper`, the most runs; `factden/expedia-hotel-reviews-scraper`). lobstr.io was
called through its public API like the others. Expedia's own API was not: Rapid serves the partners Expedia approves,
and its Guest Reviews API gives up to 100 reviews a hotel (its documentation). Not in the table: EveryInfra (its free
credit asks for a GitHub account), Bright Data (its Scraper API lists 1,260 datasets, none for Expedia) and RapidAPI
(none of our subscriptions reads Expedia; none was added).

**What it is**: the same three jobs asked of each API, one attempt per call (two for memo23's activity, as its
error asked), on 21 December 2026, from one computer, with only what each account already held: free tiers and free
credits, nothing bought. Where that could not pay for a job, the job's cost is estimated from the API's public price,
and said so. One hotel and one activity do not rank anyone: read the tables as what each API returned that day, not
as a score.

**What it is not**: a measure of success rates or of speed under load.

## Method

- **The hotel** (`inputs.json`): DoubleTree by Hilton San Diego Del Mar, Expedia property 15236, 2,678 reviews on
  Expedia that day.
- **The first page**, newest first: each API's own page where it pages (lobstr.io 50 reviews, Wextractor 10, StayAPI
  5, its maximum); 10 asked, the size of Expedia's own page, where it takes a number (Outscraper and the Apify actors,
  which returned 18 to 20).
- **Facts**: the 9 that Expedia's page shows on a review: rating, text, date, traveler type, stay, liked/disliked,
  hotel response, photos, verified. A fact counts when the API's records hold it on every review where Expedia shows
  it (reviews matched by Expedia's review id). Titles: no recent review has one (63 of the 2,678 do, written between
  February 2024 and October 2025), so the table only says whether the record has a title field.
- **The reference** is Expedia's page, read in Chrome (the 10 newest; reviews 53 to 60; the activity's count and first
  reviews). lobstr.io's records match it on the 10 newest but one fact: on one review, Expedia's page shows the
  hotel's response with a later author and date (the same words); the four other APIs that returned that review agree
  with lobstr.io. lobstr.io's full read then serves as the reference, review by review. Where it does not match
  Expedia's page: the day Expedia shows is missing on 150 of the 2,678 reviews (3 of 54 pages) and the reviewer's
  country on 50 (1 page) (`submitted_at` is on all, and can differ from the day shown, 10 November against 30 November
  on one); and Expedia shows a helpful-vote count under each review that lobstr.io's records do not hold (Apify
  h_reviews and factden do).
- **lobstr.io's version**: expedia/reviews/list 3.1.0, run again on 21 December 2026 at 22:08 to 22:11 UTC, 5 credits a
  call. The first run, an hour earlier on 3.0.0 at 1 credit a call, found pages that Expedia answers in one of two
  layouts, one without the day and one without the country: 1,150 reviews without the day, 1,528 without the country.
  3.1.0 reads both layouts of a page. The other APIs' figures are from the first run.
- **Every review**: run where the account could pay for it (lobstr.io). Elsewhere estimated: the requests needed times
  the request's price, or the reviews times the review's price. StayAPI's last page (page 535) was read, to see that it
  reaches the oldest review.
- **The activity**: the Empire State Building ticket, Expedia activity 183589, 2,033 reviews; its address as it is,
  10 reviews asked where the API takes a number.
- **APIs**: each called as its own documentation says (`bench/vendors.py`, one class per API), with default settings
  unless noted there. Asynchronous APIs (Outscraper, Apify) are polled; their time runs from the request to the data.
- **Prices** (`bench/report.py`): the list price of each API's entry paid plan, read on 21 December 2026, applied to
  what each call was billed: lobstr.io's credits ($20 a month for 10,000, 5 a call of 50 reviews), Outscraper's
  reviews ($3 per 1,000 after the first 500 of a month), Wextractor's requests ($30 a month for 5,000, 10 reviews a
  request), StayAPI's requests ($49 a month for 1,500, 5 reviews a request), the Apify actors' events at Starter prices
  (`results/apify_charges.json`). A failed call is counted as free. "Per 1,000" divides a call's cost by what it
  returned.
- **Raw answers** stay private (they hold travelers' names and words); `results/` holds only the measures.

## Results

### The first page of reviews, newest first

| API | Reviews | Of Expedia's 10 newest | Facts (of 9) | Missing | Title field | Seconds | Cost | Per 1,000 |
|---|---|---|---|---|---|---|---|---|
| lobstr.io | 50 | 10 | 9 | none | yes | 2.6 | $0.0100 | $0.20 |
| Outscraper | 20 | 1 | 6 | stay, photos, verified | no | 6.6 | $0.0600 | $3.00 |
| Wextractor | refused (403): "You have reached your quota" | | | | | 0.9 | | |
| StayAPI | 5 | 5 | 4 | traveler type, stay, liked/disliked, photos, verified | no | 4.0 | $0.0327 | $6.53 |
| Apify (memo23) | 20 | 10 | 9 | none | yes | 6.5 | $0.0600 | $3.00 |
| Apify (h_reviews) | 20 | 8 | 7 | traveler type, verified | yes | 10.1 | $0.0170 | $0.85 |
| Apify (factden) | 18 | 8 | 7 | traveler type, stay | no | 8.0 | $0.0464 | $2.58 |

### Every review of the hotel (2,678 on Expedia that day)

| API | Reached | Minutes | Cost | Per 1,000 reviews | How |
|---|---|---|---|---|---|
| lobstr.io | 2,678 of 2,678 | 2.6 | $0.540 | $0.202 | run: 54 calls of 2.1 to 6.8 s (median 2.8) |
| Outscraper | not run | | $8.03 | $3.00 | estimated; the first 500 of a month free: $6.53 |
| Wextractor | not run | | $1.61 | $0.60 | estimated: 268 requests |
| StayAPI | not run | | $17.51 | $6.54 | estimated: 536 requests; its last page holds the oldest review |
| Apify (memo23) | not run | | $6.70 | $2.50 | estimated: $2.50 per 1,000 + $0.009 a run |
| Apify (h_reviews) | not run | | $2.14 | $0.80 | estimated: $0.80 per 1,000 + $0.001 a run |
| Apify (factden) | not run | | $6.16 | $2.30 | estimated: $2.30 per 1,000 + $0.005 a run |

### An activity's reviews (Empire State Building ticket, 2,033 reviews on Expedia)

| API | Activities | Reviews | Seconds | Billed |
|---|---|---|---|---|
| lobstr.io | in its docs; read | 50, and the total, 2,033 | 3.9 | $0.0100 |
| Outscraper | not in its docs; answered an empty list | 0 | 6.5 | nothing |
| Wextractor | no call: it takes a hotel's number | | | |
| StayAPI | no call for an activity | | | |
| Apify (memo23) | in its docs; two runs 20 minutes apart read nothing: "Expedia/Hotels.com did not return data for this run" | 0 | 57.2, 55.5 | $0.008 a run (its start) |
| Apify (h_reviews) | not in its docs; its run ended with no review | 0 | 13.2 | $0.001 (its start) |
| Apify (factden) | not in its docs; refused: "No valid Expedia Group hotel URLs or IDs" | 0 | 3.9 | $0.005 (its start) |

## What the test spent

All from what the accounts held, nothing bought (`results/summary.json`, `ledger`): lobstr.io 281 credits on 3.1.0 (56
calls at 5 credits and one call before the bench), $0.562 at Starter, after 57 credits on 3.0.0; Apify $0.153 of its free plan's $5 a month; Outscraper 20 reviews,
billed $0.00 (its free 500 a month); StayAPI 2 of its 50 free requests; Wextractor nothing.

## Notes from the run

- Outscraper, asked for the 10 newest (`sort=NEWEST_TO_OLDEST`), returned 20 reviews in the order Expedia calls "Most
  relevant": 1 of them among the 10 newest. Its 20 reviews were billed within its free 500 of the month.
- The Apify actors, asked for 10 reviews, returned 20 (memo23, h_reviews) and billed them. factden stopped at 18: each
  run was capped at what the free plan had left for it (`maxTotalChargeUsd`), and its run says "Halted at PPE cap".
- Apify h_reviews and factden left out 2 of Expedia's 10 newest and 6 of its first 28; 5 of the 6 were published on
  Expedia about three weeks after they were written. memo23 returned Expedia's first 20, in its order.
- Apify memo23 bills $0.001 for each photo of the hotel's gallery (100 to 300) unless `includePropertyImages` is off;
  it was turned off, as those photos are not reviews.
- Wextractor's free trial was "pending review" that day; its API answered 403 to the first call, so no job ran. Its
  documentation lists for each review a title, the text, the rating, the date, the stay, the travelers and the reply.
- StayAPI's description says 50 reviews a page; its API refuses more than 5 (422, not billed).
- lobstr.io's 54 calls read all 2,678 reviews, none twice, down to one written on 16 December 2023, the review
  StayAPI's last page also ends with.
