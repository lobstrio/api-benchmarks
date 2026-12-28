# Amazon APIs compared: a quick test (17 December 2026)

Run by lobstr.io, which sells Amazon data itself. This is not an independent benchmark: it is a small, open test, so
that anyone can check it or run it again with their own keys.

**Who**: 11 APIs that read Amazon: lobstr.io, Rainforest API, ScraperAPI, Scrapingdog, SerpApi, ScrapingBee, Oxylabs,
DataForSEO, Bright Data, Apify (`junglee/amazon-crawler`, "Amazon Product Scraper", the most used Amazon actor in
Apify Store) and RapidAPI's "Real-Time Amazon Data" by letscrape. lobstr.io was called through its public API like the
others. Amazon's own Creators API was not: it opens to Amazon Associates with at least 10 qualifying sales in the past
30 days, and gives search, items, variations and browse nodes, no sellers' offers.

**What it is**: the same four jobs asked of each API, one attempt per call, on 17 December 2026, from one computer.
One search and one product do not rank anyone: read the tables as what each API returned that day, not as a score.

**What it is not**: a measure of success rates, of relevance or of speed under load.

## Method

- **Search** (`inputs.json`): "wireless earbuds" on amazon.com, pages 1, 2 and 3, Amazon's default order. Bright
  Data, DataForSEO and Apify read several pages in one call: they were asked for 3 pages in that call.
- **A product**: Atomic Habits (ASIN 0735211299) on amazon.com, then the same ASIN on amazon.de.
- **Every offer**: the sellers' offers of Atomic Habits on amazon.com (167 on Amazon's counter that day), page after
  page until a page brings nothing new, or 20 calls. ScraperAPI, Scrapingdog, SerpApi (`other_sellers`), ScrapingBee
  (`/amazon/pricing`), DataForSEO and Bright Data have one call for a product's offers, without pages; Apify reads them
  with `maxOffers: 200`.
- **APIs**: each called as its own documentation says (`bench/vendors.py`, one class per API), with default settings
  unless noted there. Asynchronous APIs (Apify, Bright Data) are polled; their time runs from the request to the data.
- **Counting** (`bench/parse.py`, `bench/facts.py`): a search's products as each API lists them, organic and flagged
  sponsored apart, each ASIN once over the 3 pages; a product's 13 facts as Amazon's page showed them (title, author,
  price, list price, rating, ratings count, best sellers rank, publisher, ISBN-13, the Kindle edition's ASIN, the
  offers count, "Customers say", the description), each looked for as a value anywhere in the answer; on amazon.de,
  its title, a price in euros, its rating (4.7) and its ratings count; offers as listed, a page that repeats the one
  before counted once.
- **Prices** (`bench/report.py`): the list price of each API's entry paid plan, read on 17 December 2026, applied to
  the calls that answered; DataForSEO's answers state their own cost, which is used. lobstr.io's price went down
  to 1 credit a call at 20:43 UTC that day, after the run (3 credits a product or a search page before): its calls
  are priced at 1 credit, $0.002 on Starter.
