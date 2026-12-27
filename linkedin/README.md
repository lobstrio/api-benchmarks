# LinkedIn APIs compared: a quick test (27 December 2026)

Run by lobstr.io, which sells LinkedIn data itself. This is not an independent benchmark: it is a small, open test, so
that anyone can check it or run it again with their own keys.

**Who**: 8 ways to get LinkedIn's profiles, people searches, posts, company pages and jobs as data. Group A reads
LinkedIn with a LinkedIn account the customer connects: Unipile, Linked API and LinkupAPI. Group B needs no account: Bright Data's LinkedIn datasets, two
Apify actors (`valig/linkedin-jobs-scraper`, the most used LinkedIn jobs actor of the last 30 days with 11,000
users, and `harvestapi/linkedin-company`, the most used for company pages, 41,591 users), Scrapingdog and Renidly (formerly LinkdAPI). lobstr.io was called through its public API like the others,
with an account for what LinkedIn shows signed-in members and without one for job searches.

**Two groups, by what each may lawfully read.** A signed-out visitor of LinkedIn sees company pages and job searches;
a profile in full, a people search and a profile's posts are for signed-in members. Group A and lobstr.io were called
on all five jobs, with one small LinkedIn account of the lobstr.io team connected to each in turn; group B only on
company pages and job searches.

**LinkedIn's own API was not called**: no developer app was opened for this test. What it gives, from LinkedIn's
documentation read on 27 December 2026: without approval, the signed-in member's own name, photo and email (Sign In
with LinkedIn using OpenID Connect) and posting on their behalf (Share on LinkedIn, 150 requests per member a day).
Reading other members' profiles or posts, searching people or companies: restricted to approved partners. Reading or
searching jobs: no API (the Job Posting API posts jobs, for approved partners, and takes no new ones). No public price
list.

**What it is**: the same jobs asked of each API, one attempt per call (a second when the first failed, never a third),
with each API's default settings, from one computer, on 27 December 2026 between 11:32 and 14:10 UTC. The account
was used by one API at a time, never two at once, 20 seconds between two calls (45 for lobstr.io's profiles, below).
LinkedIn's lists move from one hour to the next: read the tables as what each API returned at that time, not as a
score.

**What it is not**: a measure of success rates at scale, of how long an account lasts, of relevance or of speed under
load.

## Method

- **Jobs** (`inputs.json`): P, 10 profiles of public figures (williamhgates, satyanadella, jeffweiner08, reidhoffman,
  sundarpichai, andrewyng, garyvaynerchuk, simonsinek, ariannahuffington, adammgrant); S, 3 people searches, a title
  in a place, the first page; T, the posts of 3 of these profiles, the first call; C, 10 company pages (microsoft,
  google, apple, amazon, meta, netflix, stripe, openai, nvidia, salesforce); J, 5 job searches, a title in a place,
  the first page. A place is LinkedIn's own id (New York City Metropolitan Area 90000070, United States 103644278,
  Texas 102748797, San Francisco Bay Area 90000084, Chicago 103112676) for every API that takes one, its name for the
  others.
- **APIs**: each called as its own documentation says (`bench/vendors.py`, one class per API), with default settings
  unless the job needs a parameter, noted there. A job an API does not offer is marked "not offered" and not
  attempted. Asynchronous APIs (Linked API, Apify, Bright Data) are polled; their time runs from the request to the
  data.
- **Counting** (`bench/report.py`): the same fields for every API, as each names them (`FIELDS`); a field counts as
  given when one record at least holds a value (LinkedIn shows some on few pages: a company's founding year on 4 of
  the 10, recommendations on 4 of the 10 profiles). A profile's lists (positions, schools, skills, languages,
  certifications) are counted whole, item by item. A job is "in the place asked" when its place names it (the state,
  the city or a metro area of it).
- **Prices**: the list price of each API's entry paid plan, read on 27 December 2026, applied to what each call was
  billed: credits (lobstr.io states them in each answer), records (Bright Data, `results/brightdata_billing.json`) or
  events (Apify, `results/apify_charges.json`, at the Starter plan's price). Group A sells a flat price a month per
  connected account, and what an account reads in a day is bounded by LinkedIn: Unipile and LinkupAPI recommend about
  100 profiles a day. Per 1,000 profiles, the tables divide one account's monthly price by 3,000 profiles (100 a day
  for 30 days). A failed call is counted as free.
