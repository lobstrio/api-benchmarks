# eBay APIs compared: a quick test (23 and 24 December 2026)

Run by lobstr.io, which sells eBay data itself. This is not an independent benchmark: it is a small, open test, so that
anyone can check it or run it again with their own keys.

**Who**: 9 ways to get eBay's listings, sellers and sold items as data: lobstr.io, SerpApi, SearchApi, ScraperAPI's
structured eBay endpoints, Bright Data's eBay Scraper API, two Apify actors (`caffein.dev/ebay-sold-listings`, the most
used eBay actor of the last 30 days, a sold-listings specialist, and `memo23/ebay-search-scraper-ppe`, search, sold,
listings and feedback in one actor), ReefAPI (the most subscribed eBay API on RapidAPI, called on its own host with its
own key) and Scrapingdog. lobstr.io was called through its public API like the others. Oxylabs' Web Scraper API was
called too and left out of the tables: at its default it returns eBay's page as HTML, with no parsed field.

eBay's own APIs were not called: no developer account was opened for this test. What they give, from eBay's
documentation read on 23 December 2026: the Finding and Shopping APIs, and with them `findCompletedItems`, the old route
to sold prices, were decommissioned on 4 February 2025 ("replaced by the Browse API"); the Browse API lists live
listings only, 5,000 calls a day by default, and its production use "is intended for eBay partners only"; sold items
are in the Marketplace Insights API, whose documentation now sits behind a developer sign-in; the Feedback API reads
any user's feedback with an application token, buyer names masked.

**What it is**: the same jobs asked of each API, on ebay.com in US dollars (and on ebay.de for one search), one attempt
per call (a second when the first failed, never a third), with each API's default settings, from one computer, on 23
December 2026 between 18:37 and 19:06 UTC. lobstr.io's listing ran again on 24 December 2026 at 13:09 UTC on
`ebay/listings/get` 1.1.5, which reads a listing whole for 2 credits (1.0.0 returned the search card for 1; 1.1.4 missed
the item specifics eBay adds itself), and its two searches and its sold listings at 14:35 UTC on `ebay/listings/search`
1.3.0, which gives up to 200 listings a call instead of 40, at 1 credit, and 20 credits for sold listings (1.2.0 asked
every site for delivery to the United States, below). A day later, eBay's first listing was another one. eBay's lists move from one hour to the next and depend on where the visitor
is: read the tables as what each API returned at that time, not as a score.

**What it is not**: a measure of success rates, of relevance or of speed under load.

## Method

- **Jobs** (`inputs.json`): A, "lego 75192", the first page, on ebay.com then on ebay.de, eBay's default order, active
  listings; B, one listing, 255527717679 (a LEGO 75192 sold new by a1.superstore, $949.95), the first listing of
  lobstr.io's answer to A on ebay.com, the same number sent to every API; C, the seller omaha-bricks on ebay.com, its
  profile, then the first page of its feedback, then every page where the whole crawl costs under $1; D, "lego 75192"
  sold on ebay.com in the last 30 days, the first page, with each API's own sold option where it claims one (lobstr.io:
  `status` sold, `sort` ended_recently). SerpApi and SearchApi say they dropped sold listings: one call each shows what
  they answer.
- **APIs**: each called as its own documentation says (`bench/vendors.py`, one class per API), with default settings
  unless the job needs a parameter, noted there. A step an API does not offer is marked "not offered" and not
  attempted. Asynchronous APIs (Apify, Bright Data) are polled; their time runs from the request to the data. Bright
  Data's search was capped at 60 records (`limit_per_input`) and memo23's at 60 rows (`maxItems`), a first page of
  eBay's 60: uncapped, both read the whole search and bill every row.
