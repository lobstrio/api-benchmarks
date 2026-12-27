"""Reads raw/ and writes results/summary.json and the tables of the README: per API and job, the calls that answered,
their median time, the records a call gave, the fields filled (the same list of fields for every API, as each names
them), and the price of 1,000 records at each API's list price (read on 27/12/2026).
    python3 bench/report.py"""
import glob, json, re, statistics
from common import ROOT, INPUTS

APIS = ["lobstr", "unipile", "linkedapi", "linkup", "brightdata", "apify", "scrapingdog", "renidly"]
JOBS = {"P": INPUTS["profiles"], "S": [f"{n:02d}" for n in range(1, 4)], "T": INPUTS["posts_of"],
        "C": INPUTS["companies"], "J": [f"{n:02d}" for n in range(1, 6)]}


def answers(api, job, item):
    """Every attempt of an item, in order: its HTTP answer as saved."""
    return [json.load(open(p)) for p in sorted(glob.glob(str(ROOT / f"raw/{api}/{job}/{item}-[0-9].json")))]


def records(api, job, j):
    """The records of an answer, as a list of dicts."""
    if j is None:
        return []
    if api == "lobstr":
        return j.get("results") or [] if j.get("status") == "succeeded" else []
    if api == "linkedapi":
        c = ((j.get("result") or {}).get("completion") or {})
        d = c.get("data")
        if isinstance(d, dict) and isinstance(d.get("then"), dict) and job == "T":
            d = d["then"].get("data")
        return d if isinstance(d, list) else ([d] if isinstance(d, dict) else [])
    if api == "unipile":
        if job in ("P", "C"):
            return [j] if j.get("object") in ("UserProfile", "CompanyProfile") else []
        return j.get("data") or []
    if api == "linkup":
        d = j.get("data") or {}
        if job in ("P", "C"):
            return [d] if d else []
        return d.get({"S": "profiles", "T": "posts", "J": "jobs"}[job]) or []
    if api == "renidly":
        d = j.get("data") or {}
        return d.get("jobs") or [] if job == "J" else ([d] if d else [])
    if isinstance(j, list):
        return [r for r in j if isinstance(r, dict) and not r.get("error") and not r.get("error_code")]
    return [j] if isinstance(j, dict) and j else []


def get(r, path):
    if path.startswith("then:"):              # Linked API: a profile's sections are its child actions' answers
        for t in r.get("then") or []:
            if t.get("actionType") == path[5:]:
                return t.get("data")
        return None
    for k in path.split("."):
        if not isinstance(r, dict):
            return None
        r = r.get(k)
    return r


def filled(v):
    return v not in (None, "", [], {}) and v != 0 if not isinstance(v, bool) else True


