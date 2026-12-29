# Google Maps place search APIs: one operation, measured (27 December 2026)

Run by lobstr.io, which sells this data itself (`google_maps/places/search`) and is one of the APIs measured. Not an
independent benchmark: the inputs, the code and the measures of every call are here, so that anyone can check it or
run it again with their own keys.

**The operation**: a Google Maps search, a kind of place around a point ("dentist" around downtown Denver), first page
of results, about 20 places.

**Who**: lobstr.io, the two names that lead the market for this operation (Google, US, monthly searches on 27
December 2026: Apify 40,500, SerpApi 14,800), three APIs that sell this search by the call (Serper 2,900, SearchApi
1,000, HasData 210), and Google Places API (New), the official API, as the reference. `spec.py` keeps adapters for
other APIs, left out of the tables (OTHERS).

**What**: 100 searches (`inputs.json`: 10 kinds of place in 10 US cities, from New York to Boise, each at the city
centre, zoom 14), the same 100 for every API, one attempt per call, on 27 December 2026, from one computer. The
APIs run side by side, each through the searches one at a time in the same drawn order, so that every API meets a
search at about the same moment.

**How the run went**: lobstr.io, SerpApi, Serper, HasData and Google answered the 100 searches. SearchApi answered
80: its last 20 were refused for our own account (searches used up), and left out. Apify answered 97: its last 3 were
refused for our own accounts (free credit used up), and left out. Apify's last 70 searches ran 20 to 40 minutes after
the other APIs', on a second account.

## What is measured

- **Availability**: calls that returned at least one place. A call refused for our own account (no credits left) is
  left out, not counted against the API.
- **Speed**: the time of each call, its median (p50) and its 95th percentile (p95). Apify, asynchronous, is
  called in its synchronous mode.
- **Price**: the list price of one call on each API's best public plan, the lowest unit price one can buy without
  a quote (billed monthly where a plan offers both; for Google, its lowest volume tier), read on 28 December 2026
  (plans and sources in `results/summary.md`), over the places it returned: dollars per 1,000 places.
- **Where the places are**: distance of each place to the point asked, and the share of places also found by at least
  2 other APIs for the same search (a place no one else lists is either a find or a miss).
- **Fields**: the share of places with a name, categories, an address, coordinates, a phone, a website, a rating with
  its review count, opening hours. It depends on which places an API returns as much as on its data: Apify, which
  searches within a radius, returns more places that have no review and no website (130 places without a rating, none
  of which has a review on the other APIs either).
- **Against Google**: for the places Google's own API also returned, whether the phone, the website's domain, the
  rating and the review count agree with Google's values.
- **Depth**: one search ("dentist" in New York, Houston and Boise) paged until the API stops, the same day: the
  distinct places it reached and the calls it took (`../engine/depth.py`, `results/depth.json`). Apify takes one search
  URL and reads its list (its docs cap a URL at 300 places); Google's API stops at 60.

**Not measured here**: success under load, rate limits, freshness over time.
Each API is called as its documentation says, with default settings (`../engine/vendors/`, one module per API, a
class per operation, with the docs it follows; `spec.py`: the APIs measured and their prices).

## Results

[`results/summary.md`](results/summary.md), [`results/measures.json`](results/measures.json), and one line per call in
[`results/calls.ndjson`](results/calls.ndjson) (API, search, time, status, seconds, places). Raw answers stay private.

## Run it again

From the root of the repo, with the shared engine (`engine/README.md`):

```sh
cp google-maps-places-search/.env.example google-maps-places-search/.env      # one key per API
python3 -m engine run google-maps-places-search      # the 100 searches; a number runs the first ones of the drawn order
python3 -m engine depth google-maps-places-search    # "dentist" in 3 cities (inputs.json, depth), paged
python3 -m engine report google-maps-places-search   # results/, from the raw answers
```
