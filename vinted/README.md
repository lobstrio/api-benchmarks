# Vinted APIs compared: a quick test (20 December 2026)

Run by lobstr.io, which sells Vinted data itself. This is not an independent benchmark: it is a small, open test, so
that anyone can check it or run it again with their own keys.

**Who**: 8 APIs that read Vinted with calls made for it: lobstr.io, ReefAPI, SellerComps, RapidAPI's "Vinted API" by
Pinto Studio (vinted-api3, its most subscribed Vinted API with a working service level), two Apify actors
(`epicscrapers/vinted-search-scraper`, the most users in all and over the last 30 days, and `topapi/vinted-scraper`,
the other one that reads reviews one by one), Bright Data's "Vinted - Global" scraper and Scrappa. lobstr.io was
called through its public API like the others. Vinted's own API (Vinted Pro Integrations) was not: it serves
approved Pro sellers, for their own listings and orders, and has no search, member or review call. ScrapeBadger,
which has Vinted calls too, is not in the table: its free credits could not be obtained that day.

**What it is**: the same three jobs asked of each API, on vinted.co.uk, one attempt per call, on 20 December 2026,
from one computer. One search and one item do not rank anyone: read the tables as what each API returned that day,
not as a score.

**What it is not**: a measure of success rates, of relevance or of speed under load.

## Method

- **Search** (`inputs.json`): "levis 501", the first page, in Vinted's default order (relevance) where the API takes
  an order, 96 items asked for (the size of Vinted's own pages) where it takes a number. The Apify actors take a
  number of items: they were asked for 96.
- **One item**: item 10960328578 (a pair of vintage Levi's 501, sold by a business seller), whole. 13 facts a buyer
  reads on its page: title, description, price, buyer protection fee, brand, size, condition, colour, category, every
  photo (9), favourites, when it was uploaded, postage. A fact counts when the answer holds its value.
- **Reviews**: member 3182975846 (that seller, 315 reviews), the first answer, 20 reviews asked for where the API
  takes a number (the default of most).
- **APIs**: each called as its own documentation says (`bench/vendors.py`, one class per API), with default settings
  unless noted there. Asynchronous APIs (Apify, Bright Data) are polled; their time runs from the request to the data.
- **Prices** (`bench/report.py`): the list price of each API's entry paid plan, read on 20 December 2026, applied to
  what each call was billed: its credits (ReefAPI states them in each answer), requests, records (Bright Data) or
  events (Apify, `results/apify_charges.json`). A failed call is counted as free. "Per 1,000" divides a call's cost
  by what it returned.
- **Raw answers** stay private (they hold Vinted members' names and words); `results/` holds only the measures.

## Results

### Search, "levis 501", the first page

| API | Items | Shared with the others' 96 | Seconds | Cost | Per 1,000 items |
|---|---|---|---|---|---|
| lobstr.io | 96 | 96 | 2.1 | $0.0020 | $0.021 |
| ReefAPI | 96 | 96 | 1.5 | $0.0030 | $0.031 |
| SellerComps | 96 | 96 | 1.9 | $0.0033 | $0.035 |
| RapidAPI (vinted-api3) | failed twice (503) | | 47.7, 7.6 | | |
| Apify (epicscrapers) | 96 | 19 | 6.5 | $0.0960 | $1.001 |
| Apify (topapi) | 96 | 14 | 4.2 | $0.0173 | $0.180 |
| Bright Data | 96 | 96 | 156.6 | $0.1440 | $1.500 |
| Scrappa | no search on vinted.co.uk | | | | |

### One item whole

| API | Facts (of 13) | Missing | Seconds | Cost |
|---|---|---|---|---|
| lobstr.io | 13 | none | 1.4 | $0.00200 |
| ReefAPI | 10 | buyer protection fee, favourites, postage | 4.0 | $0.00300 |
| SellerComps | 11 | buyer protection fee, postage | 2.4 | $0.00333 |
| RapidAPI (vinted-api3) | 11 | buyer protection fee, postage | 11.3 | $0.00269 |
| Apify (epicscrapers) | 11 | buyer protection fee, postage | 5.0 | $0.00225 |
| Apify (topapi) | 13 | none | 27.5 | $0.00018 |
| Bright Data | 10 | every photo (9), favourites, postage | 53.7 | $0.00150 |
| Scrappa | refused (400): "GB is currently unsupported" | | 0.4 | |

### A seller's reviews, the first answer

| API | Reviews | Seconds | Cost | Per 1,000 reviews |
|---|---|---|---|---|
| lobstr.io | 20 | 1.6 | $0.00200 | $0.100 |
| ReefAPI | 20 | 0.8 | $0.00150 | $0.075 |
| SellerComps | no reviews call | | | |
| RapidAPI (vinted-api3) | 20 | 1.4 | $0.00269 | $0.134 |
| Apify (epicscrapers) | 20 | 5.9 | $0.00105 | $0.052 |
| Apify (topapi) | 20 | 4.6 | $0.01818 | $0.909 |
| Bright Data | no reviews call | | | |
| Scrappa | no reviews call | | | |

## Notes from the run

- lobstr.io, ReefAPI, SellerComps and Bright Data returned the same 96 items, the first three in the same order.
  The Apify actors returned 96 other "levis 501" listings, in their own order: 19 (epicscrapers) and 14 (topapi) of
  the others' 96.
- Bright Data opens each item of a search: its 96 rows carry the description and the category, in 157 seconds.
- RapidAPI vinted-api3's search answered 503 twice, 20 minutes apart ("Vinted is temporarily unreachable"); its item
  and reviews calls answered.
- Scrappa's search takes no United Kingdom (its documentation: "currently unsupported due to increased security
  measures by Vinted"); its item call, which lists GB, answered the same refusal.
- On the item, Apify topapi billed its `item` event only (no `item-details`) for the item's whole record.
- The seller is a business: five APIs give the name its page shows (YellowDuckVintage) as the seller's login or
  username, ReefAPI its login (yellowduckvintage), lobstr.io that name in `seller.business.name` and a null login.
  vinted/items/get 1.0.2, out the same day after the test, gives that login too (yellowduckvintage), in the same call.
- Apify epicscrapers attaches the reviews to one listing of the seller (its `seller_reviews_list`): it billed that
  listing, not the reviews.
