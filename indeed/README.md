# Indeed APIs compared: a quick test (30 December 2026)

Run by lobstr.io, which sells web data itself. This is not an independent benchmark:
it is a small, open test, so that anyone can check it or run it again with their own keys.

**Who**: 6 APIs that return Indeed jobs as data: lobstr.io, SerpApi (its Indeed Jobs API), HasData (its Indeed
Listing and Indeed Job APIs), Bright Data (its Web Scraper API, on its "Indeed job listings information" and "Indeed
companies info" scrapers), and two Apify actors: `valig/indeed-jobs-scraper`, the most used Indeed actor (48,215
users), and `misceres/indeed-scraper`, second on Google for "indeed api" (34,210 users). lobstr.io is called through
its public API like the others.

**Indeed's own APIs were not called**: on 30 December 2026 Indeed has no job search API a developer can call. Its
Publisher Job Search API is gone; the partner APIs of docs.indeed.com (Job Sync, Job Update, Indeed Apply, Disposition
Sync, Candidate Sync, Employer Data, Sponsored Jobs) move an employer's own jobs, applications, outcomes and
campaigns, for approved partners; its Hiring Lab API gives indices, not listings; its MCP server (beta) searches jobs
for one signed-in job seeker inside Claude.

**What it is**: four jobs asked of each API, one attempt per call (a second only when the first failed, never a
third), with each API's default settings, from one computer, on 30 December 2026 between 15:28 and 16:30 UTC, one
call at a time; lobstr.io the next morning, 31 December 2026 between 09:58 and 09:59 UTC, once its Indeed operations
were in its catalog. No Indeed page was loaded for this test: the tables compare the APIs with each other.

**What it is not**: a measure of success rates at scale, of speed under load, or of relevance. Indeed's lists move
from one request to the next: read the tables as what each API returned at that time, not as a score.

## Method

