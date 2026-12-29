# The engine of "one operation, measured"

One engine for every test of one operation (`google-maps-places-search/`, `youtube-videos-search/`...): it calls the
APIs, times them, keeps their answers, pages them for the depth and writes the measures. An operation's folder holds
only what is its own.

```
engine/
  http.py        keys from .env, one timed call, a call refused for our own account (void), the dry mode
  spec.py        an operation's spec: API(...) for each API measured, the defaults it can change
  run.py         the searches of inputs.json, a first page each
  depth.py       the depth searches, paged until the API stops (results/depth.json: summary())
  report.py      results/measures.json, calls.ndjson, depth.json, summary.md
  summary.py     results/summary.md, its default and its blocks
  balances.py    what each account has left, before and after a run
  read.py        helpers the adapters of one site share (an ASIN or an eBay item number read from a link)
  vendors/       one module per API, a class per operation it serves: serpapi.py, apify.py, lobstr.py...
<op>/
  README.md      the method and what the run met, for a reader
  inputs.json    the searches (`searches`) and the ids of the depth searches (`depth`)
  spec.py        its unit, its APIs with their plan and price source, what it reads its own way
  results/       measures.json (the file the operation's page on lobstr.io reads), summary.md, depth.json, calls.ndjson
  .env.example   the names of its keys
  raw/, .env     its raw answers and its keys: never committed (raw answers hold people's names)
```

Every command runs from the root of the repo:

```sh
python3 -m engine balances <op> before
python3 -m engine run <op>                 # every search on every API; a number runs the first ones of the drawn order
python3 -m engine depth <op>               # the depth searches, every API side by side
python3 -m engine balances <op> after
python3 -m engine report <op>              # results/ from raw/
```

`--dry` (run, depth, balances) sends nothing and reads no key: it prints each request it would send, one JSON line
each, keys shown by their name (`<SERPAPI_API_KEY>`). `report <op> --check` writes nothing and says, file by file,
whether results/ would change: run it after any change to the engine.

Keys: the operation's `.env`, then `.env` at the root of the repo for any key the operation's lacks. An adapter asks
for a key by its usual name (`SERPAPI_API_KEY`); a spec sends it to another account with `KEYS` (and `DEPTH_KEYS` for
the depth): `KEYS = {"SERPAPI_API_KEY": "SERPAPI_API_KEY_2"}`.

## Add an operation

1. A folder named after the operation, `<source>-<resource>-<verb>` (`tripadvisor-reviews-list`), with
   `inputs.json`:

   ```json
   {"date": "2027-01-04", "operation": "tripadvisor/reviews/list", "site": "tripadvisor.com",
    "searches": [{"id": "eiffel-tower", "query": "..."}, ...],
    "depth": ["eiffel-tower", "...", "..."]}
   ```

   10 searches, 3 of them for the depth. `date` is the day of the run and the seed of the searches' drawn order.

2. For each API, in `engine/vendors/<vendor>.py`, a class named after the operation (`tripadvisor_reviews_list`), as
   the API's documentation says, its default settings unless noted:
   - `search(s)`: the first page of a search `s` (an item of inputs.json), the raw answer of one call
     (`engine.http.call`);
   - `page(s, n, prev)`: page `n` from 1, for the depth; `None` when `prev`, the answer before, has no page after
     it. An API that takes no page (an Apify Actor) has `depth(s, left)` instead: the depth in one run, with what is
     left of its budget (`engine/vendors/apify.py`);
   - `records(json)`: the records of an answer where the API puts them, each a dict with its `id` (more fields where
     the operation's report reads them). A failed call is not read.

   An API not served yet gets a new module, with its `KEY` and, if it has an account route, `balance()`. lobstr.io's
   class is two lines: `lobstr.run(source, operation, options)` for the first page, `lobstr.following(prev)` for the
   next (its `next`, sent as it is).

3. `spec.py`:

   ```python
   from engine.spec import API
   from engine.vendors import apify, lobstr, serpapi

   UNIT = "reviews"
   APIS = {
       "lobstr": API(lobstr.tripadvisor_reviews_list, "Team $500 a month for 1,000,000 credits, 1 credit a call",
                     "https://www.lobstr.io/pricing", call=0.0005, name="lobstr.io"),
       "serpapi": API(serpapi.tripadvisor_reviews_list, "...", "https://serpapi.com/pricing", call=106050 / 54_000_000,
                      name="SerpApi"),
       "apify": API(apify.tripadvisor_reviews_list, "...", "https://apify.com/...", record=0.002, run=0.02,
                    name="Apify (author/actor)", depth_budget=(3.00, 1.20)),
   }
   ```

   A price is the best public plan's, read on its pricing page: `call` dollars a call, or `record` dollars a record
   and `run` dollars a call. The rest has defaults (`engine/spec.py`, DEFAULTS): records a call over the calls that
   returned some, p50 the median, 10 pages of depth, the default summary. `notes(res, ctx)` adds lines under the
   summary's table (`ebay-listings-search/spec.py`); `call_fields(api, answer, records)` adds fields to each line of
   calls.ndjson (`youtube-videos-search/spec.py`).

4. `.env.example` (the key names), `.env` (the keys), then
   `python3 -m engine run <op> 1 --dry` and `python3 -m engine depth <op> --dry` to read the requests before any is
   sent; then the commands above.

5. The operation's `README.md` (the method and what the run met: copy one of the five), a line in the repo's README,
   and `results/measures.json` to the site (`front-benchmark/src/site/benchmarks/runs/<op>.json`).

## Measure one API again

As lobstr.io's column of youtube-videos-search and amazon-products-search on 29 December 2026, after a new version of
its operation: its answers of the run are set aside (kept, never deleted), the API asked again, the others' answers
read as they are.

```sh
op=youtube-videos-search; day=2026-12-28
mv $op/raw/lobstr/search $op/raw/lobstr/search-$day
mkdir -p $op/raw/depth-$day && mv $op/raw/depth/lobstr-*.json $op/raw/depth-$day/   # and raw/depth/lobstr/, if there
python3 -m engine run $op 10 lobstr        # its searches, in the run's drawn order
python3 -m engine depth $op lobstr
python3 -m engine report $op
```

measures.json keeps the run's date (`ran`); the site's copy says when the column was measured again (`lobstr_ran`),
and so does the operation's README.

## The first five

google-maps-places-search (27 December 2026) and the four of 28 December were written before the engine; their specs
set what their files need to stay as they were: P50 "rank" (amazon, ebay), measures.json without a final newline
(google maps, amazon, zillow), the fields of their depth.json (DEPTH_JSON), and three summaries of their own (google
maps, amazon, zillow). google-maps-places-search also keeps its own measures (where the places are, their fields,
against Google's API) and its first schema of measures.json, which the site reads as it is. The engine's report gives
their results/ byte for byte from their raw answers (`report <op> --check`).
