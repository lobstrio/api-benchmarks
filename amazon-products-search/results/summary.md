# amazon/products/search: 10 searches, 7 APIs (2026-12-28)

Products: every distinct ASIN a first page lists, a result or an ad. Results: the products it lists as Amazon's results, ads left out.

## Availability, speed, price

| API | Calls | Returned products | Products a call | Results a call | p50 | p95 | $ per 1,000 products | $ per 1,000 results |
|---|---|---|---|---|---|---|---|---|
| SerpApi | 10 | 100.0% | 43.2 | 38.4 | 1.856 s | 7.179 s | 0.0455 | 0.0511 |
| HasData | 10 | 100.0% | 51.7 | 38.4 | 2.674 s | 3.146 s | 0.0161 | 0.0216 |
| Real-Time Amazon Data (RapidAPI) | 10 | 100.0% | 38.4 | 38.4 | 2.755 s | 3.756 s | 0.0104 | 0.0104 |
| ScraperAPI | 10 | 100.0% | 41.4 | 41.1 | 2.885 s | 33.015 s | 0.0111 | 0.0112 |
| Rainforest API | 10 | 100.0% | 52.8 | 38.4 | 5.77 s | 10.284 s | 0.0085 | 0.0117 |
| Apify (junglee/amazon-crawler) | 10 | 100.0% | 39.5 | 38.4 | 7.184 s | 20.374 s | 3.0 | 3.0 |
| lobstr.io | 10 | 100.0% | 27 | 14.2 | 8.187 s | 9.896 s | 0.0185 | 0.0352 |

Apify's first account ran out of free credit after 8 searches: its last 2 (office chair, dog food) ran at 16:51 UTC on a second account, about 35 minutes after the other APIs' calls.

## Depth: "wireless earbuds" on amazon.com, "air fryer" on amazon.com, "dog food" on amazon.com, paged until the API stops or 10 pages

| API | "wireless earbuds" on amazon.com | "air fryer" on amazon.com | "dog food" on amazon.com | Mean products | Mean calls |
|---|---|---|---|---|---|
| SerpApi | 160 in 10 calls | 156 in 10 calls | 314 in 7 calls | 210.0 | 9.0 |
| HasData | 151 in 10 calls | 143 in 10 calls | 293 in 8 calls | 195.7 | 9.3 |
| Real-Time Amazon Data (RapidAPI) | 157 in 10 calls | 157 in 10 calls | 300 in 8 calls | 204.7 | 9.3 |
| ScraperAPI | 143 in 10 calls | 158 in 10 calls | 271 in 7 calls | 190.7 | 9.0 |
| Rainforest API | 184 in 10 calls | 176 in 10 calls | 313 in 7 calls | 224.3 | 9.0 |
| Apify (junglee/amazon-crawler) | not measured: our free Apify credit ran out | | | | |
| lobstr.io | 213 in 10 calls | 205 in 10 calls | 213 in 10 calls | 210.3 | 10.0 |

## Prices used (read on 28 December 2026)

- SerpApi: Cloud 54M $106,050 a month for 54,000,000 searches, 1 search a call (https://serpapi.com/pricing)
- HasData: Growth $249 a month billed monthly for 3,000,000 credits (the same rate up to 20,000,000), 10 credits a call (https://hasdata.com/prices)
- Real-Time Amazon Data (RapidAPI): Real-Time Amazon Data (Mega) on RapidAPI, MEGA $2,000 a month for 5,000,000 requests, 1 request a call (https://rapidapi.com/letscrape-6bRBa3QguO5/api/real-time-amazon-data-mega/pricing)
- ScraperAPI: Advanced $1,975 a month billed monthly for 21,500,000 credits, 5 credits an Amazon call (https://www.scraperapi.com/pricing/)
- Rainforest API: Volume $9,000 a month billed monthly for 20,000,000 credits, 1 credit a search (https://trajectdata.com/pricing/rainforest-api)
- Apify (junglee/amazon-crawler): Business: $0.003 a result (pay per event, no fee per run) (https://apify.com/junglee/amazon-crawler)
- lobstr.io: Team $500 a month for 1,000,000 credits, 1 credit a call (https://www.lobstr.io/pricing)
