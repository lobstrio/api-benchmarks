# google_maps/places/search: 100 searches, 7 APIs

## Availability, speed, price

| API | Calls | Returned places | Places a call | p50 | p95 | $ per 1,000 places |
|---|---|---|---|---|---|---|
| google | 100 | 100.0% | 20.0 | 0.612 s | 0.753 s | 0.135 |
| lobstr | 100 | 100.0% | 20.0 | 0.976 s | 1.266 s | 0.025 |
| serpapi | 100 | 100.0% | 20.0 | 1.04 s | 2.458 s | 0.0982 |
| serper | 100 | 100.0% | 20.0 | 1.078 s | 1.495 s | 0.0451 |
| searchapi | 80 | 100.0% | 20.0 | 1.252 s | 2.538 s | 0.05 |
| hasdata | 100 | 100.0% | 20.0 | 1.827 s | 2.392 s | 0.0415 |
| apify | 97 | 100.0% | 20 | 12.468 s | 87.982 s | 1.5025 |

## Where the places are

| API | Median distance to the point | Within 15 km | Also found by 2 others |
|---|---|---|---|
| google | 1.9 km | 99.0% | 56.3% |
| lobstr | 2.1 km | 99.0% | 90.9% |
| serpapi | 3.1 km | 99.4% | 66.2% |
| serper | 2.2 km | 99.2% | 69.1% |
| searchapi | 2.0 km | 98.9% | 91.0% |
| hasdata | 2.1 km | 98.9% | 91.2% |
| apify | 1.8 km | 100.0% | 41.9% |

## Fields filled (share of places)

| API | name | categories | address | coordinates | phone | website | rating | hours |
|---|---|---|---|---|---|---|---|---|
| google | 100.0% | 100.0% | 100.0% | 100.0% | 94.5% | 93.1% | 99.4% | 99.1% |
| lobstr | 100.0% | 100.0% | 97.7% | 100.0% | 94.5% | 91.0% | 99.4% | 97.8% |
| serpapi | 100.0% | 100.0% | 98.8% | 100.0% | 95.2% | 92.9% | 99.8% | 98.6% |
| serper | 100.0% | 100.0% | 98.2% | 99.9% | 93.2% | 89.2% | 98.0% | 96.1% |
| searchapi | 100.0% | 100.0% | 97.7% | 99.9% | 94.1% | 90.2% | 99.3% | 97.5% |
| hasdata | 100.0% | 100.0% | 97.7% | 100.0% | 94.5% | 91.1% | 99.7% | 98.0% |
| apify | 100.0% | 100.0% | 99.6% | 100.0% | 91.1% | 85.3% | 93.2% | 91.1% |

## Against Google's own Places API (places Google also returned)

| API | Places checked | Phone | Website | Rating | Review count |
|---|---|---|---|---|---|
| lobstr | 1011 | 100.0% | 100.0% | 100.0% | 100.0% |
| serpapi | 952 | 100.0% | 100.0% | 100.0% | 100.0% |
| serper | 815 | 100.0% | 100.0% | 100.0% | 100.0% |
| searchapi | 807 | 100.0% | 100.0% | 100.0% | 100.0% |
| hasdata | 1013 | 100.0% | 100.0% | 100.0% | 100.0% |
| apify | 589 | 99.8% | 100.0% | 100.0% | 100.0% |

## Prices used

- google: Text Search Enterprise, $2.63 per 1,000 calls past 5,000,000 a month (https://developers.google.com/maps/billing-and-pricing/pricing)
- lobstr: Team $500 a month for 1,000,000 credits, 1 credit a call (https://www.lobstr.io/pricing)
- serpapi: Cloud 54M $106,050 a month for 54,000,000 searches, 1 search a call (https://serpapi.com/pricing)
- serper: Ultimate $3,750 for 12,500,000 credits, 3 credits a maps call (https://serper.dev)
- searchapi: Octo 5M $5,000 a month for 5,000,000 searches, 1 search a call (https://www.searchapi.io/pricing)
- hasdata: Growth $249 a month billed monthly for 3,000,000 credits, 10 credits a call (https://hasdata.com/prices)
- apify: Business: $0.0015 a place scraped, plus $0.00005 a run (https://apify.com/compass/crawler-google-places)
