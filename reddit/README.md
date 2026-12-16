# Reddit APIs compared: a quick test (16 December 2026)

Run by lobstr.io, which sells Reddit data itself. This is not an independent benchmark: it is a small, open test,
so that anyone can check it or run it again with their own keys.

**Who**: 10 APIs that read Reddit: lobstr.io, Apify (two actors: `trudax/reddit-scraper-lite`, the most used Reddit
actor still listed, and `automation-lab/reddit-scraper`, the most started over the last 30 days), Bright Data,
ScrapeCreators, SociaVault, SearchApi, CaptAPI, redditapis.com, apidirect.io and RapidAPI's "Reddit" by SteadyAPI.com
(reddit3; the most subscribed Reddit API there, reddit34, has no free plan). lobstr.io was called through its public
API like the others. Reddit's own Data API was not: it has taken no new access request since 31 October 2026.

**What it is**: the same three jobs asked of each API, one attempt per call, on 16 December 2026, from one computer.
One search and one post do not rank anyone: read the tables as what each API returned that day, not as a score.

**What it is not**: a measure of success rates, of relevance or of speed under load.

## Method

- **Search** (`inputs.json`): "gta 6", Reddit's default order (relevance), 3 pages in a row, each from the cursor of
  the page before. The Apify actors and Bright Data take a number of posts, not pages: they were asked for 25.
- **Comments**: every comment of r/redditdev's post 1vgbm9c (Reddit's announcement of 5 August 2026 on its public
  Data API: 253 on its counter, 249 in its comment list). Every cursor an API gives is followed, the post's next
  comments and a thread's folded replies alike, until none is left or 80 calls. apidirect.io reads its pages of
  comments in one call (`pages`), redditapis.com reads a thread's rest in one more call (`/expanded`), the Apify
  actors and Bright Data in one run asked for up to 1,000 comments.
- **Newest posts**: r/webscraping sorted new, pages until 25 posts came.
- **APIs**: each called as its own documentation says (`bench/vendors.py`, one class per API), with default settings
  unless noted there. Asynchronous APIs (Apify, Bright Data) are polled; their time runs from the request to the data.
  reddit3's calls are spaced by 1.2 seconds (its free plan allows one a second).
- **Counting** (`bench/parse.py`): the Reddit ids of the posts or comments in each answer, at any depth, each once.
- **Prices** (`bench/report.py`): the list price of each API's entry paid plan, read on 16 December 2026, applied to
  the calls that answered (a failed call is counted as free). "Per 1,000" divides a job's cost by what it returned.
