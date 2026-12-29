# Amazon product search APIs: one operation, measured (28 December 2026)

Run by lobstr.io, which sells this data itself (`amazon/products/search`) and is one of the APIs measured. Not an
independent benchmark: the inputs, the code and the measures of every call are here, so that anyone can check it or
run it again with their own keys.

**The operation**: an Amazon search, words as one types them in amazon.com's search box ("air fryer"), the first page
of results, Amazon's default order. Amazon lists 16 results on that page for some searches and 48, in a grid, for
others, with ads between them.

**Who**: lobstr.io and six APIs that sell this search as product records (JSON fields, not a page's HTML):

- Apify, `junglee/amazon-crawler` ("Amazon Product Scraper"): the most used Amazon Actor of Apify Store (39,366 users
  on 28 December 2026).
- Rainforest API (Traject Data): an API made for Amazon alone.
- SerpApi (`engine=amazon`): a search results API that sells Amazon's search as one of its engines.
- ScraperAPI: its structured Amazon search endpoint (`/structured/amazon/search`).
- HasData: its Amazon Search API, sold by the call.
- Real-Time Amazon Data, by OpenWeb Ninja on RapidAPI: an Amazon API sold by the request.

Amazon's own Creators API is not in the test: it opens only to Amazon Associates with at least 10 qualifying sales in the past 30 days. Bright
Data and Oxylabs are left out (proxy networks first), Scrapingdog too (no credits left on our accounts that day), and
SearchApi (its only account with searches left was used by another run that day). The article benchmark
([`../amazon`](../amazon)) keeps adapters for those and a few more.

**What**: 10 searches (`inputs.json`: an air fryer, an iPhone case, Lego sets, running shoes, dog food, a yoga mat,
vitamin D3, wireless earbuds, an office chair, an electric toothbrush), on amazon.com, the same 10 for every API, one
attempt per call, on 28 December 2026 between 16:15 and 16:18 UTC, from one computer. The APIs run side by side, each
through the searches one at a time in the same drawn order, so that every API meets a search at about the same
moment. lobstr.io's 10 calls and its depth ran again on 29 December 2026 (11:50 to 11:54 UTC), with its search's
version of that day, 2.0.3; the other APIs' calls are those of 28 December.

**How the run went**: the 7 APIs answered the 10 searches. Apify's first account ran out of free credit after 8: its
last 2 searches (office chair, dog food) ran at 16:51 UTC, about 35 minutes after the other APIs' calls, on a second
account. Apify's depth was not measured: our free Apify credit ran out.

## What is measured

- **Availability**: calls that returned at least one product. A call refused for our own account (no credits left)
  is left out, not counted against the API.
- **Products**: every distinct product (ASIN) a first page lists, a result or an ad (a result marked Sponsored, a
  brand's carousel, a video's products), read where each API puts them (`records` in `../engine/vendors/`). Real-Time
  Amazon Data and Apify return Amazon's results without the ads; lobstr.io, Rainforest API and HasData return the ads
  too, SerpApi some of them. On the 7 searches where Amazon shows 48 results, every API returns them.
  `results/summary.md` gives the results alone too.
- **Speed**: the time of each call, its median (p50) and its 95th percentile (p95; with 10 calls, the slowest).
  Apify, asynchronous, is called in its synchronous mode (`run-sync-get-dataset-items`).
- **Price**: the list price of one call on each API's best public plan, the lowest unit price one can buy without a
  quote (billed monthly where a plan offers both), read on 28 December 2026 (plans and sources in
  `results/summary.md`), over the products a first page returned: dollars per 1,000 products. Apify charges per
  result: its price per result, times 1,000.
- **Depth**: 3 searches ("wireless earbuds", "air fryer", "dog food") paged until the API stops (no product, no next
  page, a page with nothing new) or 10 pages, the same day: the distinct products reached and the calls it took, the
  mean over the 3 (`../engine/depth.py`, `results/depth.json`). Amazon gave "dog food" 7 pages: every API stopped
  there (two of them after an 8th call that brought nothing). Apify: not measured, our free Apify credit ran out.

**Not measured here**: success under load, rate limits, freshness over time, the fields of each product, relevance.
Each API is called as its documentation says, with default settings (`../engine/vendors/`, one module per API, a
class per operation, with the docs it follows; `spec.py`: the APIs measured and their prices).

## Results

[`results/summary.md`](results/summary.md), [`results/measures.json`](results/measures.json), and one line per call in
[`results/calls.ndjson`](results/calls.ndjson) (API, search, time, status, seconds, products, results). Raw answers
stay private.

## Run it again

From the root of the repo, with the shared engine (`engine/README.md`):

```sh
cp amazon-products-search/.env.example amazon-products-search/.env      # one key per API
python3 -m engine balances amazon-products-search before
python3 -m engine run amazon-products-search      # the 10 searches; a number runs the first ones of the drawn order
python3 -m engine depth amazon-products-search    # the 3 depth searches of inputs.json, every API side by side
python3 -m engine report amazon-products-search   # results/, from the raw answers
```