- **Counting** (`bench/parse.py`): listings as each answer lists them, sponsored ones where it flags them; a listing's
  fields as values (a key with null counts as missing; a link to eBay's description page is not its text); sold rows,
  their sale dates and prices as each answer gives them, dates inside the last 30 days counted from 23 November 2026.
- **Prices** (`bench/report.py`): the list price of each API's entry paid plan, read on 23 December 2026, applied to
  what each call was billed: credits (lobstr.io and ReefAPI state them in each answer), searches, requests, records
  (Bright Data, `results/brightdata_billing.json`) or events (Apify, `results/apify_charges.json`, at the Starter
  plan's price). A failed call is counted as free. "Per 1,000 searches" is the ebay.com search's call times 1,000.
- **Raw answers** stay private (`raw/`, not committed: they hold sellers' and buyers' names); `results/calls.jsonl`
  holds a line per call, its status, time and size, and `results/summary.json` the numbers of the tables.

## Results (each API's default settings)

### A. "lego 75192", the first page, ebay.com

| API | Listings | Flagged sponsored | First listing's price | Seconds | Cost of the call | Per 1,000 searches |
|---|---|---|---|---|---|---|
| lobstr.io | 207 | 7 | $860.00 | 2.0 | $0.0020 | $2.00 |
| SerpApi | 60 | 7 | $949.95 | 1.6 | $0.0250 | $25.00 |
| SearchApi | 60 | 15 | $949.95 | 3.1 | $0.0040 | $4.00 |
| ScraperAPI | 60 | no flag | $949.95 | 8.1 | $0.00245 | $2.45 |
| Bright Data | 60 (capped) | no flag | not in eBay's order | 420.0 | $0.0900 | $90.00 |
| Apify (caffein.dev) | not offered | | | | | |
| Apify (memo23) | 60 (capped) | no flag | not in eBay's order | 63.3 | $0.3200 | $320.00 |
| ReefAPI | 60 | no flag | $949.95 | 3.5 | $0.0015 | $1.50 |
| Scrapingdog | 60 | 15 | $949.95 | 3.0 | $0.0010 | $1.00 |

### A. "lego 75192", the first page, ebay.de

| API | Listings | Flagged sponsored | First listing's price | Seconds | Cost of the call |
|---|---|---|---|---|---|
| lobstr.io | 202 | 2 | 540 EUR | 1.7 | $0.0020 |
| SerpApi | 60 | 7 | 649.95 EUR | 1.5 | $0.0250 |
| SearchApi | 60 | 15 | 649.95 EUR | 2.6 | $0.0040 |
| ScraperAPI | 60 | no flag | 765 EUR | 3.4 | $0.00245 |
| Bright Data | 60 (capped), all from www.ebay.com | no flag | not in eBay's order | 463.3 | $0.0900 |
| Apify (caffein.dev) | not offered | | | | |
| Apify (memo23) | 60 (capped) | no flag | not in eBay's order | 82.1 | $0.3200 |
| ReefAPI | 60 | no flag | 649.95 EUR | 5.2 | $0.0015 |
| Scrapingdog | 60 | 15 | 64995 EUR (649.95 misread) | 2.0 | $0.0010 |

### B. One listing (255527717679)

| API | Price | Condition | Seller | Item specifics | Description | Images | Shipping | Seconds | Cost |
|---|---|---|---|---|---|---|---|---|---|
| lobstr.io | $949.95 | New | a1.superstore | 17 | HTML, 67 characters | 6 | Free shipping | 6.6 | $0.0040 |
| SerpApi | $949.95 | New | a1.superstore | 17 | link only | 6 | free | 1.5 | $0.0250 |
| SearchApi | $949.95 | New | a1.superstore | none (16 catalog details) | link only | 6 | Free | 3.4 | $0.0040 |
| ScraperAPI | $949.95 | eBay's definition of New | none | 16 | link only | 6 | Free | 6.4 | $0.00245 |
| Bright Data | $949.95 | New | A1 Superstore (store name) | 17 | text, 67 characters | 6 | none | 50.4 | $0.0015 |
| Apify (caffein.dev) | $949.95 | New | A1 Superstore (store name) | 17 | none | 5 | Free | 7.1 | $0.0036 |
| Apify (memo23) | $949.95 | New | a1.superstore | 17 | none | 6 | Free postage | 10.6 | $0.0250 |
| ReefAPI | $949.95 | New | a1.superstore | 17 | link only | 5 | free | 3.5 | $0.0030 |
| Scrapingdog | $949.95 | New | A1 Superstore (store name) | 17 | link only | 6 | Free | 9.0 | $0.0010 |

Every API that parses the page returned its title. All but two returned the same 17 item specifics: ScraperAPI 16 (no
Brand), SearchApi the catalog's product details instead. They are counted on the same basis: the condition, quantity,
item number and category are left out, being fields of their own (five APIs also list the condition as a specific,
memo23 all four, as eBay's page does). Seven APIs give 6 photos. lobstr.io and Bright Data
are the two that return the seller's description text.

### C. Seller omaha-bricks: its profile

| API | Feedback score | Positive % | Items sold | Member since | Location | Seconds | Cost |
|---|---|---|---|---|---|---|---|
| lobstr.io | none | 100 | 641 | 2024-11-08 | United States | 3.9 | $0.0020 |
| SerpApi | none | 100 | 641 | none | none | 1.4 | $0.0250 |
| SearchApi | 892 | 100 | 641 | Nov-07-24 | United States | 3.3 | $0.0040 |
| ReefAPI | 892 | 100 | 641 | 2024-11-07 | United States | 7.3 | $0.0045 |
| ScraperAPI, Bright Data, Apify (both), Scrapingdog | not offered | | | | | | |

### C. Seller omaha-bricks: its feedback

| API | First page: entries | Total stated | Seconds | Cost | Every page: calls | Entries (distinct) | Seconds | Cost |
|---|---|---|---|---|---|---|---|---|
| lobstr.io | 25 | 528 | 1.5 | $0.0020 | 22 | 529 | 22.7 | $0.0440 |
| SerpApi | 0 | | 2.1 | $0.0250 | no paging | | | |
| Apify (memo23) | 25 (`maxItems` 25) | none | 11.0 | $0.0325 | 1 run | 524 | 67.9 | $0.2820 |
| SearchApi, ReefAPI | not offered (counts only, in the profile) | | | | | | | |
| ScraperAPI, Bright Data, Apify (caffein.dev), Scrapingdog | not offered | | | | | | | |

### D. Sold listings, "lego 75192", ebay.com, the last 30 days: the first page

| API | Sold listings | With a sale date | With a price | Newest sale | Oldest sale | Dates inside 30 days | Seconds | Cost |
|---|---|---|---|---|---|---|---|---|
| lobstr.io | 200 | 200 | 200 | 2026-12-23 | 2026-05-30 | 195 of 200 | 2.0 | $0.0400 |
| SerpApi | failed (400, "deprecated and no longer supported") | | | | | | 0.2 | |
| SearchApi | failed (400, "eBay requires signing in") | | | | | | 0.3 | |
| ScraperAPI | failed (500, 500: "Request failed") | | | | | | 56.7, 56.7 | |
| Apify (caffein.dev) | 100 | 100 | 100 | 2026-12-23 | 2026-12-09 | 100 of 100 | 5.9 | $0.3501 |
| Apify (memo23) | 60 (capped) | 60 | 60 | 2026-12-23 | 2026-12-07 | 60 of 60 | 25.0 | $0.2200 |
| Bright Data, ReefAPI, Scrapingdog | not offered | | | | | | | |

The same sales, seen by two APIs (matched by item number):

| Two APIs | Sold items both returned | Same sale date | Same price |
|---|---|---|---|
| lobstr.io and Apify (caffein.dev) | 99 | 98 | 97 |
| lobstr.io and Apify (memo23) | 60 | 59 | 59 |
| Apify (caffein.dev) and Apify (memo23) | 58 | 58 | 58 |

### What each API bills, at its entry plan's list price (read on 23 December 2026)

| API | Billed | Entry paid plan | Per 1,000 searches |
|---|---|---|---|
| lobstr.io | 1 credit a search (20 for sold listings), a seller or a feedback page, 2 a listing | Starter, $20 a month for 10,000 credits | $2.00 |
| SerpApi | 1 search a call | Starter, $25 a month for 1,000 searches | $25.00 |
| SearchApi | 1 search a call | Developer, $40 a month for 10,000 searches | $4.00 |
| ScraperAPI | 5 credits an eBay call | Hobby, $49 a month for 100,000 credits | $2.45 |
| Bright Data | a record, here a listing | pay as you go, $1.50 per 1,000 records | $90.00 at 60 records a search |
| Apify (caffein.dev) | a result row, $0.0035 | Apify Starter, $19 a month (BRONZE price) | no search: $3.50 per 1,000 sold rows |
| Apify (memo23) | a detailed row $0.005, a fast or sold row $0.003, a feedback $0.0005, $0.02 a run | Apify Starter, $19 a month | $320.00 at 60 detailed rows |
| ReefAPI | 1 credit a search, 2 a listing, 3 a seller | Pro, $15 a month for 10,000 credits | $1.50 |
| Scrapingdog | 5 credits an eBay call | Lite, $40 a month for 200,000 credits | $1.00 |

Per listing returned, lobstr.io costs $0.010 per 1,000 (207 listings a call, 200 of them not sponsored), against
$0.017 (Scrapingdog), $0.025 (ReefAPI) and $0.041 (ScraperAPI) at their default 60. Per sold listing, $0.20 per 1,000
on lobstr.io (20 credits for 200), $3.50 on caffein.dev, $3.67 on memo23. A whole listing (B) costs $4.00 per
1,000 on lobstr.io, against $1.00 (Scrapingdog) to $25.00 (SerpApi). The calls in these tables cost $1.99 at these
list prices.

## Notes from the run

- **Sold listings.** eBay shows sold and completed searches to signed-in visitors only. SerpApi answered its former
  `show_only=Sold` with 400, "deprecated and no longer supported"; SearchApi its former `sold_listings` with 400, "As of
  July 23, 2026, eBay requires signing in to view sold and completed listings"; ScraperAPI's `show_only=sold_items`,
  still in its documentation, failed twice after 57 seconds (500, "Request failed. You will not be charged",
  suggesting `premium` or `ultra_premium`, not tried: not its default). lobstr.io and the two Apify actors returned
  sold listings, each with a sale date and a price. caffein.dev and memo23 (23 December) agree on both for every item
  they share; lobstr.io (24 December) on all but three: a listing of several units sold again on 23 December, and two
  sold from Germany and Australia, their USD price converted at another day's rate.
- **Old sales on lobstr.io's page.** Its 200 sold rows ran from 27 November to 23 December, but for five, from 30 May
  to 16 November: two $0.78 LEGO plates (positions 20 and 122 of eBay's "ended recently" order), two Millennium Falcons
  and a Saturn V. On 23 December (40 rows), one: a $0.78 LEGO plate sold on 21 June 2026, at position 8. It is a listing of
  several units that ended on 22 December, its last sale in June: eBay orders the page by the listing's end, and its
  card says "Sold Jun 21, 2026".
  caffein.dev (`daysToScrape` 30, `exactMatch` on by default) and memo23 (`soldWithinDays` 30) filter by date.
  lobstr.io counted 498 sold for the search (496 on 23 December), memo23's summary row 497.
- **ebay.de.** SerpApi, SearchApi, ScraperAPI, ReefAPI, Scrapingdog and memo23 shared 42 to 58 of their 60 listings
  with one another. On `ebay/listings/search` 1.2.0, lobstr.io's 43 shared 6 to 9 with each, its count was 192 (475 for
  SerpApi and SearchApi): it asked ebay.de for listings delivered to the United States. On 1.2.1 (19:45 UTC), its 44
  shared 41 to 44 with each of them; on 1.3.0 (24 December), its 202 hold 45 to 55 of each one's 60. On ebay.com,
  lobstr.io's 207 (1.3.0) hold 54 to 56 of the 60 of SerpApi, SearchApi, ReefAPI, Scrapingdog, memo23 and Bright Data,
  40 of ScraperAPI's; ScraperAPI's 60 shared 14 to 21 with each of the others.
- **Bright Data** reads each listing's page: 420 and 463 seconds for 60 records, not in eBay's order. Given `country`
  DE, its keyword discovery returned 60 records from www.ebay.com, priced in USD, EUR and CAD, none from ebay.de. Its
  listing record is the only one with the seller's description text. It has no sold filter (its records carry
  `is_sold` and `sold_date`), no seller profile and no feedback call.
- **Oxylabs** (left out of the tables) returns eBay's page as HTML: asked for `output` json, as its reference lists, it
  answered 400, "Json output is only supported with /json/prompt or /json/schema" (its AI parsing); at its default,
  HTML with no parsed field.
- **memo23** reads each listing's page by default (`detailedItems`): 60 detailed rows, $0.32 a search. Its rows do not
  keep eBay's order. Its listing row lists the condition, quantity, item number and category among its item specifics (21 lines).
- **Scrapingdog** read "EUR 649,95" on ebay.de as 64995.
- **ScraperAPI**'s listing answer gives the seller's feedback count and percentage, not its name, and the condition as
  eBay's long definition text. SearchApi's gives the catalog's product details (16), not the listing's item specifics.
- **Descriptions.** By default only lobstr.io and Bright Data returned the seller's description, the same two sentences
  (67 characters): lobstr.io as the seller's HTML, Bright Data as plain text; SerpApi, SearchApi, ScraperAPI,
  ReefAPI and Scrapingdog return a link to eBay's description page. ReefAPI
  (`include_description`), caffein.dev and memo23 (`includeDescription`) add it as an option, off by default. On 23
  December, lobstr.io's `ebay/listings/get` 1.0.0 returned the listing's search card (no item specifics, no
  description, one image, 1 credit); 1.1.4 read it whole for 2 credits but for "Country of Origin", which eBay adds
  itself (16 specifics of the page's 17); 1.1.5 has all 17.
- **The seller.** lobstr.io's `ebay/sellers/get` gave no feedback score where SearchApi and ReefAPI gave 892, and 529
  positive ratings over 12 months where both gave 1,371; its member-since date is a day after theirs, as eBay's app writes it (Nov 08, 2024; the website writes Nov-07-24). SerpApi's seller
  call needs a type: with `store` (omaha-bricks has a store) it gave no feedback score; with `user`, the type its
  documentation gives feedback for, it answered the same store page, with no feedback entries.
- **The whole feedback.** lobstr.io's 22 pages held 530 entries, 529 distinct (528 stated); memo23's run 524; 523 are
  in both. memo23's first 25 hold 16 automated feedbacks ("Order delivered on time with no issues"), lobstr.io's first
  25, sorted by relevance, none.
- **ReefAPI** was called on api.reefapi.com with its own key, priced at its own Pro plan; on RapidAPI the same API's
  PRO plan is $10 a month for 10,000 requests.
- **Accounts.** SerpApi, ScraperAPI, Scrapingdog and Apify ran on free plans; Apify's actors were charged at its free
  plan's prices ($1.60 in all), the tables use the Starter plan's.
