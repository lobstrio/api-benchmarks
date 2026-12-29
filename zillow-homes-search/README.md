# Zillow home search APIs: one operation, measured (28 December 2026)

Run by lobstr.io, which sells this data itself (`zillow/homes/search`) and is one of the APIs measured. Not an
independent benchmark: the inputs, the code and the measures of every call are here, so that anyone can check it or
run it again with their own keys.

**The operation**: a Zillow search for the homes for sale in a US place ("Houston, TX", "78704"), first page of
results.

**Who**: lobstr.io, Apify's most used Zillow search Actor (maxcopell/zillow-scraper, 9,001 users of Apify Store on
28 December 2026), and three APIs that sell this search as structured homes (JSON records, not HTML), each reached by
our Zillow test of 7 December 2026: RealtyAPI, OpenWeb Ninja and HasData, which take the place as it is typed (Apify
takes Zillow's search page for the place, `search_url` in `../engine/vendors/apify.py`). Zillow has no official API
for it: its MLS Listings and Public Records APIs are "currently invite only", its Zestimates API is for businesses with
a commercial use, and none searches homes by place (zillowgroup.com/developers). Left out on the day: ZillAPI, whose
free account had 12 credits left when a search costs 1 a home; its adapter stays in `../engine/vendors/zillapi.py`,
its price in `spec.py`.

**What**: 10 searches (`inputs.json`: homes for sale in 10 US places, from Houston, TX to the ZIP code 05401 in
Burlington, VT), the same 10 for every API, first page only, default settings, one attempt per call, on 28 December
2026, from one computer. The APIs run side by side, each through the searches one at a time in the same drawn
order, so that every API meets a search at about the same moment.

**How the run went**: the five APIs answered the 10 searches, each with homes in and around the place asked. Apify's
10 searches ran from 16:42 to 16:44 UTC, about 24 minutes after the other APIs' (16:18 to 16:19 UTC), on a second
account: the free credit of our first ones was used up. A first page is 41 homes at lobstr.io, OpenWeb Ninja, HasData
and Apify (asked for 41, `resultsLimit`), as on Zillow's website, and 200 at RealtyAPI (71 for 05401, the whole
search). HasData orders a search by the newest listings when no order is given (its default): its first pages share 0
to 27 of their 41 homes with the others'. OpenWeb Ninja's default is the homes for sale by an agent.

## What is measured

- **Availability**: calls that returned at least one home. A call refused for our own account (no credits left) is
  left out, not counted against the API.
- **Speed**: the time of each call, its median (p50) and its 95th percentile (p95). Apify, asynchronous, is called in
  its synchronous mode (`run-sync-get-dataset-items`).
- **Price**: the list price of one call on each API's best public plan, the lowest unit price one can buy without a
  quote (billed monthly where a plan offers both), read on 28 December 2026 (plans and sources in
  `results/summary.md`), over the homes it returned: dollars per 1,000 homes.
- **Depth**: three of the searches (Houston, TX; Boise, ID; 78704), each paged until the API stops or 10 pages,
  whichever comes first: the distinct homes it reached and the calls it took, the mean of the three
  (`../engine/depth.py`, `results/depth.json`). At 41 homes a page, 10 pages are 410 homes; RealtyAPI's pages of 200
  reach 1,000 (its cap for a search) in Houston. Apify has no pages: one run reads a search up to its `resultsLimit`,
  set at 410 to match the others' 10 pages; in 78704 it read the whole search (240 homes). In Boise, RealtyAPI's 737
  homes count 44 pre-foreclosures beside the 697 homes for sale the others' searches count. OpenWeb Ninja never says a
  search is over: in 78704 its pages 7 to 10 gave back homes already returned (238 distinct homes in 402).

**Not measured here**: the fields of the homes, success under load, rate limits, freshness over time.
Each API is called as its documentation says, with default settings (`../engine/vendors/`, one module per API, a
class per operation, with the docs it follows; `spec.py`: the APIs measured and their prices).

## Results

[`results/summary.md`](results/summary.md), [`results/measures.json`](results/measures.json), and one line per call in
[`results/calls.ndjson`](results/calls.ndjson) (API, search, time, status, seconds, homes). Raw answers stay private.

## Run it again

From the root of the repo, with the shared engine (`engine/README.md`):

```sh
cp zillow-homes-search/.env.example zillow-homes-search/.env      # one key per API
python3 zillow-homes-search/places.py   # inputs.json: the 10 places (Apify's search URLs need Zillow's id for each)
python3 -m engine run zillow-homes-search      # the 10 searches; a number runs the first ones of the drawn order
python3 -m engine depth zillow-homes-search    # the 3 depth searches of inputs.json, every API side by side
python3 -m engine report zillow-homes-search   # results/, from the raw answers
```