- **Raw answers** stay private (they hold sellers' names); `results/` holds only the measures.

## Results

### One product, amazon.com (Atomic Habits, 0735211299)

| API | Facts found (of 13) | Missing | Seconds | Cost |
|---|---|---|---|---|
| lobstr.io | 13 | none | 11.143 | $0.0020 |
| RapidAPI (Real-Time Amazon Data) | 13 | none | 31.975 | $0.0025 |
| Rainforest API | 12 | customers say | 6.092 | $0.0360 |
| SerpApi | 12 | offers count | 7.279 | $0.0250 |
| ScrapingBee | 12 | customers say | 4.342 | $0.0009 |
| Oxylabs | 12 | customers say | 8.401 | $0.0005 |
| Scrapingdog | 11 | other formats, offers count | 4.866 | $0.0002 |
| Bright Data | 11 | list price, offers count | 10.284 | $0.0015 |
| Apify (junglee/amazon-crawler) | 11 | other formats, offers count | 8.097 | $0.0040 |
| ScraperAPI | 10 | offers count, customers say, description | 3.849 | $0.0024 |
| DataForSEO | 8 | price, list price, other formats, offers count, customers say | 16.723 | $0.0050 |

### The same product, amazon.de

| API | Facts found: title, price in euros, rating, ratings count (of 4) | Seconds | Cost |
|---|---|---|---|
| lobstr.io | 4 | 4.631 | $0.0020 |
| Rainforest API | 4 | 4.839 | $0.0360 |
| ScraperAPI | 4 | 3.442 | $0.0024 |
| Scrapingdog | 4 | 3.873 | $0.0002 |
| SerpApi | 4 | 3.818 | $0.0250 |
| ScrapingBee | 4 | 2.996 | $0.0009 |
| Oxylabs | 4 | 2.522 | $0.0005 |
| DataForSEO | 4 | 10.731 | $0.0050 |
| Bright Data | 4 | 8.934 | $0.0015 |
| Apify (junglee/amazon-crawler) | 4 | 8.667 | $0.0040 |
| RapidAPI (Real-Time Amazon Data) | 4 | 6.724 | $0.0025 |

### Search, "wireless earbuds", 3 pages

| API | Organic per page | Sponsored per page | Organic, 3 pages | Calls | Seconds | Cost | Per 1,000 organic |
|---|---|---|---|---|---|---|---|
| Scrapingdog | 16 / 16 / 16 | 16 / 14 / 5 | 44 | 3 | 9.6 | $0.0006 | $0.01 |
| Oxylabs | 17 / 16 / 16 | 10 / 12 / 14 | 45 | 3 | 7.2 | $0.0015 | $0.03 |
| ScrapingBee | 17 / 16 / 16 | 21 / 17 / 10 | 49 | 3 | 8.0 | $0.0029 | $0.06 |
| DataForSEO | 53 | 7 | 53 | 1 | 50.0 | $0.0066 | $0.12 |
| lobstr.io (run again 28 Dec 2026) | 16 / 16 / 16 | 13 / 17 / 10 | 48 | 3 | 14.2 | $0.0060 | $0.12 |
| ScraperAPI | 18 / 21 / 17 | 0 / 0 / 0 | 47 | 3 | 7.0 | $0.0073 | $0.16 |
| RapidAPI (Real-Time Amazon Data) | 16 / 16 / 16 | 0 / 0 / 0 | 47 | 3 | 7.1 | $0.0075 | $0.16 |
| SerpApi | 16 / 16 / 16 | 0 / 0 / 0 | 48 | 3 | 6.2 | $0.0750 | $1.56 |
| Rainforest API | 16 / 16 / 16 | 18 / 30 / 30 | 43 | 3 | 15.2 | $0.1080 | $2.51 |
| Bright Data | 48 | 43 | 48 | 1 | 104.2 | $0.1410 | $2.94 |
| Apify (junglee/amazon-crawler) | 43 | 0 | 43 | 1 | 12.0 | $0.1720 | $4.00 |

### Every offer of Atomic Habits on amazon.com

| API | Offers | Calls | Seconds | Cost |
|---|---|---|---|---|
| lobstr.io | 167 | 17 | 52.7 | $0.0340 |
| Rainforest API | 167 | 18 | 42.2 | $0.6480 |
| Oxylabs | 167 | 18 | 50.8 | $0.0090 |
| Apify (junglee/amazon-crawler) | 167 | 1 | 17.6 | $0.0040 |
| RapidAPI (Real-Time Amazon Data) | 165 | 18 | 120.4 | $0.0450 |
| DataForSEO | 101 | 1 | 63.0 | $0.0033 |
| ScraperAPI | 11 | 1 | 3.3 | $0.0024 |
| Scrapingdog | 11 | 1 | 2.2 | $0.0002 |
| SerpApi | 10 | 1 | 18.8 | $0.0250 |
| ScrapingBee | 10 | 1 | 2.6 | $0.0009 |
| Bright Data | 10 | 1 | 35.2 | $0.0015 |

## Notes from the run

- RapidAPI's product answer is the only one that holds reviews: 10, "Reviewed in the United States". The 10 others
  hold none for this book on amazon.com.
- lobstr.io's search pages held 14 organic products on 17 December; the others 16, ScraperAPI 17 to 21. Its search ran
  again on 28 December 2026 (amazon/products/search 2.0.2): 16 a page, as Amazon lists this search; 48 on a search
  Amazon shows as a grid. SerpApi, ScraperAPI, RapidAPI and Apify flag no product as sponsored.
- The products differ from one API to the next: of Apify's 43, 27 were on SerpApi's three pages.
- lobstr.io, Oxylabs, Rainforest API and Apify returned the 167 offers; RapidAPI 165; DataForSEO 101 in one call. The
  one-call offers of ScraperAPI, Scrapingdog, SerpApi, ScrapingBee and Bright Data hold 10 or 11.
- Oxylabs answered pages 18 to 20 of the offers with page 17's 7 offers again; the run stops at the first repeat.
- DataForSEO's `amazon/asin` answer gives a price range (17.91 to 27), not the buy box's price.
- Bright Data's search took one call of 104 seconds for its 3 pages; Apify's, 12 seconds.
- Rainforest API's Hobbyist plan, read again on 18 December 2026: $18 a month, billed yearly, for 500 credits (its page shows no monthly price for it). Its calls are priced at that rate.
