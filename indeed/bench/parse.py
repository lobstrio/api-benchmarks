"""Each API's records for a job, under the same names for every API (FIELDS):
- jobs 1 and 2, one record per job of the search: job_key (Indeed's 16-character jk), title, company, location,
  salary, date_posted, job_type, description (the full text or the snippet), url, and sponsored (not counted);
- job 3, the job: the same, plus full_description (the whole text, not the snippet), benefits, apply_link;
- job 4, the company: name, rating, review_count, reviews_text (the text of at least one review).
A field counts as given when one record of the API's answer holds a value."""
import re

JOB = ["job_key", "title", "company", "location", "salary", "date_posted", "job_type", "description", "url"]
FIELDS = {"1": JOB, "2": JOB, "3": JOB + ["full_description", "benefits", "apply_link"],
          "4": ["name", "rating", "review_count", "reviews_text"]}
# The shortest text counted as a job's whole description (a search's snippet is one to three lines).
FULL = 400


def g(d, *paths):
    """The first value found at one of the dotted paths ("a.b.0.c"), None when none holds one."""
    for p in paths:
        x = d
        for part in p.split("."):
            if isinstance(x, dict):
                x = x.get(part)
            elif isinstance(x, list) and part.isdigit() and int(part) < len(x):
                x = x[int(part)]
            else:
                x = None
            if x is None:
                break
        if x not in (None, "", [], {}):
            return x
    return None


def jk(*values):
    """Indeed's job key (16 hexadecimal characters) from a key or an address."""
    for v in values:
        if not v:
            continue
        s = str(v)
        if re.fullmatch(r"[0-9a-f]{16}", s):
            return s
        m = re.search(r"[?&](?:jk|vjk)=([0-9a-f]{16})", s) or re.search(r"-([0-9a-f]{16})(?:[?/#]|$)", s)
        if m:
            return m.group(1)
    return None


def full(text):
    return text if isinstance(text, str) and len(text) >= FULL else None


def joined(v):
    """A list or a {code: label} map as one text; a text as it is."""
    if isinstance(v, dict):
        v = list(v.values())
    if isinstance(v, list):
        v = ", ".join(str(x.get("name") or x.get("label") or x) if isinstance(x, dict) else str(x) for x in v if x)
    return v or None


def place(loc):
    if isinstance(loc, dict):
        parts = [loc.get("city"), loc.get("admin1Code") or loc.get("state"), loc.get("postalCode")]
        return ", ".join(str(p) for p in parts if p) or loc.get("formatted") or loc.get("countryName")
    return loc or None


def money(s):
    if isinstance(s, dict):
        if s.get("text") or s.get("formatted"):
            return s.get("text") or s.get("formatted")
        lo, hi = s.get("min"), s.get("max")
        if lo is None and hi is None:
            return None
        unit = s.get("unitOfWork") or s.get("period") or s.get("type") or ""
        return f"{lo}-{hi} {s.get('currencyCode') or s.get('currency') or ''} {unit}".strip()
    return s or None


def records(api, job, j):
    try:
        return _records(api, job, j) or []
    except (AttributeError, TypeError, KeyError, IndexError):
        return []


def _items(j):
    """An actor's or a dataset's rows, without its error rows."""
    return [i for i in j if isinstance(i, dict) and not i.get("error")] if isinstance(j, list) else []


