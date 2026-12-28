# Instagram APIs compared: a quick test (28 December 2026)

Run by lobstr.io, which sells Instagram data itself. This is not an independent benchmark: it is a small, open test, so
that anyone can check it or run it again with their own keys.

**Who**: 6 ways to get Instagram's profiles, posts, comments, searches and followers as data. Group A reads Instagram
with an Instagram account the customer connects: Unipile. Group B needs no account: Apify (its own Instagram actors),
Bright Data's Instagram datasets, ScrapeCreators and HasData. lobstr.io was called through its public API
like the others, without an account for profiles, posts, comments and searches, and with one for followers.

**Two groups, by what each may lawfully read.** A signed-out visitor of Instagram sees a public profile, its posts,
a post's comments and the posts behind a word; another account's followers are for signed-in members. Unipile and
lobstr.io were called on followers with one small Instagram account of the lobstr.io team connected to each in turn;
group B was not asked for followers.

**Meta's own API was not called**: no developer app was opened for this test. What it gives, from Meta's
documentation read on 28 December 2026: it serves professional accounts (business or creator) only, and the
Instagram Basic Display API, the one for personal accounts, ended on 4 December 2024. An app reads and publishes for
the accounts it manages; serving accounts it does not own needs Advanced Access, after App Review and Business
Verification. Another account's public data comes through Business Discovery (a professional account, by its exact
username) and Hashtag Search (30 hashtags per account per rolling 7 days). No fee is listed.

**What it is**: the same jobs asked of each API, one attempt per call (a second when the first failed, never a third),
with each API's default settings, from one computer, on 28 December 2026 between 14:47 and 15:59 UTC. The account was
used by one API at a time, never two at once, 20 seconds between two calls. Instagram's counts move from one hour to
the next: read the tables as what each API returned at that time, not as a score.

**What it is not**: a measure of success rates at scale, of how long an account lasts, of relevance or of speed under
load.

## Method

- **Jobs** (`inputs.json`): P, 10 profiles (natgeo, nasa, nike, therock, taylorswift, cristiano, leomessi, nba,
  starbucks, instagram); T, the posts of 3 of them (natgeo, nasa, nike), the first page; C, the comments of 3 posts
  (a video of natgeo, an image of nasa, a carousel of nike), the first page; H, 3 searches of posts by a word (coffee,
  travel, sneakers), the first page; F, the followers of 3 profiles (natgeo, nasa, nike), the first page. Where an API
  takes a count, 12 was asked.
- **APIs**: each called as its own documentation says (`bench/vendors.py`, one class per API), with default settings
  unless the job needs a parameter, noted there. A job an API does not offer is marked "not offered" and not
  attempted (Bright Data has no search of posts by a word). Asynchronous APIs (Apify, Bright Data) are polled; their
  time runs from the request to the data.
- **Posts on lobstr.io**: `instagram/posts/list` gives the grid a signed-out visitor sees, without likes, comments or
  date; `instagram/posts/get` gives them, one call a post (`bench/lobstr_details.py`). lobstr.io's posts are the two
  laid together, 13 calls for a page of 12, one after another: their seconds and credits are added up. Apify's post
  scraper does the same inside one run (it opens each post, billed "post-details").
- **Counting** (`bench/report.py`): the same fields for every API, as each names them (`FIELDS`); a field counts as
  given when one record at least holds a value.
