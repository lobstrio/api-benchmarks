# zillow/homes/search: 10 searches, 5 APIs (2026-12-28)

## Availability, speed, price

| API | Calls | Returned homes | Homes a call | p50 | p95 | $ per 1,000 homes |
|---|---|---|---|---|---|---|
| OpenWeb Ninja | 10 | 100.0% | 41.0 | 1.414 s | 3.245 s | 0.0183 |
| RealtyAPI | 10 | 100.0% | 187.1 | 1.604 s | 2.744 s | 0.0043 |
| HasData | 10 | 100.0% | 41.0 | 2.779 s | 3.708 s | 0.0202 |
| lobstr.io | 10 | 100.0% | 41.0 | 3.738 s | 5.567 s | 0.0122 |
| Apify | 10 | 100.0% | 41.0 | 7.338 s | 13.679 s | 1.3 |

## Depth: one search paged until the API stops, 10 pages at most

| API | homes for sale in Houston, TX | homes for sale in Boise, ID | homes for sale in ZIP code 78704 (Austin, TX) | Mean |
|---|---|---|---|---|
| OpenWeb Ninja | 410 homes, 10 calls (10 pages) | 410 homes, 10 calls (10 pages) | 238 homes, 10 calls (10 pages) | 352.7 homes, 10.0 calls |
| RealtyAPI | 1000 homes, 5 calls (no next page) | 737 homes, 4 calls (no next page) | 240 homes, 2 calls (no next page) | 659.0 homes, 3.7 calls |
| HasData | 410 homes, 10 calls (10 pages) | 410 homes, 10 calls (10 pages) | 238 homes, 6 calls (no next page) | 352.7 homes, 8.7 calls |
| lobstr.io | 410 homes, 10 calls (10 pages) | 410 homes, 10 calls (10 pages) | 238 homes, 6 calls (no next page) | 352.7 homes, 8.7 calls |
| Apify | 410 homes, 1 call (resultsLimit 410) | 410 homes, 1 call (resultsLimit 410) | 240 homes, 1 call (end of the search) | 353.3 homes, 1.0 calls |

## Prices used (best public plan, read 28 December 2026)

- OpenWeb Ninja: Mega $150 a month for 200,000 requests, 1 request a call (https://www.openwebninja.com/api/real-time-zillow-data)
- RealtyAPI: MEGA $399 a month for 500,000 requests, 1 request a call (https://www.realtyapi.io/pricing)
- HasData: Growth $249 a month billed monthly for 3,000,000 credits, 10 credits a call (https://hasdata.com/prices)
- lobstr.io: Team $500 a month for 1,000,000 credits, 1 credit a call (https://www.lobstr.io/pricing)
- Apify: Business: $0.0013 a home (one charged result each), no start fee (https://apify.com/maxcopell/zillow-scraper/pricing)

## Left out

- ZillAPI: not run: our free account had 12 credits left, and a search costs 1 credit a home (41 to 50). Its price: Monthly $5 a month, top-ups $4 per 1,000 credits, 1 credit a home (https://zillapi.com/pricing).