- **Raw answers** stay private (`raw/`, not committed: they hold people's names); `results/calls.jsonl` holds a line
  per call, its status, time and size, and `results/summary.json` the numbers of the tables.

## Results (each API's default settings)

<!-- tables: python3 bench/report.py readme -->

### Profiles (10, read with one connected account)

| API | Answered | Median seconds | Profiles a call | Positions | Schools | Skills | Languages | Certifications | Fields given (of 9) | Per 1,000 profiles |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lobstr.io | 10 of 10 | 22.1 | 1 | 117 | 21 | 155 | 2 | 1 | 9 | $2.00 |
| Unipile | 10 of 10 | 4.9 | 1 | 111 | 21 | 133 | 2 | 1 | 8 | $18.33 (flat price, 100 a day) |
| Linked API | 10 of 10 | 82.7 | 1 | 67 | 24 | 155 | 2 | not offered | 6 | $33.00 (flat price, 100 a day) |
| LinkupAPI | 10 of 10 | 2.0 | 1 | 67 | 21 | 92 | not offered | not offered | 5 | $18.33 (flat price, 100 a day) |

### People searches (3, the first page)

| API | Answered | Median seconds | People a call | Fields given (of 6) | Per 1,000 people |
| --- | --- | --- | --- | --- | --- |
| lobstr.io | 3 of 3 | 12.1 | 10 | 6 | $0.20 |
| Unipile | 3 of 3 | 1.5 | 10 | 6 | in the flat price |
| Linked API | 3 of 3 | 51.9 | 10 | 6 | in the flat price |
| LinkupAPI | 3 of 3 | 2.5 | 10 | 6 | in the flat price |

### Posts of a profile (3 profiles, the first call)

| API | Answered | Median seconds | Posts a call | Fields given (of 7) | Per 1,000 posts |
| --- | --- | --- | --- | --- | --- |
| lobstr.io | 3 of 3 | 12.5 | 20 | 7 | $0.10 |
| Unipile | 3 of 3 | 1.5 | 20 | 7 | in the flat price |
| Linked API | 3 of 3 | 31.4 | 20 | 6 | in the flat price |
| LinkupAPI | 3 of 3 | 3.0 | 10 | 7 | in the flat price |

### Company pages (10)

| API | Answered | Median seconds | Companies a call | Fields given (of 11) | Per 1,000 companies |
| --- | --- | --- | --- | --- | --- |
| lobstr.io | 10 of 10 | 11.3 | 1 | 11 | $2.00 |
| Unipile | 10 of 10 | 1.6 | 1 | 10 | in the flat price |
| Linked API | 10 of 10 | 20.9 | 1 | 9 | in the flat price |
| LinkupAPI | 10 of 10 | 2.0 | 1 | 9 | in the flat price |
| Bright Data | 10 of 10 | 8.1 | 1 | 11 | $1.50 |
| Apify | 10 of 10 | 9.4 | 1 | 11 | $4.05 |
| Scrapingdog | 7 of 10 | 1.4 | 1 | 11 | $2.00 |
| Renidly | 0 of 10 |  | 0 | 0 | not priced |

### Job searches (5, the first page)

| API | Answered | Median seconds | Jobs a call | In the place asked | Fields given (of 9) | Per 1,000 jobs |
| --- | --- | --- | --- | --- | --- | --- |
| lobstr.io | 5 of 5 | 1.8 | 10 | 100% | 5 | $0.20 |
| Unipile | 5 of 5 | 2.2 | 25 | 100% | 4 | in the flat price |
| Linked API | 5 of 5 | 41.6 | 25 | 100% | 6 | in the flat price |
| LinkupAPI | 5 of 5 | 3.1 | 25 | 100% | 6 | in the flat price |
| Bright Data | 5 of 5 | 82.7 | 25 | 100% | 9 | $1.50 |
| Apify | 5 of 5 | 11.9 | 25 | 100% | 9 | $0.40 |
| Scrapingdog | 5 of 5 | 0.8 | 10 | 100% | 5 | $0.10 |
| Renidly | 5 of 5 | 1.4 | 16.4 | 2% | 5 | $1.02 |
<!-- /tables -->

## What each API bills, at its entry plan's list price (read on 27 December 2026)

| API | Billed | Entry paid plan |
|---|---|---|
| lobstr.io | 1 credit a call: a profile, a company, a page of 10 people or 10 jobs, a page of posts | Starter, $20 a month for 10,000 credits |
| Unipile | a connected account a month, calls not counted | 49 EUR (about $55) a month for up to 10 accounts |
| Linked API | a connected account (a seat) a month, calls not counted | Core, $99 a month a seat ($70 billed yearly) |
| LinkupAPI | a connected account a month, calls not counted | $55 a month for up to 15 accounts |
| Bright Data | a record: a company, a job | pay as you go, $1.50 per 1,000 records |
| Apify (valig, jobs) | a job, $0.00036, and $0.001 a run | Apify Starter, $19 a month (BRONZE price) |
| Apify (harvestapi, companies) | a company, $0.004, and $0.00005 a run | Apify Starter, $19 a month |
| Scrapingdog | 5 credits a job search, 10 a company | Lite, $40 a month for 200,000 credits |
| Renidly | 2 credits a job search | Hobby, $8.33 per 1,000 credits |

## Notes from the run

- **lobstr.io's profiles ran twice.** At 11:47 UTC, on `linkedin/profiles/get` 1.2.1, they came back without a
  school: with this account, LinkedIn's page leaves the Education card to be asked on its own, and 1.2.1 did not ask
  it. 1.3.0, deployed at 13:53 UTC, asks it, and gives each school its dates; the table holds the second run (13:53
  to 14:10 UTC). The first run's positions and skills were the same.
- **lobstr.io paces the account itself.** At 20 seconds between two profiles, 3 of the 10 answered 429
  `account_rate_limited`: lobstr.io waits 20 to 40 seconds between two profiles of an account and reads 150 profiles
  of an account a day, and says when to call again (`retry_after`). At 45 seconds, all 10 were read at the first call.
- **Lists cut short.** Linked API and LinkupAPI return 10 to 12 positions at most: 10 of Reid Hoffman's 33, 12 of
  Jeff Weiner's 27, 10 of Gary Vaynerchuk's 22. LinkupAPI returns 20 skills at most (Reid Hoffman has 47).
- **Unipile and LinkedIn's limits.** Unipile read the first profiles whole (33 positions of 33 for Reid Hoffman).
  From its 7th profile on, its answers list `throttled_sections`, sections LinkedIn held back:
  Simon Sinek's 2 skills of 13, Arianna Huffington's 2 of 8, Adam Grant's 7 positions of 10 and 2 skills of 7.
- **Linked API's schools**: 24, three of them misread on Simon Sinek's profile, which lists no school (lobstr.io,
  Unipile and LinkupAPI give none): the titles of his "Why School" videos, as school names. Without them, every API
  gives the same 21 schools.
- **Linked API** drives a browser in its cloud, one workflow at a time per account: 62 to 124 seconds a profile, 11 to
  42 a company page.
- **Jobs, opened or not.** Bright Data and Apify open each job: its description, seniority, applicants (and salary,
  where the job gives one). lobstr.io's `linkedin/jobs/search` gives the search's cards, 10 a page for 1 credit;
  `linkedin/jobs/get` opens one for 1 credit: $2.20 per 1,000 jobs opened. Unipile, Linked API, LinkupAPI and
  Scrapingdog give the cards.
- **Renidly ignores the place.** Every search answered, its jobs elsewhere: "software engineer" in the United States
  (103644278, the example of Renidly's own documentation) came from Paris, the registered nurses of Texas from
  Brittany, Chicago's accountants from Milan, New York's data engineers from Mississippi. Its company page
  (`organization/enrich`) answered 403, "This is a premium endpoint. You need to have a paid plan to access it."
- **Scrapingdog** bills 10 credits a company page (measured; its documentation's index says 5): its free 100 credits
  covered the 5 searches and 7 of the 10 companies (microsoft to stripe).
- **Unipile's posts**: the first call answered 400, "Invalid User ID": our error, Unipile v2 names the id `id`, not
  `provider_id`; the second, with the `id` of Unipile's own profile answer, read 20 posts each.
- **How deep a job search goes.** HarvestAPI's documentation says that since November 2026 LinkedIn answers a job
  search with its semantic search, "at most about 250 jobs". Signed out, lobstr.io's `linkedin/jobs/search` read "software engineer" in the United States
  to job 840 (page 84 full, page 85 empty). Signed in, in Chrome, LinkedIn's semantic search ("software engineer in
  United States") showed jobs at the 500th and none at the 750th.
- **What a signed-out visitor sees.** Bright Data writes that LinkedIn closed positions, experience and education to
  the public on 13 November 2025. On 27 December 2026, Bill Gates' public page showed 3 positions and Harvard
  (1973 to 1975), Satya Nadella's 5 positions and Chicago Booth.
- **Accounts.** Apify and Scrapingdog ran on free plans, Bright Data pay as you go; Apify's actors were charged at
  its free plan's prices, the tables use the Starter plan's.
