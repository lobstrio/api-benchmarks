# Notes taken during the run (27/12/2026)

- Renidly J: every search answered 200, but the place was not applied: `locations=103644278` (the United States,
  the example of Renidly's own spec) returned 10 jobs in Paris on a check call (raw/renidly/J/check-02-url.json, the
  URL sent is in it). Texas returned Brittany, Chicago returned Milan, New York returned Mississippi.
- Renidly C: resolve-slug answered (microsoft = 1035), then organization/enrich answered 403 "This is a premium
  endpoint. You need to have a paid plan to access it." The 9 other companies hit the free tier's limit, 429 "7
  requests per minute": not attempted again, the endpoint needs a paid plan.
- Scrapingdog C: 10 credits a company page, measured (35 used after 5 job searches and microsoft); the free 100 credits cover the 5 searches and 7 of the 10 companies (microsoft to stripe).
- Unipile T, attempt 1: 400 "Invalid User ID", our error (the script sent no internal id: Unipile v2 names it `id`, not `provider_id`); attempt 2 with the `id` of Unipile's own P answer.
- lobstr.io P: first run on linkedin/profiles/get 1.2.1 (schools empty with this account, fixed in 1.3.0, platform #976, deployed git-36d68db0 at 13:53 UTC); its answers kept in raw/lobstr/P-1.2.1, P run again on 1.3.0.