- **Prices**: each API's best public plan (the lowest unit price it sells without a quote, paid monthly), read on its
  pricing page on 28 December 2026, applied to what each call was billed: credits (lobstr.io states them in each
  answer; ScrapeCreators says `credits_charged`), requests (HasData), records (Bright Data,
  `results/brightdata_billing.json`) or events (Apify, `results/apify_charges.json`, at the Business plan's price).
  Unipile sells a flat price a month per connected account: the tables say "flat price". EUR at the ECB rate of 28
  December 2026, 1.0677. A failed call is counted as free.
- **Raw answers** stay private (`raw/`, not committed: they hold people's names and comments); `results/calls.jsonl`
  holds a line per call, its status, time and size (answers left out below included), and `results/summary.json` the
  numbers of the tables.

## Results (each API's default settings)

<!-- tables: python3 bench/report.py readme -->
### Profiles (10)

| API | Answered | Median seconds | Profiles a call | Fields given (of 10) | Missing | Per 1,000 profiles |
| --- | --- | --- | --- | --- | --- | --- |
| lobstr.io | 10 of 10 | 3.7 | 1 | 10 | none | $0.50 |
| Unipile | 10 of 10 | 4.2 | 1 | 9 | highlights | flat price |
| Apify | 10 of 10 | 7.6 | 1 | 9 | highlights | $1.60 |
| Bright Data | 10 of 10 | 3.2 | 1 | 9 | category | $1.30 |
| ScrapeCreators | 10 of 10 | 4.1 | 1 | 10 | none | $0.99 |
| HasData | 10 of 10 | 3.1 | 1 | 9 | category | $0.69 |

### Posts of a profile (3 profiles, the first page)

| API | Answered | Median seconds | Posts a call | Fields given (of 8) | Missing | Per 1,000 posts |
| --- | --- | --- | --- | --- | --- | --- |
| lobstr.io | 3 of 3 | 31.2 | 12 | 8 | none | $0.54 |
| Unipile | 3 of 3 | 5.4 | 12 | 7 | pinned | flat price |
| Apify | 3 of 3 | 15.2 | 12 | 8 | none | $1.60 |
| Bright Data | 3 of 3 | 72.1 | 12 | 7 | pinned | $1.30 |
| ScrapeCreators | 3 of 3 | 4.7 | 12 | 7 | pinned | $0.08 |
| HasData | 3 of 3 | 5.6 | 12 | 7 | pinned | $0.06 |

### Comments of a post (3 posts, the first page)

| API | Answered | Median seconds | Comments a call | Fields given (of 6) | Missing | Per 1,000 comments |
| --- | --- | --- | --- | --- | --- | --- |
| lobstr.io | 3 of 3 | 2.8 | 21 | 5 | replies | $0.02 |
| Unipile | 3 of 3 | 3.3 | 10 | 6 | none | flat price |
| Apify | 3 of 3 | 7.9 | 12 | 5 | replies | $1.90 |
| Bright Data | 3 of 3 | 51.4 | 10 | 6 | none | $1.30 |
| ScrapeCreators | 3 of 3 | 3.8 | 10 | 5 | replies | $0.10 |
| HasData | 3 of 3 | 2.1 | 10.3 | 5 | replies | $0.07 |

### Posts by a word (3 searches, the first page)

| API | Answered | Median seconds | Posts a call | Fields given (of 6) | Missing | Per 1,000 posts |
| --- | --- | --- | --- | --- | --- | --- |
| lobstr.io | 3 of 3 | 3.0 | 24 | 6 | none | $0.02 |
| Unipile | 3 of 3 | 17.2 | 24 | 6 | none | flat price |
| Apify | 3 of 3 | 4.0 | 9.3 | 6 | none | $1.90 |
| ScrapeCreators | 3 of 3 | 3.6 | 12 | 3 | likes, comments, date | $0.08 |
| HasData | 3 of 3 | 3.1 | 12 | 4 | likes, comments | $0.06 |

### Followers of a profile (3 profiles, the first page, read with one connected account)

| API | Answered | Median seconds | Followers a call | Fields given (of 5) | Missing | Per 1,000 followers |
| --- | --- | --- | --- | --- | --- | --- |
| lobstr.io | 3 of 3 | 4.9 | 48.3 | 5 | none | $0.01 |
| Unipile | 3 of 3 | 3.0 | 47.7 | 3 | verified, private | flat price |
<!-- /tables -->

## What each API bills, at its best public plan's list price (read on 28 December 2026)

| API | Billed | Best public plan |
|---|---|---|
| lobstr.io | 1 credit a call: a profile, a post, a page of posts, comments or search results | Team, $500 a month for 1,000,000 credits ($0.50 per 1,000 credits) |
| Unipile | a connected account a month, calls not counted | from 49 EUR a month for up to 10 accounts, down to 3 EUR an account a month above 5,000 |
| Apify | events: a profile $0.0016, a post $0.001 and its details $0.0006, a comment $0.0019, a search result $0.0019 | Business, $999 a month (GOLD prices) |
| Bright Data | a record: a profile, a post, a comment | Scale, $499 a month, then $1.30 per 1,000 records |
| ScrapeCreators | 1 credit a request | Business, $497 for 500,000 credits |
| HasData | 10 credits a request | Growth, $208 a month for 3,000,000 credits |

## Notes from the run

- **Everything answered**: 10 of 10 profiles and 3 of 3 for every other job, on every API.
- **Post counts.** Every API gives a profile's post count to the unit except Bright Data, which rounds it above
  10,000 (natgeo 32,000 for 32,327, nba 111,000 for 111,016): the figure of the signed-out page's description
  ("32K Posts"). Signed out, Instagram's profile page gives no exact count (`all_media_count` is null), but the
  profile's embed page (`instagram.com/<user>/embed/`, the one Instagram serves other websites) does. lobstr.io's
  `instagram/profiles/get` reads it there since 1.1.0 (28/12, platform #1007): its profiles were run again after that
  deploy, three hours after the other APIs (natgeo 32,328, nba 111,018); the first run is in
  `raw-left-out/lobstr-before-profiles-1.1.0/`.
- **Category.** The visitor's profile page shows none, but the query Instagram's page asks for a member's profile
  (`PolarisProfilePageContentQuery`) answers a visitor too, with the category. lobstr.io's `instagram/profiles/get`
  reads it there since 1.2.0 (28/12, platform #1014): its profiles were run once more after that deploy, at 19:15 UTC
  (nba "Sports league", leomessi "Athlete", starbucks "Brand"; natgeo 32,328 posts, nba 111,020); the 1.1.0 run is in
  `raw-left-out/lobstr-before-profiles-1.2.0/`.
- **Likes, comments and date of a profile's posts.** Signed out, the profile's grid gives none of them; a post's own
  page does. Apify opens each post (26 requests for nasa's 12 posts), lobstr.io calls `instagram/posts/get` for each.
  Each grid post's alt text gives its day ("Photo by NASA on December 07, 2026").
- **Pinned posts.** Signed out, Instagram says no post is pinned; a visitor's grid opens on the pinned posts, then
  the others newest first. lobstr.io's `instagram/posts/list` reads them from that order since 1.3.0 (28/12, platform
  #1016): its posts were run again after that deploy, at 21:13 UTC (natgeo's three pinned posts, nasa's one, none for
  nike), with each post's `instagram/posts/get` again; the 1.2.0 run is in `raw-left-out/lobstr-before-posts-1.3.0/`.
  Checked the same evening on the grids a signed-in member sees (a pin on natgeo's first three tiles, none on
  nike's). A field counts as given when it holds a value, right or wrong: Apify's `isPinned` was false for natgeo's
  three and nasa's one, and true for nike's DhM1oJkJcYV, which carried no pin at 21:20 UTC.
- **Reply counts.** Signed out, Instagram gives no comment's reply count (`child_comment_count` is null): lobstr.io,
  Apify, ScrapeCreators and HasData give none. Bright Data and Unipile gave 0 replies for each of the 30 newest
  comments.
- **What the old route gives.** ScrapeCreators returns the object of Instagram's `web_profile_info` route
  (`edge_owner_to_timeline_media`, `edge_felix_video_timeline`). Called signed out on 28 December 2026, from our
  network and from a US residential IP, with a browser's or the Instagram app's headers, that route answered 404.
- **Searches.** ScrapeCreators (`search/popular`) and HasData (`popular`) return Instagram's popular page for the word:
  posts with their caption, without likes and comments (ScrapeCreators also without date).
- **Followers**: for another account, Instagram shows a sample of its followers, without a next page. Unipile gave 50,
  47 and 46, without a verified or private flag; lobstr.io 49, 47 and 49 (read at 16:33 UTC, after the other jobs),
  each record marked `is_sample: true`, with the reading account's relation to it.
- **Answers left out** (`raw-left-out/`, not counted, in `calls.jsonl`): ScrapeCreators' and HasData's first keys were
  out of credits (402 and 403 on every profile), both ran again with new keys; Unipile's first comments answered 404
  "Post not found": our error, Unipile names a post by its shortcode, not its numeric id. HikerAPI was dropped: its
  sign-up asks for a Telegram account. RocketAPI was run and left out of the comparison on 28/12
  (`raw-left-out/rocketapi/`): its answers are the Instagram app's user object, with fields about the account that
  reads it (`birthday_today_visibility_for_viewer`, `can_see_support_inbox`), and the app answers no visitor.
- **Accounts.** Apify ran on its free plan and Bright Data pay as you go; Apify's events were charged at its free
  plan's prices, the tables use the Business plan's.