# The same fields for every API, as each one names them (a list of paths: the first filled one counts).
FIELDS = {
    "P": {
        "name": {"lobstr": ["full_name"], "unipile": ["display_name"], "linkedapi": ["name"], "linkup": ["first_name"]},
        "headline": {"lobstr": ["headline"], "unipile": ["description"], "linkedapi": ["headline"], "linkup": ["headline"]},
        "place": {"lobstr": ["location"], "unipile": ["location"], "linkedapi": ["location"], "linkup": ["location"]},
        "about": {"lobstr": ["about"], "unipile": ["bio"], "linkedapi": ["about"], "linkup": ["summary"]},
        "followers": {"lobstr": ["followers"], "unipile": ["followers_count"], "linkedapi": ["followersCount"]},
        "picture": {"lobstr": ["picture_url"], "unipile": ["public_picture_url"], "linkedapi": ["avatarUrl"],
                    "linkup": ["profile_picture_url"]},
        "featured": {"lobstr": ["featured"]},
        "recommendations": {"lobstr": ["recommendations.received", "recommendations.given"],
                            "unipile": ["specifics.recommendations.received", "specifics.recommendations.given"]},
        "interests": {"lobstr": ["interests"], "unipile": ["specifics.interests"]},
    },
    "C": {
        "name": {"lobstr": ["name"], "unipile": ["name"], "linkedapi": ["name"], "linkup": ["name"],
                 "brightdata": ["name"], "apify": ["name"], "scrapingdog": ["company_name"], "renidly": ["name"]},
        "description": {"lobstr": ["description"], "unipile": ["description"], "linkedapi": ["description"],
                        "linkup": ["description"], "brightdata": ["about"], "apify": ["description"],
                        "scrapingdog": ["about"]},
        "website": {"lobstr": ["website"], "unipile": ["website"], "linkedapi": ["website"], "linkup": ["websiteUrl"],
                    "brightdata": ["website"], "apify": ["website"], "scrapingdog": ["website"]},
        "industry": {"lobstr": ["industry"], "unipile": ["industry"], "linkedapi": ["industry"], "linkup": ["industry"],
                     "brightdata": ["industries"], "apify": ["industries"], "scrapingdog": ["industry"]},
        "employees on LinkedIn": {"lobstr": ["employee_count"], "unipile": ["insights.headcount"],
                                  "linkedapi": ["employeesCount"], "linkup": ["employeeCount"],
                                  "brightdata": ["employees_in_linkedin"], "apify": ["employeeCount"],
                                  "scrapingdog": ["company_size_on_linkedin"]},
        "size range": {"lobstr": ["company_size"], "unipile": ["insights.headcount_range"], "linkup": ["employeeCountRange"],
                       "brightdata": ["company_size"], "apify": ["employeeCountRange"], "scrapingdog": ["company_size"]},
        "followers": {"lobstr": ["followers"], "unipile": ["followers_count"], "linkup": ["followersCount"],
                      "brightdata": ["followers"], "apify": ["followerCount"], "scrapingdog": ["followers"]},
        "headquarters": {"lobstr": ["headquarters"], "unipile": ["locations"], "linkedapi": ["location"],
                         "linkup": ["headquarter"], "brightdata": ["headquarters"], "apify": ["locations"],
                         "scrapingdog": ["headquarters"]},
        "specialties": {"lobstr": ["specialties"], "unipile": ["fields_of_expertise"], "linkedapi": ["specialties"],
                        "brightdata": ["specialties"], "apify": ["specialities"], "scrapingdog": ["specialties"]},
        "founded": {"lobstr": ["founded_year"], "linkedapi": ["yearFounded"],
                    "brightdata": ["founded"], "apify": ["foundedOn"], "scrapingdog": ["founded"]},
        "logo": {"lobstr": ["logo_url"], "unipile": ["public_picture_url"], "linkedapi": ["logoUrl"],
                 "linkup": ["logoUrl"], "brightdata": ["logo"], "apify": ["logo"], "scrapingdog": ["profile_photo"]},
    },
    "J": {
        "title": {"lobstr": ["title"], "unipile": ["title"], "linkedapi": ["title"], "linkup": ["title"],
                  "brightdata": ["job_title"], "apify": ["title"], "scrapingdog": ["job_position"], "renidly": ["title"]},
        "company": {"lobstr": ["company.name"], "unipile": ["company.name"], "linkedapi": ["companyName"],
                    "linkup": ["company_name"], "brightdata": ["company_name"], "apify": ["companyName"],
                    "scrapingdog": ["company_name"], "renidly": ["organizationName"]},
        "place": {"lobstr": ["location"], "unipile": ["location"], "linkedapi": ["location"], "linkup": ["location"],
                  "brightdata": ["job_location"], "apify": ["location"], "scrapingdog": ["job_location"],
                  "renidly": ["location"]},
        "date posted": {"lobstr": ["posted_date"], "linkedapi": ["postedDate"], "linkup": ["listed_at"],
                        "brightdata": ["job_posted_date"], "apify": ["postedDate"], "scrapingdog": ["job_posting_date"],
                        "renidly": ["listedAt"]},
        "link": {"lobstr": ["url"], "unipile": ["url"], "linkedapi": ["jobUrl"], "linkup": ["job_url"],
                 "brightdata": ["url"], "apify": ["url"], "scrapingdog": ["job_link"], "renidly": ["url"]},
        "description": {"brightdata": ["job_summary"], "apify": ["description"]},
        "salary": {"linkedapi": ["salary"], "linkup": ["salary_text"], "brightdata": ["job_base_pay_range"],
                   "apify": ["salary"]},
        "applicants": {"brightdata": ["job_num_applicants"], "apify": ["applicationsCount"]},
        "seniority": {"brightdata": ["job_seniority_level"], "apify": ["experienceLevel"]},
    },
    "S": {
        "name": {"lobstr": ["full_name"], "unipile": ["display_name"], "linkedapi": ["name"], "linkup": ["name"]},
        "headline": {"lobstr": ["headline"], "unipile": ["headline"], "linkedapi": ["headline"], "linkup": ["job_title"]},
        "place": {"lobstr": ["location"], "unipile": ["location"], "linkedapi": ["location"], "linkup": ["location"]},
        "profile link": {"lobstr": ["url"], "unipile": ["profile_url"], "linkedapi": ["publicUrl"],
                         "linkup": ["profile_url"]},
        "degree": {"lobstr": ["degree"], "unipile": ["network_distance"], "linkedapi": ["viewerState.connectionDegree"],
                   "linkup": ["connection_level"]},
        "picture": {"lobstr": ["picture_url"], "unipile": ["public_picture_url"], "linkedapi": ["avatarUrl"],
                    "linkup": ["profile_picture"]},
    },
    "T": {
        "text": {"lobstr": ["text", "reshared.text"], "unipile": ["text"], "linkedapi": ["text"], "linkup": ["text"]},
        "date": {"lobstr": ["posted_at"], "unipile": ["created_at"], "linkedapi": ["time"], "linkup": ["published_at"]},
        "reactions": {"lobstr": ["reactions"], "unipile": ["reactions_counter"], "linkedapi": ["reactionsCount"],
                      "linkup": ["numLikes"]},
        "reactions by type": {"lobstr": ["reactions_by_type"], "unipile": ["reactions_counter"], "linkup": ["reactions"]},
        "comments": {"lobstr": ["comments"], "unipile": ["comments_counter"], "linkedapi": ["commentsCount"],
                     "linkup": ["numComments"]},
        "reposts": {"lobstr": ["reposts"], "unipile": ["reposts_counter"], "linkedapi": ["repostsCount"],
                    "linkup": ["numShares"]},
        "link": {"lobstr": ["url"], "unipile": ["share_url"], "linkedapi": ["url"], "linkup": ["shareUrl"]},
    },
}