- **Jobs** (`inputs.json`):
  1. a search, page 1: "data analyst" in "New York, NY", United States, no filter;
  2. page 2 of the same search, the way each API pages. HasData sends back its answer's `pagination.nextPage`, as its
     docs recommend. The Apify actors and Bright Data take no page, only a number of jobs: asked for 30 (two pages
     of 15), the jobs past their own first 15 are their page 2. SerpApi "returns a single page of results and does
     not support result offsets" (its docs): not offered;
  3. one job's details, the same for every API: `e448471dda82e774` (Decision Support Analyst at Memorial Sloan
     Kettering Cancer Center, New York), the first organic job of SerpApi's answer to job 1, the first to answer;
     given as its key, or as its address (`https://www.indeed.com/viewjob?jk=e448471dda82e774`) where the API takes
     one;
  4. one company, the same for every API: Memorial Sloan Kettering Cancer Center
     (`https://www.indeed.com/cmp/Memorial-Sloan-Kettering`), the employer of job 3, 1,479 reviews on Indeed. Bright
     Data reads it with its companies scraper; Apify misceres reads the company's jobs address with
     `parseCompanyDetails` (the company's details come with one of its jobs); SerpApi, HasData and Apify valig have
     no company or review call: not offered.
- **APIs**: each called as its own documentation says (`bench/vendors.py`, one class per API). The Apify actors run
  with the smallest row limit that covers the job (15 for page 1, 30 for two pages, 1 for a job or a company) and a
  `maxTotalChargeUsd` guard; Bright Data with `limit_per_input` (15, then 30). Asynchronous APIs (Apify, Bright Data)
  are polled: their time runs from the request to the data.
- **lobstr.io**: its Indeed operations were not in its catalog (https://api.lobstr.io/v2/catalog) during the
  others' run; it was called the next morning, as each contract says (`bench/vendors.py`): `indeed/jobs/search` and
  its `next` for page 2, `indeed/jobs/get`, `indeed/companies/get`. `bench/run.py` checks the catalog before each
  call. Past the four jobs, `bench/extra.py` asked job 4's company for its reviews (`indeed/reviews/list`) and its
  salaries (`indeed/salaries/list`, then `indeed/salaries/get` for one title), the data no other API returned.
- **Counting** (`bench/parse.py`, `bench/report.py`): the same fields for every API, as each names them. Jobs 1 and
  2: job key, title, company, location, salary, date posted, job type, description or snippet, address. Job 3: the
  same, plus the full description (400 characters or more), benefits and apply link. Job 4: name, rating, review
  count, the text of a review. A field counts as given when one record holds a value; `results/summary.json` gives
  each field's share of records. "Full descriptions" counts the jobs of a search that come with their whole text,
  not a snippet.
- **Pages a search reaches**: 1, or 2 when the answer to job 2 holds jobs the API's page 1 did not.
- **Overlap**: the job keys of each API's page 1 (job 1), compared pair by pair.
- **Prices**: each API's best public plan (the lowest unit price it sells without a quote, paid monthly), read on its
  pricing page on 30 December 2026, per 1,000 jobs: a per-call price divided by the jobs that API's page 1 held
  here, a per-job price times 1,000. What each call was billed is in `results/calls.jsonl` (`billed`), Apify's
  events, counted after each run, in `results/apify_charges.json`, and the run's spend in `results/spent.json`.
- **Raw answers** stay private (`raw/`, not committed); `results/calls.jsonl` holds a line per call (status, seconds,
  bytes, records, billed), `results/summary.json` the numbers below.

## Results (each API's default settings)

<!-- tables: python3 bench/report.py readme -->
### Job 1: Search, page 1 (median 2.9 seconds)

| API | Answered | Seconds | Jobs | Fields given (of 9) | Missing | Full descriptions | Pages a search reaches | Per 1,000 jobs (best plan) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lobstr.io | yes | 2.4 | 25 | 9 | none | 25 of 25 | 2 | $0.020 |
| SerpApi | yes | 1.8 | 38 (18 sponsored) | 9 | none | 1 of 38 | 1 | $0.052 |
| HasData | yes | 2.9 | 25 | 9 | none | 0 of 25 | 2 | $0.033 |
| Bright Data | failed (15 error rows: rate_limit) | | | | | | | |
| Apify valig | yes | 6.7 | 15 | 9 | none | 15 of 15 | 2 | $0.071 |
| Apify misceres | yes | 5.6 | 15 | 9 | none | 15 of 15 | 2 | $3.000 |

### Job 2: Search, page 2 (median 3.5 seconds)

| API | Answered | Seconds | Jobs | Fields given (of 9) | Missing | Full descriptions | Pages a search reaches | Per 1,000 jobs (best plan) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lobstr.io | yes | 2.2 | 25 | 9 | none | 25 of 25 | 2 (25 new jobs) | $0.020 |
| SerpApi | not offered | | | | | | | |
| HasData | yes | 1.9 | 25 | 9 | none | 0 of 25 | 2 (25 new jobs) | $0.033 |
| Bright Data | failed (30 error rows: rate_limit) | | | | | | | |
| Apify valig | yes | 4.8 | 30 | 9 | none | 30 of 30 | 2 (15 new jobs) | $0.071 |
| Apify misceres | yes | 8.4 | 30 | 9 | none | 30 of 30 | 2 (15 new jobs) | $3.000 |

### Job 3: One job's details (median 3.4 seconds)

| API | Answered | Seconds | Records | Fields given (of 12) | Missing | Per 1,000 calls (best plan) |
| --- | --- | --- | --- | --- | --- | --- |
| lobstr.io | yes | 1.3 | 1 | 11 | benefits | $0.50 |
| SerpApi | not offered | | | | | |
| HasData | yes | 3.4 | 1 | 9 | date posted, benefits, apply link | $0.83 |
| Bright Data | failed (1 error row: rate_limit) | | | | | |
| Apify valig | not offered | | | | | |
| Apify misceres | yes | 5.3 | 1 | 11 | benefits | $3.00 |

### Job 4: One company (median 4.7 seconds)

| API | Answered | Seconds | Records | Fields given (of 4) | Missing | Per 1,000 calls (best plan) |
| --- | --- | --- | --- | --- | --- | --- |
| lobstr.io | yes | 2.6 | 1 | 3 | reviews text | $0.50 |
| SerpApi | not offered | | | | | |
| HasData | not offered | | | | | |
| Bright Data | yes | 78.9 | 1 | 3 | reviews text | $1.30 |
| Apify valig | not offered | | | | | |
| Apify misceres | yes | 4.7 | 1 | 3 | reviews text | $3.00 |

### Price per 1,000 jobs, best public plan

| API | Plan | Computation |
| --- | --- | --- |
| lobstr.io | Team, $500 a month for 1,000,000 credits, 1 credit a call (its contracts) | $0.000500 a call / 25 jobs a page x 1,000 = $0.020 |
| SerpApi | Cloud 54M, $106,050 a month for 54,000,000 searches, 1 search a call | $0.001964 a search / 38 jobs a page x 1,000 = $0.052 (15 organic jobs alone: $0.131) |
| HasData | its largest plan, $1,660 a month for 20,000,000 credits, 10 credits a request | $0.000830 a request / 25 jobs a page x 1,000 = $0.033 |
| Bright Data | Scale, $499 a month for 384,000 records, 1 record a job | $0.001299 a record x 1,000 = $1.299 |
| Apify valig | Business ($999 a month): $0.00007 a job, plus $0.0007 an actor start (one run of 1,000 jobs) | $0.000071 a job x 1,000 = $0.071 |
| Apify misceres | Business ($999 a month): $0.003 a job | $0.003000 a job x 1,000 = $3.000 |

### Page 1 overlap (job keys in common)

| Pair | Keys in common |
| --- | --- |
| lobstr.io (25) / SerpApi (38) | 5 |
| lobstr.io (25) / HasData (25) | 13 |
| lobstr.io (25) / Apify valig (15) | 7 |
| lobstr.io (25) / Apify misceres (15) | 12 |
| lobstr.io (25) / SerpApi (organic) (15) | 5 |
| SerpApi (38) / HasData (25) | 10 |
| SerpApi (38) / Apify valig (15) | 8 |
| SerpApi (38) / Apify misceres (15) | 5 |
| HasData (25) / Apify valig (15) | 9 |
| HasData (25) / Apify misceres (15) | 10 |
| HasData (25) / SerpApi (organic) (15) | 9 |
| Apify valig (15) / Apify misceres (15) | 4 |
| Apify valig (15) / SerpApi (organic) (15) | 7 |
| Apify misceres (15) / SerpApi (organic) (15) | 5 |
<!-- /tables -->

"Jobs" counts every job of the answer: SerpApi's 38 are its 15 organic jobs, 5 more from the job carousels Indeed
inserts in its list, and 18 sponsored jobs (flagged). Per 1,000 jobs, its price is $0.052 on all 38 and $0.131 on
the 15 organic ones. HasData flags its 25 jobs as not sponsored; the Apify actors flag none.

## Which jobs each API returns

The four APIs that answered job 1 were asked the same search within 45 seconds (15:28 UTC). Their page 1 held 93 job
keys, 61 of them different; **2 jobs were on all four** (`2058c46f07358ba3`, Data Analyst at tignovate, and
`7d9fd39a549acaf0`, People Data Analyst at Braze), 8 on three, 10 on two, and 41 on one API only. The two Apify
actors, asked the same thing 16 seconds apart, share 4 jobs of 15. The job of job 3 was on page 1 of SerpApi, HasData
and Apify valig, not of Apify misceres. Indeed counted 1,528 jobs for the search in SerpApi's answer, 1,485 in
HasData's.

lobstr.io's page 1, asked 18 hours later (31 December, 09:58 UTC), held 25 jobs: 13 of them on HasData's page 1, 12
on Apify misceres's, 7 on Apify valig's, 5 on SerpApi's. Its first job is one of the 2 that were on all four.

Bright Data read no job (below), but its discovery step named the jobs it then failed to read: 11 and 13 of its 15
(two attempts) are on SerpApi's page 1, 9 and 6 on HasData's.

lobstr.io's page 1, asked 18 hours later (31 December, 09:58 UTC), held 25 jobs: 13 of them on HasData's page 1, 12
on Apify misceres's, 7 on Apify valig's, 5 on SerpApi's. Its first job is one of the 2 that were on all four.

## Notes from the run

- **SerpApi** answered page 1 in 1.8 seconds. Its first job comes with its full description (5,734 characters),
  street address, coordinates and apply link, the others with a snippet: that first job was job 3's, so its answer
  to job 1 holds job 3's description, but it has no call that reads a given job (job 3 not offered). No page 2,
  company or review call.
- **HasData** reads 25 jobs a page, each with a snippet. Page 2 (`pagination.nextPage`) gave 25 new jobs, none from
  page 1. Its Job API gave job 3's full description (6,020 characters), salary, job type and work setting, but no
  date posted, benefits or apply link; the job's key and address in the table come from the page it says it read
  (`requestMetadata.url`). No company or review call.
- **Apify valig** gives every job of a search whole: full description, coordinates, benefits, skills, and an employer
  block with the company's Indeed page, rating and rating count (Memorial Sloan Kettering 4.1, 1,479). 3 of its 15
  jobs have no company name (employers without an Indeed company page in its answer). It takes no job key, address
  or company: jobs 3 and 4 not offered. Its runs took 4.8 and 6.7 seconds, the actor's start included.
- **Apify misceres** gives full descriptions and each job's company rating and review count. Job 3 by the job's
  address: 11 of 12 fields (no benefits). Job 4 reads one job of the company's jobs address with its company details:
  name, rating 4.1, 1,479 reviews, description, website and size, no review text; it is billed as one job listing.
- **Bright Data** answered only job 4. Its job scraper failed each time: on job 1 (788 and 730 seconds) and job 2
  (1,629 seconds) its discovery step found 15 and 30 job addresses, then every job page came back as an error row,
  "Navigation failed ... too many requests" (`rate_limit`); job 3, the job's address, failed the same way twice (199
  and 7 seconds). Its companies scraper answered job 4 in 79 seconds: name, rating 4.1, 1,500 reviews (a count, with
  the reviews page's address, no review text), work happiness scores, 208 salaries, 97 jobs. Job 2 was not attempted
  a second time: its FAQ bills records that fail on a wrong input, and had these 30 error rows been billed, a second
  attempt would have passed the $0.10 set aside for this account.
- **lobstr.io** (31 December, 09:58 UTC) read 25 jobs a page, each with its full description, its salary as text
  and as numbers (`compensation`: min, max, period, currency), its coordinates and its posting and listing dates;
  page 2 (`next`, sent as it is) gave 25 new jobs, none from page 1, and another `next`. Job 3 came whole in 1.3
  seconds (full description of 5,754 characters, salary, dates, the employer's own posting address), with no
  benefits listed for this job. Job 4 (`indeed/companies/get`): name, rating 4.1, 1,479 reviews, ratings by topic and
  year, review counts by place and job title, salaries by title, its latest jobs; no review text in it, which is
  `indeed/reviews/list`'s: 20 reviews a page, each with its title, text, rating, date and job title, and a `next`.
  `indeed/salaries/list` gave the company's 753 job titles, 90 of them with salaries (193 in all), in one call;
  `indeed/salaries/get` gave one title's pay (Data Analyst: average $77,206 a year, minimum $52,358, maximum
  $113,845, from 3 salaries, and the national average). Each call, 1 credit (`results/extra_calls.jsonl`).
- The Apify actors were called by their store names during the run; `bench/vendors.py` now calls them by their ids,
  the same actors.

## How far one search goes (31 December 2026)

Job 1's search, followed to its end (`bench/depth.py`; `results/depth.json`). lobstr.io's `next` stopped after 19
pages: 473 jobs, 470 distinct, in 36.5 seconds of calls. Apify valig, asked for 1,000 jobs of the same search a minute
later, returned 537 and stopped there, for $0.041. The two lists share 465 jobs, 542 in all. Indeed counted 1,528 jobs
for this search (SerpApi's answer, 30 December): neither API reached that number, and Indeed's own list of a search
ends before its count.

## What the run spent

`results/spent.json`, from each account's balance before (15:28 UTC) and after (16:30 UTC):

| API | Spent | Account |
|---|---|---|
| SerpApi | 1 search | free plan |
| HasData | 30 credits (3 requests) | free plan |
| Apify | $0.2885: valig $0.0065 (45 jobs, 2 starts), misceres $0.282 (47 jobs) | free plan credit |
| Bright Data | 1 record, $0.0015 at its pay-as-you-go price; 62 error rows, not records; balance unchanged at 16:30 UTC | paid account |
| lobstr.io | 7 credits: the four jobs, reviews, salaries list, one title's salary (31 December) | shared team account |

## Run it again

Write your own keys in `.env` (`LOBSTR_API_KEY`, `SERPAPI_API_KEY_3`, `HASDATA_API_KEY`, `BRIGHTDATA_API_TOKEN`,
`APIFY_TOKEN_1228B`: the names `bench/vendors.py` reads), then:

```
python3 bench/balances.py before
python3 bench/run.py 1 serpapi hasdata brightdata apify_valig apify_misceres lobstr
# pick job 3's key and job 4's company from job 1's answers, into inputs.json
python3 bench/run.py 2 ...; python3 bench/run.py 3 ...; python3 bench/run.py 4 ...
python3 bench/apify_charges.py
python3 bench/balances.py after
python3 bench/report.py
```
