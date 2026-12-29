# YouTube video search APIs: one operation, measured (28 December 2026)

Run by lobstr.io, which sells this data itself (`youtube/videos/search`) and is one of the APIs measured. Not an
independent benchmark: the inputs, the code and the measures of every call are here, so that anyone can check it or
run it again with their own keys.

**The operation**: a YouTube search for videos by words ("how to start a podcast"), first page of results, about 20
videos.

**Who**:

- lobstr.io: the operation measured, called through its public API like the others.
- YouTube Data API v3 (`search.list`), the official API: the reference.
- Apify, `streamers/youtube-scraper`: Apify's YouTube Actor with the most users (233,849, 20,170 in the last 30 days).
- SerpApi and SearchApi: search APIs that sell a YouTube search by the call, both in our YouTube test of 8
  December 2026.
- Supadata and TranscriptAPI: two YouTube APIs, transcripts first, that also sell a YouTube search by the page, with
  the videos as JSON records.

Left out: ScrapeCreators (no credit left on our account, not bought), Bright Data (a proxy network), and APIs that
only return transcripts or HTML.

**What**: 10 searches (`inputs.json`: what a marketer or a researcher looks for, in US English, from "email marketing
tips" to "small business bookkeeping"), the same 10 for every API, one attempt per call, on 28 December 2026, from one
computer; lobstr.io's 10 calls and its depth ran again on 29 December 2026 (11:55 to 11:59 UTC), with its search's
version of that day, 1.2.0, the other APIs' calls are those of 28 December. The APIs run side by side, each through the searches one at a time in the same drawn order, so that every
API meets a search at about the same moment.

**How the run went**: every API answered the 10 searches. Apify's first 4 ran with the others (16:11 to 16:16 UTC);
our free Apify credit ran out on the 5th, and its last 6 searches ran on a second account, 30 minutes later (16:43 to
16:51 UTC). Apify's depth was not measured: our free Apify credit ran out.

## What is measured

- **Availability**: calls that returned at least one video. A call refused for our own account (no credits left) is
  left out, not counted against the API.
- **Videos**: the search's video results, where each API puts them (its main list), distinct by id. SerpApi,
  SearchApi and lobstr.io also return the page's Shorts shelves (about 24 shorts a call), counted apart; ads, channels and
  playlists are left apart. The YouTube Data API is asked for 20 videos (`maxResults`, its default is 5), the size of
  a page on youtube.com.
- **Speed**: the time of each call, its median (p50) and its 95th percentile (p95). Apify, asynchronous, is called in
  its synchronous mode; each of its records holds the whole video (likes, number of comments, channel subscribers).
- **Price on the best plan**: the list price of one call on each API's best public plan, the lowest unit price one
  can buy without a quote (billed monthly where a plan offers both), read on 28 December 2026 (plans and sources in
  `results/summary.md`), over the videos it returned: dollars per 1,000 videos. Apify is priced by the video. The
  YouTube Data API has no paid plan: a free quota of 10,000 units a day, a search costing 100 units, and more quota
  through Google's audit, free.
- **Depth**: 3 searches ("how to start a podcast", "email marketing tips", "home workout for beginners") paged until
  the API stops or 10 pages, the same day: the distinct videos reached and the calls it took, their mean over the 3
  (`../engine/depth.py`, `results/depth.json`). Every API but TranscriptAPI was still giving pages at the 10th;
  TranscriptAPI answered 408 "Request failed, please retry" at its 5th and 6th page in 2 of the 3 searches.

**Not measured here**: success under load, rate limits, freshness over time, the fields of the videos.
Each API is called as its documentation says, with default settings (`../engine/vendors/`, one module per API, a
class per operation, with the docs it follows; `spec.py`: the APIs measured and their prices).

## Results

[`results/summary.md`](results/summary.md), [`results/measures.json`](results/measures.json), and one line per call in
[`results/calls.ndjson`](results/calls.ndjson) (API, search, time, status, seconds, videos). Raw answers stay private.

## Run it again

From the root of the repo, with the shared engine (`engine/README.md`):

```sh
cp youtube-videos-search/.env.example youtube-videos-search/.env      # one key per API
python3 -m engine run youtube-videos-search      # the 10 searches; a number runs the first ones of the drawn order
python3 -m engine depth youtube-videos-search    # the 3 depth searches of inputs.json, every API side by side
python3 -m engine report youtube-videos-search   # results/, from the raw answers
```