# A profile's lists, counted: what each API gives of the same 10 profiles.
LISTS = {
    "positions": {"lobstr": "experience", "unipile": "specifics.experience",
                  "linkedapi": "then:st.retrievePersonExperience", "linkup": "experience"},
    "schools": {"lobstr": "education", "unipile": "specifics.education",
                "linkedapi": "then:st.retrievePersonEducation", "linkup": "education"},
    "skills": {"lobstr": "skills", "unipile": "specifics.skills", "linkedapi": "then:st.retrievePersonSkills",
               "linkup": "skills"},
    "languages": {"lobstr": "languages", "unipile": "specifics.languages",
                  "linkedapi": "then:st.retrievePersonLanguages"},
    "certifications": {"lobstr": "certifications", "unipile": "specifics.certifications"},
}

# Where each search's jobs must be (a job's place, as the API writes it).
STATES = ("AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK "
          "OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC").split()
US = re.compile(r"United States|\b(" + "|".join(STATES) + r")\b|Remote|Metropolitan Area|Bay Area|Greater [A-Z][a-z]+ Area")
PLACES = {"01": re.compile(r"New York|\bNY\b|\bNJ\b|New Jersey|\bCT\b|Connecticut"), "02": US,
          "03": re.compile(r"Texas|\bTX\b"), "04": re.compile(r"San Francisco|Bay Area|\bCA\b|California"),
          "05": re.compile(r"Chicago|Illinois|\bIL\b")}


