# Results, 8 December 2026

## A search: "how to make sourdough bread", the first page

|  | YouTube Data API | lobstr.io | SerpApi | SearchApi | Supadata | TranscriptAPI | ScrapeCreators | Apify | Bright Data |
|---|---|---|---|---|---|---|---|---|---|
| seconds | 0.8 | 3.8 | 4.4 | 2.4 | 3.1 | 5.0 | 3.8 | 81.3 | 38.6 |
| videos | 20 | 20 | 15 | 20 | 19 | 20 | 20 | 20 | 20 |
| of the 20 videos below | 13 | 18 | 14 | 16 | 16 | 13 | 16 | 16 | 16 |

Shorts, ads and channels in a search answer are left out of its videos.

## 20 videos read whole: answered, median seconds, and how many hold each field

|  | YouTube Data API | lobstr.io | SerpApi | SearchApi | Supadata | TranscriptAPI | ScrapeCreators | Apify | Bright Data |
|---|---|---|---|---|---|---|---|---|---|
| answered | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 |
| median seconds | 0.2 | 3.4 | 1.8 | 1.8 | 6.6 | 3.3 | 4.4 | 13.6 | 14.4 |
| title | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 |
| description | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 |
| views | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 |
| likes | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 |
| comments | 20 | 20 | 20 | 20 | 0 | 0 | 20 | 20 | 20 |
| duration | 20 | 20 | 17 | 20 | 20 | 0 | 20 | 20 | 20 |
| published | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 |
| channel | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 | 20 |
| subscribers | 0 | 20 | 20 | 20 | 0 | 20 | 20 | 20 | 20 |
| tags | 15 | 15 | 12 | 15 | 15 | 0 | 15 | 0 | 15 |
| category | 20 | 20 | 17 | 20 | 0 | 0 | 20 | 0 | 20 |
| chapters | 0 | 20 | 20 | 20 | 0 | 0 | 20 | 0 | 9 |
| most replayed | 0 | 20 | 20 | 0 | 0 | 0 | 20 | 0 | 0 |
| transcript languages | 0 | 20 | 0 | 20 | 13 | 0 | 20 | 0 | 20 |

Tags: 15 of the 20 videos have some (YouTube's own page keywords, which one API returns for a video without tags, are not counted). Chapters: all 20 have them.

## The same 20 videos' transcripts

|  | lobstr.io | SerpApi | SearchApi | Supadata | TranscriptAPI | ScrapeCreators | Apify | Bright Data | youtube-transcript-api (library) |
|---|---|---|---|---|---|---|---|---|---|
| transcripts | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 20/20 | 19/20 | 20/20 | 19/20 |
| with each line's time | 20 | 20 | 20 | 20 | 20 | 20 | 19 | 20 | 19 |
| words, against the caption track | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| median seconds | 3.0 | 0.9 | 2.7 | 3.1 | 0.7 | 7.8 | 6.5 | 14.4 | 1.2 |

The YouTube Data API is not in this table: it lists a video's caption tracks (captions.list, 50 units),
but its captions.download answered 401 "API keys are not supported by this API. Expected OAuth2 access
token" for the 20 videos. Bright Data's transcript is a field of its video record (the 20 videos above).
The one video Apify's transcript actor and the library missed has its English track as en-US, not en.

## A page of comments of the first video (4gEoh3sk2AE)

|  | YouTube Data API | lobstr.io | SerpApi | SearchApi | ScrapeCreators | Apify | Bright Data |
|---|---|---|---|---|---|---|---|
| calls | 1 | 1 | 2 | 1 | 1 | 1 | 1 |
| seconds | 1.1 | 2.3 | 2.5 | 3.7 | 4.6 | 64.3 | 192.3 |
| comments | 20 | 20 | 20 | 20 | 20 | 20 | 1740 |
| text | 20 | 20 | 20 | 20 | 20 | 20 | 1740 |
| author | 20 | 20 | 20 | 20 | 20 | 20 | 1740 |
| likes | 20 | 20 | 17 | 20 | 20 | 20 | 1740 |
| replies | 20 | 20 | 17 | 18 | 20 | 20 | 1740 |
| date | 20 | 20 | 20 | 20 | 20 | 20 | 1740 |

SerpApi reads a video's comments from a token in its video answer: two calls. Bright Data's comments
collection returns every comment it reaches in one call (1,740 here), each billed as a record.
Supadata and TranscriptAPI have no comments endpoint.
