# Results, 10 December 2026

## A search: "honda civic" in New York, the first page

|  | lobstr.io | Apify | Apify, curious_coder | Bright Data | ScrapeCreators | SociaVault | SearchApi | SerpApi | SocialAPIs | CaptAPI |
|---|---|---|---|---|---|---|---|---|---|---|
| seconds | 7.2 | 15.1 | 26.4 | 434.2 | 2.7 | 4.0 | 2.4 | 3.7 | 10.3 | 6.0 |
| listings | 11 | 24 | 25 | 24 | 14 | 14 | 11 | 24 | 14 | 11 |
| link | 11 | 24 | 25 | 24 | 14 | 14 | 11 | 24 | 14 | 11 |
| title | 11 | 24 | 25 | 24 | 14 | 14 | 11 | 24 | 14 | 11 |
| price | 11 | 24 | 25 | 24 | 14 | 14 | 11 | 24 | 14 | 11 |
| city | 11 | 24 | 25 | 24 | 14 | 14 | 11 | 24 | 14 | 11 |
| date listed | 11 | 0 | 25 | 24 | 14 | 14 | 11 | 24 | 0 | 11 |
| photo | 11 | 24 | 25 | 24 | 14 | 14 | 11 | 24 | 14 | 11 |
| seller name | 11 | 24 | 25 | 0 | 0 | 0 | 0 | 24 | 14 | 11 |
| seller id | 11 | 24 | 25 | 24 | 0 | 0 | 0 | 24 | 14 | 11 |
| sold or pending | 11 | 24 | 25 | 24 | 14 | 14 | 11 | 0 | 14 | 11 |
| delivery | 11 | 24 | 25 | 0 | 14 | 14 | 11 | 24 | 14 | 11 |
| mileage | 10 | 20 | 25 | 21 | 13 | 13 | 0 | 24 | 13 | 0 |
| category | 11 | 24 | 25 | 0 | 14 | 14 | 11 | 24 | 14 | 11 |

A field's row: how many of the page's listings hold it.

## 3 search calls in a row (the APIs that page)

|  | lobstr.io | ScrapeCreators | SociaVault | SearchApi | SerpApi | SocialAPIs |
|---|---|---|---|---|---|---|
| distinct listings in 3 calls | 72 | 58 | 59 | 60 | 68 | 46 |

CaptAPI's first answer had no next page (14 listings). Apify and Bright Data are asked for a number of listings (24) and bill each one.

## 20 listings read whole

|  | lobstr.io | Apify, curious_coder | Bright Data | ScrapeCreators | SociaVault | SearchApi | SocialAPIs | CaptAPI |
|---|---|---|---|---|---|---|---|---|
| read | 19/20 | 20/20 | 18/20 | 17/20 | 16/20 | 20/20 | 20/20 | 5/20 |
| median seconds | 5.1 | 6.4 | 37.6 | 5.3 | 5.6 | 2.8 | 2.8 | 53.1 |
| fields held, of 21 | 21 | 20 | 12 | 18 | 18 | 19 | 20 | 15 |
| title | 19 | 20 | 18 | 17 | 16 | 20 | 20 | 5 |
| price | 19 | 20 | 18 | 17 | 16 | 20 | 20 | 5 |
| city | 19 | 20 | 18 | 17 | 16 | 20 | 20 | 5 |
| date listed | 19 | 20 | 18 | 17 | 16 | 20 | 20 | 5 |
| photo | 19 | 20 | 18 | 17 | 16 | 20 | 20 | 5 |
| seller name | 18 | 17 | 0 | 16 | 15 | 20 | 19 | 5 |
| seller id | 18 | 17 | 18 | 16 | 15 | 0 | 19 | 5 |
| sold or pending | 19 | 20 | 18 | 17 | 16 | 20 | 20 | 5 |
| delivery | 19 | 20 | 0 | 17 | 16 | 20 | 20 | 5 |
| mileage | 17 | 20 | 17 | 15 | 14 | 18 | 18 | 0 |
| category | 19 | 20 | 0 | 17 | 16 | 20 | 20 | 5 |
| description | 19 | 20 | 18 | 17 | 16 | 20 | 20 | 5 |
| condition | 18 | 19 | 18 | 16 | 15 | 20 | 19 | 1 |
| all photos | 18 | 19 | 17 | 16 | 15 | 19 | 19 | 4 |
| coordinates | 19 | 20 | 0 | 17 | 16 | 20 | 20 | 5 |
| car make | 18 | 20 | 0 | 0 | 0 | 19 | 20 | 0 |
| car model | 18 | 19 | 0 | 0 | 0 | 19 | 19 | 0 |
| transmission | 17 | 18 | 17 | 15 | 14 | 18 | 18 | 0 |
| seller joined | 18 | 17 | 0 | 16 | 15 | 20 | 19 | 5 |
| seller rating | 4 | 3 | 0 | 2 | 3 | 4 | 4 | 0 |
| seller review text | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

A field's row: how many of the listings read hold it. Seller rating: only sellers with public ratings have one (4 of the 20 listings).

## The sellers of the 20 listings

- lobstr.io sellers/get (a connected Facebook account made outside the EU): 19 of 19 (one listing failed on its read, so its seller was not asked); median 3.4 seconds.
- lobstr.io reviews/list: 2 lists, 16 ratings; 17 answered reviews_private (a seller under 5 ratings, free).
- SocialAPIs /seller: 0 of 19, each FAILED_TO_FETCH_SELLER_DETAILS (HTTP 203), 19 credits billed.
- The other APIs have no seller call.

## Dollars per 1,000, entry paid plan

|  | plan | listings a search call | searched | read whole | sellers |
|---|---|---|---|---|---|
| lobstr.io | Starter, $2 per 1,000 credits; 1 credit a call | 24.0 | $0.08 | $2.00 | $2.00 |
| Apify | Starter $19/mo; $0.005 a listing, $0.005 more with details | 24 | $5.00 | $10.00 | - |
| Apify, curious_coder | any plan; $0.0005 a listing, $0.001 more with details | 25 | $1.50 | $1.50 | - |
| Bright Data | pay as you go, $1.50 per 1,000 records | 24 | $1.50 | $1.50 | - |
| ScrapeCreators | Freelance $47 for 25,000 credits; 1 credit a call | 19.3 | $0.10 | $1.88 | - |
| SociaVault | Starter $29 for 6,000 credits; 1 credit a call | 19.7 | $0.25 | $4.83 | - |
| SearchApi | Developer $40/mo for 10,000 searches | 20.0 | $0.20 | $4.00 | - |
| SerpApi | Starter $25/mo for 1,000 searches | 22.7 | $1.10 | - | - |
| SocialAPIs | Pro $4.99/mo for 1,500 credits; 1 credit a call | 15.3 | $0.22 | $3.33 | $3.33 |
| CaptAPI | Basic $9/mo for 2,000 credits; 2 credits a call | 14.0 | $0.64 | $9.00 | - |