# Dollars for one call of each job, at the list price of each API's entry paid plan (27/12/2026); None for a flat
# monthly price per connected account (group A), priced apart.
CREDIT = 20 / 10_000                    # lobstr.io Starter: $20 a month for 10,000 credits
SD = 40 / 200_000                       # Scrapingdog Lite: $40 for 200,000 credits
PER_CALL = {
    ("lobstr", "P"): CREDIT, ("lobstr", "S"): CREDIT, ("lobstr", "T"): CREDIT, ("lobstr", "C"): CREDIT,
    ("lobstr", "J"): CREDIT,
    ("scrapingdog", "J"): 5 * SD, ("scrapingdog", "C"): 10 * SD,
    ("renidly", "J"): 2 * 8.33 / 1000,  # Hobby: $8.33 per 1,000 credits, 2 credits a search
}
PER_RECORD = {("brightdata", "C"): 1.5 / 1000, ("brightdata", "J"): 1.5 / 1000,  # pay as you go
              ("apify", "C"): 0.004, ("apify", "J"): 0.00036}                     # Starter (BRONZE) tier
PER_RUN = {("apify", "C"): 0.00005, ("apify", "J"): 0.0009}                       # actor start
MONTHLY = {"unipile": "49 EUR (about $55) a month for up to 10 connected accounts",
           "linkup": "$55 a month for up to 15 connected accounts",
           "linkedapi": "$99 a month per account ($70 billed yearly)"}


