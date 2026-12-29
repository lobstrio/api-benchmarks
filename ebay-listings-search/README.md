# eBay listing search APIs: one operation, measured (28 December 2026)

Run by lobstr.io, which sells this data itself (`ebay/listings/search`) and is one of the APIs measured. Not an
independent benchmark: the inputs, the code and the measures of every call are here, so that anyone can check it or
run it again with their own keys.

**The operation**: a keyword search on ebay.com ("morgan silver dollar"), live listings, the first page of results,
each API's default settings: eBay's page of 60 listings on the other APIs, up to 200 on lobstr.io, sponsored cards
included where an API returns them.

**Who**: lobstr.io and the APIs that sell this search as listing records:
- SerpApi and SearchApi, which sell eBay's search by the call (engines `ebay` and `ebay_search`);
- ScraperAPI, for its structured eBay Search endpoint (JSON records, not the page);
- ReefAPI, the most subscribed eBay API on RapidAPI, called on its own host with its own key;
- Apify's `memo23/ebay-search-scraper-ppe`, the most used Apify eBay Actor that searches live listings (414 users in the
  30 days to 28 December 2026; `caffein.dev/ebay-sold-listings`, ahead, reads sold listings only).

eBay's own Browse API, which lists live listings, was not called: its production use "is intended for eBay partners
only" (eBay's documentation). Scrapingdog's eBay API was left out: our account had no credits left (403, "Account Limit
reached"), and buying is out of this test's rules. Bright Data and Oxylabs are left out of this series. The adapters
are in `../engine/vendors/`, from the article test of 23 December 2026 (`api-benchmarks/ebay`).

**What**: 10 searches (`inputs.json`: a collectible card, a used phone, a car part, a coin, sneakers, a console, a film
camera, a power tool, vintage jeans, a LEGO set), the same 10 for every API, one attempt per call, on 28 December 2026
between 16:14 and 16:20 UTC, from one computer. The APIs run side by side, each through the searches one at a time in
the same drawn order, so that every API meets a search at about the same moment. eBay's lists move from one hour to
the next: read the measures as what each API returned at that time.

**How the run went**: lobstr.io, SerpApi, SearchApi, ReefAPI and Apify answered the 10 searches. ScraperAPI answered
5: the other 5 failed after 56 seconds (500, "Request failed. You will not be charged for this request", suggesting
its `premium` or `ultra_premium` options, not tried: not its default). No call was refused for our own account.
Apify's Actor ran with two of its settings changed: `maxItems` 60, eBay's first page (its default, 1,000, reads the
whole search), and `detailedItems` off, so that it returns the search's cards as the other APIs do (on by default, it
also opens each listing's page: 63 seconds and $0.32 a search in the article test).

## What is measured

- **Availability**: calls that returned at least one listing. A call refused for our own account (no credits left) is
  left out, not counted against the API.
- **Listings**: the distinct eBay item numbers in an answer, their mean over the calls that returned listings.
  eBay's sponsored cards count as listings (9 to 16 a page on the APIs that flag them).
  ScraperAPI's answers also hold rows that link to other searches, and some listings twice with a garbled price: each
  listing counted once (82 on average).
- **Speed**: the time of each call, failed calls included, its median (p50) and its 95th percentile (p95). Apify,
  asynchronous, is called in its synchronous mode (`run-sync-get-dataset-items`: one call, the run and its rows).
- **Price**: the list price of one call on each API's best public plan, the lowest unit price one can buy without a
  quote (billed monthly where a plan offers both), read on 28 December 2026 (plans and sources in
  `results/summary.md`), over the listings it returned: dollars per 1,000 listings. ScraperAPI's failed calls are not
  billed. lobstr.io's operation costs 1 credit a call (its contract, version 1.3.0).
- **Depth**: 3 of the searches ("pokemon charizard card", "honda civic brake pads", "canon ae-1 film camera") paged from
  the first page until the API stops (no next page, an empty page or a failed call, one attempt each) or 10 pages:
  the distinct listings reached and the calls it took, their mean over the searches whose first page answered
  (`../engine/depth.py`, `results/depth.json`). SerpApi's and SearchApi's 600 rows held 465 to 528 distinct listings
  (eBay repeats listings from page to page). lobstr.io reached 2,081 to 2,116 in 10 calls ("canon ae-1 film
  camera" ran again the same evening: its second page had failed on a network error on our side, no answer, in 0.4 s).
  SearchApi was paged on one search, "pokemon charizard card": our free searches ran out. ScraperAPI's first page
  failed on all three (500) in the run; asked again the same evening, its first page answered on two of them and its
  second page failed (500) on all three: 72 listings, the mean of the two. Apify's Actor takes no page: one run per
  search, with the run's settings (`detailedItems` off) and `maxItems` 600, eBay's 10 pages of 60, counted as one
  call. At $1.82 a run, it ran on the first two searches ($3.64 charged by its two runs; a third would have passed the
  $4.80 budget of this depth): 600 distinct listings on both, the cap (its 600 rows hold no repeat).

**Not measured here**: success under load, rate limits, freshness over time, the fields of a listing, relevance.
Each API is called as its documentation says, with default settings unless noted (`../engine/vendors/`,
one module per API, a class per operation, with the docs it follows; `spec.py`: the APIs measured and their prices).

## Results

[`results/summary.md`](results/summary.md), [`results/measures.json`](results/measures.json), and one line per call in
[`results/calls.ndjson`](results/calls.ndjson) (API, search, time, status, seconds, listings). Raw answers stay private.

## Run it again

From the root of the repo, with the shared engine (`engine/README.md`):

```sh
cp ebay-listings-search/.env.example ebay-listings-search/.env      # one key per API
python3 -m engine balances ebay-listings-search before
python3 -m engine run ebay-listings-search      # the 10 searches; a number runs the first ones of the drawn order
python3 -m engine depth ebay-listings-search    # the 3 depth searches of inputs.json, every API side by side
python3 -m engine report ebay-listings-search   # results/, from the raw answers
```
