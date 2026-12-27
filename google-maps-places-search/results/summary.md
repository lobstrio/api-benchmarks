# google_maps/places/search: 100 searches, 4 APIs

## Availability, speed, price

| API | Calls | Returned places | Places a call | p50 | p95 | $ per 1,000 places |
|---|---|---|---|---|---|---|
| google | 100 | 100.0% | 20.0 | 0.612 s | 0.753 s | 1.797 |
| lobstr | 100 | 100.0% | 20.0 | 0.976 s | 1.266 s | 0.1 |
| serpapi | 100 | 100.0% | 20.0 | 1.04 s | 2.458 s | 1.25 |
| apify | 97 | 100.0% | 20 | 12.468 s | 87.982 s | 3.003 |

## Where the places are

| API | Median distance to the point | Within 15 km | Also found by 2 others |
|---|---|---|---|
| google | 1.9 km | 99.0% | 44.8% |
| lobstr | 2.1 km | 99.0% | 50.4% |
| serpapi | 3.1 km | 99.4% | 46.5% |
| apify | 1.8 km | 100.0% | 32.3% |

## Fields filled (share of places)

| API | name | categories | address | coordinates | phone | website | rating | hours |
|---|---|---|---|---|---|---|---|---|
| google | 100.0% | 100.0% | 100.0% | 100.0% | 94.5% | 93.1% | 99.4% | 99.1% |
| lobstr | 100.0% | 100.0% | 97.7% | 100.0% | 94.5% | 91.0% | 99.4% | 97.8% |
| serpapi | 100.0% | 100.0% | 98.8% | 100.0% | 95.2% | 92.9% | 99.8% | 98.6% |
| apify | 100.0% | 100.0% | 99.6% | 100.0% | 91.1% | 85.3% | 93.2% | 91.1% |

## Against Google's own Places API (places Google also returned)

| API | Places checked | Phone | Website | Rating | Review count |
|---|---|---|---|---|---|
| lobstr | 1011 | 100.0% | 100.0% | 100.0% | 100.0% |
| serpapi | 952 | 100.0% | 100.0% | 100.0% | 100.0% |
| apify | 589 | 99.8% | 100.0% | 100.0% | 100.0% |

## Prices used

- google: Text Search Enterprise, $35 per 1,000 calls (https://developers.google.com/maps/billing-and-pricing/pricing)
- lobstr: Starter $20 for 10,000 credits, 1 credit a call (https://www.lobstr.io/pricing)
- serpapi: Starter $25 for 1,000 searches, 1 search a call (https://serpapi.com/pricing)
- apify: Starter: $0.003 a place scraped, plus $0.00005 a run (https://apify.com/compass/crawler-google-places)