- **Raw answers** stay private (they hold Reddit users' names and words); `results/` holds only the measures.

## Results

### Search, "gta 6", 3 pages

| API | Posts | Calls | Seconds | Cost | Per 1,000 |
|---|---|---|---|---|---|
| RapidAPI (reddit3) | 75 | 3 | 9.4 | $0.0045 | $0.060 |
| ScrapeCreators | 75 | 3 | 5.2 | $0.0056 | $0.075 |
| lobstr.io | 75 | 3 | 8.7 | $0.0060 | $0.080 |
| SociaVault | 75 | 3 | 3.6 | $0.0145 | $0.193 |
| apidirect.io | 59 | 3 | 7.9 | $0.0090 | $0.153 |
| redditapis.com | 52 | 3 | 29.7 | $0.0045 | $0.087 |
| CaptAPI | 51 | 3 | 47.7 | $0.0270 | $0.529 |
| Apify (automation-lab, Reddit Scraper) | 25 | 1 | 11.0 | $0.0280 | $1.120 |
| Bright Data | 21 | 1 | 190.0 | $0.0315 | $1.500 |
| SearchApi | 18 | 3 | 10.1 | $0.0120 | $0.667 |
| Apify (trudax, Reddit Scraper Lite) | 13 | 1 | 566.3 | $0.0352 | $2.707 |

### Every comment of the post

| API | Comments | Calls | Seconds | Cost | Per 1,000 |
|---|---|---|---|---|---|
| apidirect.io | 249 | 1 | 2.9 | $0.0150 | $0.060 |
| lobstr.io | 249 | 11 | 22.0 | $0.0220 | $0.088 |
| ScrapeCreators | 224 | 80 | 307.3 | $0.1504 | $0.671 |
| SociaVault | 224 | 80 | 266.7 | $0.3867 | $1.726 |
| SearchApi | 180 | 26 | 39.5 | $0.1040 | $0.578 |
| Bright Data | 114 | 1 | 42.2 | $0.1710 | $1.500 |
| redditapis.com | 100 | 2 | 26.5 | $0.0215 | $0.215 |
| RapidAPI (reddit3) | 25 | 1 | 1.0 | $0.0015 | $0.060 |
| CaptAPI | 25 | 2 (502: 1) | 15.5 | $0.0090 | $0.360 |
| Apify (automation-lab, Reddit Scraper) | 25 | 1 | 18.4 | $0.0203 | $0.810 |
| Apify (trudax, Reddit Scraper Lite) | 25 | 1 | 50.4 | $0.0398 | $1.591 |

### r/webscraping's newest posts

| API | Posts | Calls | Seconds | Cost | Per 1,000 |
|---|---|---|---|---|---|
| ScrapeCreators | 48 | 2 | 13.3 | $0.0038 | $0.078 |
| SearchApi | 48 | 2 | 4.7 | $0.0080 | $0.167 |
| lobstr.io | 30 | 2 | 3.1 | $0.0040 | $0.133 |
| RapidAPI (reddit3) | 27 | 1 | 0.6 | $0.0015 | $0.055 |
| redditapis.com | 25 | 1 | 4.3 | $0.0015 | $0.060 |
| apidirect.io | 25 | 1 | 3.4 | $0.0030 | $0.120 |
| CaptAPI | 25 | 1 | 9.0 | $0.0090 | $0.360 |
| Apify (automation-lab, Reddit Scraper) | 25 | 1 | 8.0 | $0.0280 | $1.120 |
| Apify (trudax, Reddit Scraper Lite) | 25 | 1 | 123.5 | $0.0382 | $1.530 |
| Bright Data | 24 | 1 | 169.0 | $0.0360 | $1.500 |
| SociaVault | 0 | 1 | 7.7 | $0.0048 | n/a |

## Notes from the run

- lobstr.io's reddit/comments/list 1.2.0, live the same evening, gives up to 200 comments a page: the post's 249 in
  11 calls. Before it (1.1.0, 8 comments a page), the same job took 48 calls for 247 of them.
- ScrapeCreators and SociaVault take the same parameters and gave the same comments; both still had cursors after
  80 calls (224 comments, then 1 to 3 a call, a thread's folded replies).
- CaptAPI returned 25 comments with `limit=500` (its maximum) and `hasMore`; its next page answered 502
  ("UPSTREAM_UNAVAILABLE") twice that day.
- redditapis.com's first answer says `listing_status: truncated`; its `/expanded` call added 2 comments.
- Apify automation-lab: "Extracted 25 available distinct comments (output cap 1000, depth limit 10); public tree
  coverage is unverified" (its own warning). Apify trudax, asked for 25 posts with comments skipped, returned 13
  posts and comments of them, in 566 seconds; a first try through Apify's synchronous endpoint stopped at its 300
  seconds.
- Bright Data's keyword discovery returned nothing on a first try (30 seconds), 21 posts on the run above.
- SociaVault's newest-posts call answered an empty page (billed 1 credit); a call the same afternoon gave 24 posts.
- SearchApi's search pages hold 7 posts, some repeated across pages (18 distinct in 3).
- Every API that returned r/webscraping's newest posts had the newest one; Apify trudax had 13 of the 25 newest.
