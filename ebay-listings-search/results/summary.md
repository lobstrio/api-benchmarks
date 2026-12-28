# ebay/listings/search: 10 searches on ebay.com, 6 APIs (2026-12-28)

| API | Calls | Returned listings | Listings a call | p50 | p95 | $ per 1,000 listings | Depth: listings (calls) |
|---|---|---|---|---|---|---|---|
| SerpApi | 10 | 100.0% | 60.0 | 1.926 s | 2.525 s | 0.0327 | 473.0 (10.0) |
| ReefAPI | 10 | 100.0% | 60.0 | 2.049 s | 3.525 s | 0.0111 | 552.0 (10.0) |
| lobstr.io | 10 | 100.0% | 212.5 | 2.697 s | 3.277 s | 0.0024 | 2104.3 (10.0) |
| SearchApi | 10 | 100.0% | 60.0 | 2.832 s | 3.605 s | 0.0167 | 528.0 (10.0) |
| Apify (memo23) | 10 | 100.0% | 60.0 | 14.79 s | 16.336 s | 3.3333 | not measured |
| ScraperAPI | 10 | 50.0% | 81.6 | 21.359 s | 56.705 s | 0.0056 | not measured |

Depth: "pokemon charizard card" on ebay.com, "honda civic brake pads" on ebay.com, "canon ae-1 film camera" on ebay.com, each paged until the API stops or 10 pages; the mean of the distinct listings reached and of the calls it took (results/depth.json).

## Prices used

- SerpApi: Cloud 54M $106,050 a month for 54,000,000 searches, 1 search a call (https://serpapi.com/pricing)
- ReefAPI: Enterprise $200 a month for 300,000 credits, 1 credit a search (https://reefapi.com/pricing)
- lobstr.io: Team $500 a month for 1,000,000 credits, 1 credit a call (https://www.lobstr.io/pricing)
- SearchApi: Octo 5M $5,000 a month for 5,000,000 searches, 1 search a call (https://www.searchapi.io/pricing)
- Apify (memo23): Business: $0.003 a listing (fast item), plus $0.02 a run (Actor start) (https://apify.com/memo23/ebay-search-scraper-ppe)
- ScraperAPI: Advanced $1,975 a month for 21,500,000 credits, 5 credits an eBay call (https://www.scraperapi.com/pricing/)
