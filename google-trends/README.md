# Google Trends APIs compared: a quick test (30 December 2026)

Run by lobstr.io, which sells Google Trends data itself. This is not an independent benchmark: it is a small, open
test, so that anyone can check it or run it again with their own keys.

**Who**: 6 APIs that sell Google Trends data by the call: lobstr.io, SerpApi, Apify (`apify/google-trends-scraper`,
the most used Google Trends actor), DataForSEO (its Google Trends API, not DataForSEO Trends, its own index), Bright
Data (SERP API on Google Trends) and HasData. lobstr.io was called through its public API like the others.

**Google's own API was not called**: on 30 December 2026 it is still an alpha open to selected testers, by
application (a Gmail account and a Google Cloud project), with no published price, quota or date; its reference docs
answer 404 to anyone not invited (https://developers.google.com/search/apis/trends, read on 30 December 2026).

**What it is**: four jobs asked of each API, one attempt per call (a second only when the first failed, never a
third), with each API's default settings, from one computer, on 30 December 2026 between 13:54 and 13:58 UTC, one
call at a time. Then each API's numbers are laid next to Google's own for the same choices.

**What it is not**: a measure of success rates at scale, of speed under load, or of how often each API is right.
Google Trends values come from a sample of searches: the same request can get other numbers an hour later.

## Method

- **Jobs** (`inputs.json`), each as Google Trends' Explore page asks it:
  1. interest over time: "coffee" and "tea" compared, United States, past 12 months, web search;
  2. interest by region: "coffee", United States, past 12 months, by state;
  3. related queries: "coffee", United States, past 12 months, top and rising;
  4. trending now: United States, past 24 hours.
- **APIs**: each called as its own documentation says (`bench/vendors.py`, one class per API). A job an API does not
  offer is marked "not offered" and not attempted: Apify, DataForSEO and HasData have no Trending Now; Bright Data's
  docs give no related queries. lobstr.io offers job 4 today (`google_trends/trends/list`); its jobs 1 to 3 come with
  its Explore operations (`google_trends/timelines/get`, `regions/list`, `queries/list`), not in its catalog on 30
  December: "pending" below, written in `bench/vendors.py`, called once they are live. Apify runs asynchronously: its
  time runs from the request to the data, polling included.
- **Counting** (`bench/parse.py`, `bench/report.py`): the same fields for every API, as each names them. Job 1: date,
  a value per term, the partial flag of the last point. Job 2: region code, name, value. Job 3: query, value, top or
  rising, link. Job 4: title, volume, increase, started, related queries, news. A field counts as given when one
  record holds a value; a field given only as a link to another call does not count.
- **Prices**: each API's best public plan (the lowest unit price it sells without a quote, paid monthly), read on its
  pricing page on 30 December 2026, for one call of each job. What each call was billed is in `results/calls.jsonl`
  (`billed`), and Apify's events, counted after each run, in `results/apify_charges.json`.
- **Google's own numbers**: the classic Explore page (https://trends.google.com/trends/explore?q=coffee,tea&geo=US&date=today%2012-m)
  answers signed out and has a CSV button on each chart. `bench/google_page.py` loads it once in a headless Chrome
  with a fresh, empty profile and keeps the data its charts get; on 30 December at 13:54 UTC, Google answered that load
  with its 429 page ("We're sorry, but you have sent too many requests to us recently"), and it was not loaded again.
  The CSV files go in `google-csv/` (see its README) and `bench/report.py` compares every API with them. Meanwhile, the
  rows the same page showed signed out at 13:15 UTC the same day (5 regions, 5 rising queries, from a screenshot) are in
  `results/google_page_seen.json`.
- **Raw answers** stay private (`raw/`, not committed); `results/calls.jsonl` holds a line per call (status, seconds,
  bytes, records, billed), `results/summary.json` the numbers below, `results/spent.json` what the run spent.

## Results (each API's default settings)

<!-- tables: python3 bench/report.py readme -->
### Job 1: Interest over time

| API | Answered | Seconds | Records | Fields given (of 3) | Missing | Per 1,000 calls |
| --- | --- | --- | --- | --- | --- | --- |
| lobstr.io | pending | | | | | |
| SerpApi | yes | 0.9 | 53 | 3 | none | $1.96 |
| Apify | yes | 29.0 | 53 | 3 | none | $3.05 |
| DataForSEO | yes | 17.8 | 53 | 3 | none | $11.00 |
| Bright Data | not run | | | | | |
| HasData | yes | 3.7 | 53 | 3 | none | $0.83 |

### Job 2: Interest by region

| API | Answered | Seconds | Records | Fields given (of 3) | Missing | Per 1,000 calls |
| --- | --- | --- | --- | --- | --- | --- |
| lobstr.io | pending | | | | | |
| SerpApi | yes | 1.5 | 51 | 3 | none | $1.96 |
| Apify | yes | 31.0 | 51 | 3 | none | $3.05 |
| DataForSEO | yes | 4.6 | 51 | 3 | none | $11.00 |
| Bright Data | not run | | | | | |
| HasData | yes | 3.9 | 51 | 3 | none | $0.83 |

### Job 3: Related queries

| API | Answered | Seconds | Records | Fields given (of 4) | Missing | Per 1,000 calls |
| --- | --- | --- | --- | --- | --- | --- |
| lobstr.io | pending | | | | | |
| SerpApi | yes | 2.8 | 50 | 4 | none | $1.96 |
| Apify | yes | 28.6 | 50 | 4 | none | $3.05 |
| DataForSEO | yes | 14.4 | 50 | 3 | link | $11.00 |
| Bright Data | not offered | | | | | |
| HasData | yes | 3.9 | 50 | 4 | none | $0.83 |

### Job 4: Trending now

| API | Answered | Seconds | Records | Fields given (of 6) | Missing | Per 1,000 calls |
| --- | --- | --- | --- | --- | --- | --- |
| lobstr.io | yes | 1.8 | 422 | 5 | news | $0.50 |
| SerpApi | yes | 4.7 | 422 | 5 | news (a link to a second call) | $1.96 |
| Apify | not offered | | | | | |
| DataForSEO | not offered | | | | | |
| Bright Data | not run | | | | | |
| HasData | not offered | | | | | |
<!-- /tables -->

## Same request, other numbers

The four APIs that answered jobs 1 to 3 asked Google for the same thing within four minutes. Their numbers, laid
next to each other (`python3 bench/report.py`, "agreement"):

| Pair | Job 1, points equal (of 53) | Job 2, regions equal (of 51) | Job 3, top queries in common (of 25) | Job 3, rising queries in common (of 25) |
|---|---|---|---|---|
| SerpApi / HasData | 53 | 51 | 17 | 5 |
| SerpApi / Apify | 52 | 20 | 17 | 5 |
| Apify / HasData | 52 | 20 | 25 | 21 |
| Apify / DataForSEO | 5 | 8 | 25 | 24 |
| SerpApi / DataForSEO | 5 | 5 | 17 | 5 |
| DataForSEO / HasData | 5 | 5 | 25 | 22 |

- **Job 1**: SerpApi, HasData and Apify gave the same 53 weeks, from 28 December 2025 to the week of 27 December 2026
  (partial), with the same values, except the partial last week (coffee 71 or 72). DataForSEO gave the same weeks with
  values up to 6 points apart (mean 1.1).
- **Job 2**: every API gave Wyoming 100. SerpApi and HasData gave the same 51 values; Apify's differed by up to 12
  points (New York 47 against 35, Hawaii 50 against 48), DataForSEO's by up to 4 (New York 34).
- **Job 3, rising**: SerpApi's list opens on six "Breakout" queries unrelated to coffee ("sports scores today", "top
  songs this week", "home workout routines", "pet care tips", "gardening ideas", "learn programming") and goes on
  with others ("popular movies 2025", "flyers mascot"). Apify, DataForSEO and HasData share another list: "coffee shops
  nearby" (+3,950 % or +4,050 %), "caraway coffee maker", then "best hiking boots", "best pizza recipe", "best
  laptops", "best travel backpack", "best office chair", none of them about coffee either.
- **Job 3, top**: Apify, DataForSEO and HasData give the same 25 queries ("coffee near me" 100, then "coffee maker"
  and "coffee shop"); SerpApi has 17 of them, and "tea", "travel", "coffee news" among its others.

## Against Google's own page

**The page seen at 13:15 UTC** (`results/google_page_seen.json`: "coffee", United States, past 12 months, signed out,
the first rows a visitor sees), position by position:

| API | First 5 regions equal (Wyoming 100, Hawaii 50, New York 47, Kansas 44, California 41) | First 5 rising queries equal (top songs this week, sports scores today, home workout routines, pet care tips, learn programming, all Breakout) | Of these 5 queries, found in its rising list |
|---|---|---|---|
| SerpApi | 1 | 2 | 5 |
| Apify | 5 | 0 | 0 |
| DataForSEO | 1 | 0 | 0 |
| HasData | 1 | 0 | 0 |

Google's page showed Apify's five regions, and SerpApi's rising queries (its first two in the other order, "learn
programming" sixth after "gardening ideas"). That page is one sample, 40 minutes before the APIs were called: the
CSV files of `google-csv/` will compare every date, region and row.

**The CSV files** (`google-csv/`): to be added; `python3 bench/report.py` then prints, per API, the points, regions and
rows equal to Google's.

## Trending now

lobstr.io and SerpApi, called 5 seconds apart, gave the same 422 trends, in the same order, each with the same search
volume and increase. Neither gives the trend's news articles: SerpApi gives a token and a link to its
`google_trends_news` engine, a second search for each trend. lobstr.io gives each trend's start and end time, whether
it is active, its categories and its Explore link; SerpApi gives its start, whether it is active and its categories.

## What each API bills, at its best public plan's list price (read on 30 December 2026)

| API | Billed | Best public plan | Per 1,000 calls |
|---|---|---|---|
| lobstr.io | 1 credit a call, the whole Trending Now list in one call | Team, $500 a month for 1,000,000 credits | $0.50 |
| SerpApi | 1 search a call; cached searches (1 hour) are free | Cloud 54M, $106,050 a month for 54,000,000 searches | $1.96 |
| Apify | events: a result (one per search term) and an actor start | Business ($999 a month): $0.003 a result, $0.00005 a start | $3.05 |
| DataForSEO | a task, up to 5 terms; cost stated in each answer | pay as you go: Live $0.011 a task (as called here), Standard queue $0.0027 (up to 45 minutes) | $11.00 Live, $2.70 Standard |
| Bright Data | a successful request | Scale, $499 a month for 380,000 requests | $1.31 |
| HasData | 10 credits a request | Growth, $249 a month for 3,000,000 credits | $0.83 |

## Notes from the run

- **Apify's first call of job 1 was refused** (400): its `timeRange` takes "" for the past 12 months (its default),
  not "today 12-m". Our error; the second attempt passed "". Its runs took 29 to 31 seconds, the actor start
  included.
- **Bright Data was not run**: the lobstr.io account used for these tests has no active SERP API zone on 30 December.
  `bench/vendors.py` holds its calls: jobs 1 and 2 as its product page shows them (`brd_trends=timeseries` and
  `geo_map`, `brd_json=1`), job 4 as its docs show it (the Trending Now page, as HTML). Its docs say Explore pages
  "require a Google login, so they are not supported and return a `502` error"; its product page shows them read.
- **Partial points**: SerpApi and Apify flag only the last week (`partial_data`, `isPartial`); HasData flags every
  week (`isPartial` false or true); DataForSEO's `missing_data` is true on the last week.
- **Links of related queries**: SerpApi and HasData give the full Explore address, Apify a relative one
  (`/trends/explore?q=...`), DataForSEO none.
- **Accounts**: SerpApi, Apify and HasData ran on free plans, DataForSEO on its free $1 of trial credit; the tables
  use each best plan's price. The run spent 4 SerpApi searches, 30 HasData credits, $0.033 of DataForSEO credit,
  $0.018 of Apify credit and 1 lobstr.io credit (`results/spent.json`).
