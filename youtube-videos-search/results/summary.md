# youtube/videos/search: 10 searches, 7 APIs (2026-12-28)

| API | Calls | Returned videos | Videos a call | p50 | p95 | $ per 1,000 videos | Depth: videos (calls) |
|---|---|---|---|---|---|---|---|
| google | 10 | 100.0% | 19.8 | 0.528 s | 0.722 s | no paid plan | 156.0 (10.0) |
| searchapi | 10 | 100.0% | 17.8 | 1.506 s | 5.754 s | 0.0562 | 154.0 (10.0) |
| serpapi | 10 | 100.0% | 17.2 | 2.275 s | 3.657 s | 0.1142 | 115.7 (10.0) |
| lobstr | 10 | 100.0% | 19.4 | 2.413 s | 2.859 s | 0.0258 | 139.3 (10.0) |
| supadata | 10 | 100.0% | 17.5 | 2.612 s | 4.068 s | 0.0513 | 109.3 (10.0) |
| transcriptapi | 10 | 100.0% | 20.0 | 3.034 s | 9.302 s | 0.125 | 114.0 (7.0) |
| apify | 10 | 100.0% | 20.0 | 74.524 s | 100.63 s | 2.4 | not measured |

Videos: the search's video results, each API's main list, distinct by id. Beside them, a call of SerpApi, SearchApi or lobstr.io also returns the page's Shorts shelves (shorts a call, mean: searchapi 23.5, serpapi 23.8, lobstr 24.9), not counted.

Depth: "how to start a podcast", "email marketing tips", "home workout for beginners", paged until the API stops or 10 pages. Apify's depth not measured: our free Apify credit ran out.

## Prices used (read 2026-12-28)

- google: No paid plan: a free quota of 10,000 units a day, 100 units a search call; more quota through Google's quota audit, free (https://developers.google.com/youtube/v3/determine_quota_cost)
- searchapi: Octo 5M $5,000 a month for 5,000,000 searches, 1 search a call (https://www.searchapi.io/pricing)
- serpapi: Cloud 54M $106,050 a month for 54,000,000 searches, 1 search a call (https://serpapi.com/pricing)
- lobstr: Team $500 a month for 1,000,000 credits, 1 credit a call (https://www.lobstr.io/pricing)
- supadata: Supa $897 a month billed monthly for 1,000,000 credits, 1 credit a search page (https://supadata.ai/pricing)
- transcriptapi: Monthly $5 a month for 1,000 credits, then top-ups at $2.50 per 1,000 credits, 1 credit a search page (https://transcriptapi.com/pricing)
- apify: Business: $0.0024 a video (streamers/youtube-scraper, pay per video, no run fee) (https://apify.com/streamers/youtube-scraper)