def _records(api, job, j):
    if api == "lobstr":  # pending: names checked against the contracts when the operations are live
        if job == "4":
            r = g(j, "result", "results.0") or {}
            return [{"name": g(r, "name"), "rating": g(r, "rating.value", "rating"),
                     "review_count": g(r, "rating.count", "reviews_count", "review_count"),
                     "reviews_text": g(r, "reviews.0.text")}] if r else []
        rs = j.get("results") or ([j["result"]] if isinstance(j.get("result"), dict) else [])
        return [{"job_key": jk(r.get("id"), r.get("url")), "title": r.get("title"),
                 "company": g(r, "company.name", "company"), "location": g(r, "location.text", "location"),
                 "salary": money(g(r, "salary", "pay")), "date_posted": g(r, "posted_date", "date_posted"),
                 "job_type": joined(g(r, "job_types", "job_type")), "description": g(r, "description", "snippet"),
                 "url": r.get("url"), "full_description": full(r.get("description")),
                 "benefits": joined(r.get("benefits")), "apply_link": g(r, "apply_url", "apply_link"),
                 "sponsored": r.get("is_sponsored")} for r in rs]

    if api == "serpapi":
        return [{"job_key": jk(r.get("job_id"), r.get("link")), "title": r.get("title"), "company": r.get("company_name"),
                 "location": r.get("location"), "salary": r.get("salary") or money(r.get("salary_range")),
                 "date_posted": r.get("posted_date") or r.get("posted_at"), "job_type": joined(r.get("job_types")),
                 "description": r.get("description") or r.get("snippet"), "url": r.get("link"),
                 "full_description": full(r.get("description")), "benefits": joined(r.get("benefits")),
                 "apply_link": r.get("apply_link"), "sponsored": bool(r.get("sponsored")), "group": r.get("group")}
                for r in j.get("jobs_results") or []]

    if api == "hasdata":
        if job == "3":  # the Job API: {"job": {...}}, its page's address in requestMetadata.url
            r = j.get("job") or {}
            u = g(j, "requestMetadata.url")
            return [{"job_key": jk(u), "title": r.get("title"), "company": r.get("company"),
                     "location": r.get("location"), "salary": money(r.get("salary")),
                     "date_posted": g(r, "isoDate", "datePosted", "date"),
                     "job_type": joined(g(r, "details.jobType", "jobType")), "description": r.get("description"),
                     "url": u, "full_description": full(r.get("description")), "benefits": joined(r.get("benefits")),
                     "apply_link": g(r, "applyUrl", "applyLink"), "sponsored": r.get("sponsored")}] if r else []
        return [{"job_key": jk(r.get("jobKey"), r.get("url")), "title": r.get("title"), "company": r.get("company"),
                 "location": r.get("location"), "salary": money(r.get("salary")),
                 "date_posted": g(r, "isoDate", "date"), "job_type": joined(r.get("details")),
                 "description": r.get("description"), "url": r.get("url"),
                 "full_description": full(r.get("description")), "benefits": joined(r.get("benefits")),
                 "apply_link": None, "sponsored": r.get("sponsored")} for r in j.get("jobs") or []]

    if api == "brightdata":
        rows = _items(j)
        if job == "4":
            return [{"name": r.get("name"), "rating": r.get("overall rating") or r.get("rating"),
                     "review_count": r.get("reviews_count"),
                     "reviews_text": g(r, "reviews.0.text", "reviews.0.review_text", "reviews.0.content",
                                       "reviews.reviews.0.text")} for r in rows]
        return [{"job_key": jk(r.get("jobid"), r.get("url")), "title": r.get("job_title"),
                 "company": r.get("company_name"), "location": r.get("location"), "salary": r.get("salary_formatted"),
                 "date_posted": r.get("date_posted_parsed") or r.get("date_posted"), "job_type": joined(r.get("job_type")),
                 "description": r.get("description_text") or r.get("description"), "url": r.get("url"),
                 "full_description": full(r.get("description_text")), "benefits": joined(r.get("benefits")),
                 "apply_link": r.get("apply_link"), "sponsored": None} for r in rows]

    if api == "apify_valig":
        return [{"job_key": jk(r.get("key"), r.get("url")), "title": r.get("title"), "company": g(r, "employer.name"),
                 "location": place(r.get("location")), "salary": money(r.get("baseSalary")),
                 "date_posted": r.get("datePublished") or r.get("dateOnIndeed"), "job_type": joined(r.get("jobTypes")),
                 "description": g(r, "description.text"), "url": r.get("url"),
                 "full_description": full(g(r, "description.text")), "benefits": joined(r.get("benefits")),
                 "apply_link": r.get("jobUrl"), "sponsored": None} for r in _items(j)]

    if api == "apify_misceres":
        rows = _items(j)
        if job == "4":
            return [{"name": g(r, "companyInfo.name", "company"),
                     "rating": g(r, "companyInfo.rating", "rating"),
                     "review_count": g(r, "companyInfo.reviewCount", "companyInfo.reviewsCount", "reviewsCount"),
                     "reviews_text": g(r, "companyInfo.reviews.0.text")} for r in rows]
        return [{"job_key": jk(r.get("id"), r.get("url")), "title": r.get("positionName"), "company": r.get("company"),
                 "location": r.get("location"), "salary": money(r.get("salary")),
                 "date_posted": r.get("postingDateParsed") or r.get("postedAt"), "job_type": joined(r.get("jobType")),
                 "description": r.get("description"), "url": r.get("url"),
                 "full_description": full(r.get("description")), "benefits": joined(r.get("benefits")),
                 "apply_link": r.get("externalApplyLink"), "sponsored": None} for r in rows]
    return []