def summary():
    out = {}
    for job, items in JOBS.items():
        for api in APIS:
            tries, good, secs, recs, recs_by_item = 0, 0, [], [], []
            for item in items:
                atts = answers(api, job, item)
                if not atts:
                    continue
                tries += 1
                a = atts[-1]
                rs = records(api, job, a.get("json")) if a.get("status") in (200, 201) else []
                recs_by_item.append(rs)
                if rs:
                    good += 1
                    secs.append(a.get("seconds"))
                    recs.append(rs)
            if not tries:
                continue
            flat = [r for rs in recs for r in rs]
            fields = {}
            for name, by_api in FIELDS.get(job, {}).items():
                paths = by_api.get(api)
                if not paths:
                    fields[name] = None                # not offered by this API
                    continue
                fields[name] = round(sum(1 for r in flat if any(filled(get(r, p)) for p in paths)) / len(flat), 2) \
                    if flat else 0
            n = len(flat)
            extra = {}
            if job == "P":
                for name, by_api in LISTS.items():
                    path = by_api.get(api)
                    extra[name] = None if not path else sum(len(get(r, path) or []) for r in flat)
            if job == "J":
                paths = FIELDS["J"]["place"].get(api, [])
                ok_place = sum(1 for item, rs in zip([i for i in items if answers(api, job, i)], recs_by_item)
                               for r in rs if PLACES[item].search(str(next((get(r, p) for p in paths), "")) or ""))
                extra["in the place asked"] = round(ok_place / n, 2) if n else 0
            per_k = None
            if (api, job) in PER_CALL and n:
                per_k = PER_CALL[(api, job)] * good / n * 1000
            elif (api, job) in PER_RECORD and n:
                per_k = (PER_RECORD[(api, job)] * n + PER_RUN.get((api, job), 0) * good) / n * 1000
            out[f"{api}/{job}"] = {"items": len(items), "attempted": tries, "answered": good, "median_s": statistics.median(secs) if secs else None,
                                   "records": n, "per_call": (round(n / good, 1) if n % good else n // good) if good else 0,
                                   "usd_per_1000": round(per_k, 2) if per_k is not None else MONTHLY.get(api),
                                   "fields": fields, **({"counts": extra} if extra else {})}
    (ROOT / "results" / "summary.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__" and len(__import__("sys").argv) == 1:
    s = summary()
    for job in JOBS:
        print(f"\n== {job}")
        for api in APIS:
            v = s.get(f"{api}/{job}")
            if v:
                f = " ".join(f"{k[:10]}={'-' if x is None else x}" for k, x in v["fields"].items())
                print(f"{api:11} {v['answered']}/{v['items']} med {v['median_s']}s  {v['per_call']}/call  "
                      f"${v['usd_per_1000'] if not isinstance(v['usd_per_1000'], str) else 'flat'}/1k | {f}"
                      + (f" || {v['counts']}" if v.get("counts") else ""))


NAMES = {"lobstr": "lobstr.io", "unipile": "Unipile", "linkedapi": "Linked API", "linkup": "LinkupAPI",
         "brightdata": "Bright Data", "apify": "Apify", "scrapingdog": "Scrapingdog", "renidly": "Renidly"}
# Group A: a flat price a month per connected LinkedIn account, for the price of one account alone (USD), and the
# profile views a day the vendor's own documentation recommends (Unipile and LinkupAPI: about 100; Linked API's guide
# gives the community's estimate, about 80 for a free account).
FLAT = {"unipile": (55, 100), "linkup": (55, 100), "linkedapi": (99, 100)}


def money(x):
    return "" if x is None else (f"${x:,.2f}" if x >= 0.1 else f"${x:.3f}")


def tables(s):
    """The README's tables, from summary.json."""
    out = []
    def row(*cells):
        out.append("| " + " | ".join(str(c) for c in cells) + " |")
    def price(api, job):
        v = s[f"{api}/{job}"]["usd_per_1000"]
        if api in FLAT:
            usd, a_day = FLAT[api]
            if job != "P":
                return "in the flat price"
            return f"{money(usd / (a_day * 30) * 1000)} (flat price, {a_day} a day)"
        return money(v) if v is not None else "not priced"
    for job, title, unit in (("P", "Profiles (10, read with one connected account)", "profiles"),
                             ("S", "People searches (3, the first page)", "people"),
                             ("T", "Posts of a profile (3 profiles, the first call)", "posts"),
                             ("C", "Company pages (10)", "companies"),
                             ("J", "Job searches (5, the first page)", "jobs")):
        out += ["", f"### {title}", ""]
        apis = [a for a in APIS if f"{a}/{job}" in s]
        fields = list(FIELDS.get(job, {}))
        head = ["API", "Answered", "Median seconds", f"{unit.capitalize()} a call"]
        if job == "P":
            head += [k.capitalize() for k in LISTS]
        if job == "J":
            head += ["In the place asked"]
        head += [f"Fields given (of {len(fields)})", f"Per 1,000 {unit}"]
        row(*head)
        row(*["---"] * len(head))
        for api in apis:
            v = s[f"{api}/{job}"]
            cells = [NAMES[api], f"{v['answered']} of {v['items']}",
                     "" if v["median_s"] is None else f"{v['median_s']:.1f}", v["per_call"]]
            if job == "P":
                cells += ["not offered" if v["counts"][k] is None else v["counts"][k] for k in LISTS]
            if job == "J":
                cells += [f"{v['counts']['in the place asked']:.0%}"]
            offered = [x for x in v["fields"].values() if x is not None]
            cells += [f"{sum(1 for x in offered if x > 0)}", price(api, job)]
            row(*cells)
    return "\n".join(out)


if __name__ == "__main__" and len(__import__("sys").argv) > 1 and __import__("sys").argv[1] == "readme":
    readme = ROOT / "README.md"
    text = readme.read_text()
    start, end = "<!-- tables: python3 bench/report.py readme -->", "<!-- /tables -->"
    body = tables(json.loads((ROOT / "results" / "summary.json").read_text()))
    readme.write_text(text[:text.index(start) + len(start)] + "\n" + body + "\n" + text[text.index(end):])
