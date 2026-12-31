# API benchmarks by lobstr.io

Small, open tests of web data APIs, run by lobstr.io, which sells the same data itself. Not independent benchmarks:
each test is small enough for anyone to check it or run it again with their own keys. One folder per test, each with
its method, its code, its inputs and its measures (raw answers stay private: they hold people's names).

| Test | Date | APIs | What |
|---|---|---|---|
| [google-maps](google-maps/) | 1 December 2026 | 12, Google Places API (New) included | 4 searches, 20 places, their reviews and photos |
| [yelp](yelp/) | 6 December 2026 | 9, Yelp Places API included | a search, 20 businesses, every review of one business |
| [zillow](zillow/) | 7 December 2026 | 7 (Zillow's own APIs are invite only) | a search, 20 homes, a page of sold homes |
| [youtube](youtube/) | 8 December 2026 | 9, YouTube Data API v3 included | a search, 20 videos, their transcripts, a page of comments |
| [facebook-marketplace](facebook-marketplace/) | 10 December 2026 | 9 (Meta has no public API to read Marketplace) | a search, 3 pages, 20 listings, their sellers |
| [pinterest](pinterest/) | 13 December 2026 | 9 (Pinterest's own API reads your own pins) | a search, 3 pages, 20 pins, their images, the Less AI filter |
| [amazon](amazon/) | 17 December 2026 | 11 (Amazon's Creators API opens to Associates with sales) | a search, 3 pages, a product on amazon.com and amazon.de, every offer of a product |
| [ebay](ebay/) | 23 and 24 December 2026 | 9 (eBay's Browse API reads live listings, for partners) | a search on ebay.com and ebay.de, a listing, a seller and its feedback, sold listings |
| [linkedin](linkedin/) | 27 December 2026 | 8 (LinkedIn's own API reads the signed-in member's own profile) | 10 profiles, 3 people searches, the posts of 3 profiles, 10 company pages, 5 job searches |
| [google-trends](google-trends/) | 30 December 2026 | 6 (Google's own Trends API is an alpha for selected testers) | 2 terms compared over time, interest by state, related queries, Trending Now, each laid next to Google's own numbers |
| [indeed](indeed/) | 30 and 31 December 2026 | 6 (Indeed's partner APIs move an employer's own jobs; none searches jobs for a developer) | a job search, its page 2, a job's details, a company, and the job keys the APIs share |
| [booking](booking/) | 31 December 2026 | 7 (Booking.com's Demand API is for its affiliate partners) | a search, its page 2, one hotel for two nights, its newest reviews, the search and the reviews to their end |

## One operation, measured

The same 10 inputs on every API, one attempt per call: availability, records a call, speed, price on each API's best
public plan, and depth (how far one search pages). These are the measures behind the "Battle-tested" section of each
operation's page on lobstr.io. One engine runs them all ([engine/](engine/): how to run a test again, how to add an
operation); each folder holds its inputs, its spec (its APIs and their prices) and its results.

| Test | Date | APIs | Operation |
|---|---|---|---|
| [google-maps-places-search](google-maps-places-search/) | 27 December 2026 | 7 | a Google Maps search, places around a point |
| [youtube-videos-search](youtube-videos-search/) | 28 December 2026 (lobstr.io again on 29 December) | 7 | a YouTube search, its videos |
| [amazon-products-search](amazon-products-search/) | 28 December 2026 (lobstr.io again on 29 December) | 7 | an amazon.com search, its products |
| [zillow-homes-search](zillow-homes-search/) | 28 December 2026 | 5 | a Zillow search, homes for sale |
| [ebay-listings-search](ebay-listings-search/) | 28 December 2026 | 6 | an eBay search, its listings |

The Google Maps test lived at `lobstrio/google-maps-apis-comparison-benchmark` until 6 December 2026; GitHub sends
that address here.
