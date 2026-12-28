"""Counts what each API returned, job by job, with the same fields for every API, as each names them (FIELDS, read
through EXTRACT), and prices it at each API's entry paid plan:
    python3 bench/report.py           # the tables, in the terminal
    python3 bench/report.py json      # results/summary.json
A field counts as given when one record of the API's answers at least holds a value. A failed call is free. The last
attempt of an item is the one counted (a second attempt only when the first failed)."""
import json, statistics, sys
from common import ROOT, RAW, INPUTS

JOBS = {"P": "profiles", "T": "posts", "C": "comments", "H": "searches", "F": "followers"}
ITEMS = {"P": INPUTS["profiles"], "T": INPUTS["posts_of"], "C": [c["shortcode"] for c in INPUTS["comments_of"]],
         "H": INPUTS["searches"], "F": INPUTS["followers_of"]}
APIS = ["lobstr", "unipile", "apify", "brightdata", "scrapecreators", "hasdata"]  # rocketapi left out (28/12)
NAMES = {"lobstr": "lobstr.io", "unipile": "Unipile", "apify": "Apify", "brightdata": "Bright Data",
         "scrapecreators": "ScrapeCreators", "rocketapi": "RocketAPI", "hasdata": "HasData"}
FIELDS = {"P": ["name", "bio", "links", "followers", "following", "posts", "verified", "category", "picture", "highlights"],
          "T": ["link", "type", "caption", "image", "likes", "comments", "date", "pinned"],
          "C": ["id", "text", "author", "date", "likes", "replies"],
          "H": ["link", "caption", "likes", "comments", "date", "author"],
          "F": ["username", "name", "picture", "verified", "private"]}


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


def walk(x, want):
    """Every dict under x that has all the keys of `want` (RocketAPI's search answer nests its posts in sections)."""
    out = []
    if isinstance(x, dict):
        if all(k in x for k in want):
            out.append(x)
        for v in x.values():
            out += walk(v, want)
    elif isinstance(x, list):
        for v in x:
            out += walk(v, want)
    return out


def likes_of(reactions):
    if isinstance(reactions, list) and reactions:
        return sum(r.get("count") or 0 for r in reactions if isinstance(r, dict))
    return None


def body(j):
    return g(j, "response.body") or {}


# Each API's records for a job, and its fields under our names.
def records(api, job, j):
    if api == "lobstr":
        return j.get("results") or []
    if api in ("apify", "brightdata"):
        return [r for r in j if isinstance(r, dict) and not r.get("error")] if isinstance(j, list) else []
    if api == "unipile":
        return [j] if job == "P" else (j.get("data") or [])
    if api == "scrapecreators":
        return {"P": [g(j, "data.user")], "T": j.get("items"), "C": j.get("comments"), "H": j.get("posts")}[job] or []
    if api == "rocketapi":
        b = body(j)
        if job == "P":
            return [b.get("user")] if b.get("user") else []
        if job == "T":
            return b.get("items") or []
        if job == "C":
            return b.get("comments") or []
        if job == "H":
            return [m for m in walk(b, ("code", "taken_at", "media_type"))]
    if api == "hasdata":
        return [j] if job == "P" else (j.get({"T": "posts", "C": "comments", "H": "reels"}[job]) or [])
    return []


def pinned_app(r):
    return bool(r.get("timeline_pinned_user_ids")) if "timeline_pinned_user_ids" in r else None


EXTRACT = {
    ("lobstr", "P"): lambda r: dict(name=g(r, "name"), bio=g(r, "bio"), links=g(r, "bio_links"),
                                    followers=g(r, "follower_count"), following=g(r, "following_count"), posts=g(r, "post_count"),
                                    verified=r.get("is_verified"), category=g(r, "category"), picture=g(r, "avatar_url"),
                                    highlights=g(r, "highlights")),
    ("unipile", "P"): lambda r: dict(name=g(r, "display_name"), bio=g(r, "bio"), links=g(r, "websites"),
                                     followers=g(r, "followers_count"), following=g(r, "following_count"),
                                     posts=g(r, "posts_count"), verified=r.get("is_verified"),
                                     category=g(r, "specifics.category"), picture=g(r, "public_picture_url"),
                                     highlights=None),
    ("apify", "P"): lambda r: dict(name=g(r, "fullName"), bio=g(r, "biography"), links=g(r, "externalUrls", "externalUrl"),
                                   followers=g(r, "followersCount"), following=g(r, "followsCount"),
                                   posts=g(r, "postsCount"), verified=r.get("verified"),
                                   category=g(r, "businessCategoryName"), picture=g(r, "profilePicUrlHD", "profilePicUrl"),
                                   highlights=g(r, "highlightReelCount")),
    ("brightdata", "P"): lambda r: dict(name=g(r, "full_name", "profile_name"), bio=g(r, "biography"),
                                        links=g(r, "external_urls", "external_url"), followers=g(r, "followers"),
                                        following=g(r, "following"), posts=g(r, "posts_count"),
                                        verified=r.get("is_verified"), category=g(r, "business_category_name", "category_name"),
                                        picture=g(r, "profile_image_link"), highlights=g(r, "highlights", "highlights_count")),
    ("scrapecreators", "P"): lambda r: dict(name=g(r, "full_name"), bio=g(r, "biography"), links=g(r, "bio_links", "external_url"),
                                            followers=g(r, "edge_followed_by.count"), following=g(r, "edge_follow.count"),
                                            posts=g(r, "edge_owner_to_timeline_media.count"), verified=r.get("is_verified"),
                                            category=g(r, "category_name", "business_category_name"),
                                            picture=g(r, "profile_pic_url_hd", "profile_pic_url"),
                                            highlights=g(r, "highlight_reel_count")),
    ("rocketapi", "P"): lambda r: dict(name=g(r, "full_name"), bio=g(r, "biography"), links=g(r, "bio_links", "external_url"),
                                       followers=g(r, "follower_count"), following=g(r, "following_count"),
                                       posts=g(r, "media_count"), verified=r.get("is_verified"), category=g(r, "category"),
                                       picture=g(r, "hd_profile_pic_url_info.url", "profile_pic_url"),
                                       highlights=g(r, "highlight_reel_count")),
    ("hasdata", "P"): lambda r: dict(name=g(r, "fullName"), bio=g(r, "biography"), links=g(r, "bioLinks", "externalUrls"),
                                     followers=g(r, "followersCount"), following=g(r, "followsCount"), posts=g(r, "postsCount"),
                                     verified=r.get("verified"), category=g(r, "businessCategoryName", "category"),
                                     picture=g(r, "profilePicUrl"), highlights=g(r, "highlights", "highlightsCount")),

    ("lobstr", "T"): lambda r: dict(link=g(r, "url"), type=g(r, "type"), caption=g(r, "caption"), image=g(r, "image_url"),
                                    likes=g(r, "like_count"), comments=g(r, "comment_count"), date=g(r, "posted_at"),
                                    pinned=r.get("is_pinned_by_owner")),
    ("unipile", "T"): lambda r: dict(link=g(r, "share_url"), type=g(r, "attachments.0.type"), caption=g(r, "text"),
                                     image=g(r, "attachments.0.url"), likes=likes_of(r.get("reactions_counter")),
                                     comments=r.get("comments_counter"), date=g(r, "created_at"), pinned=r.get("is_pinned")),
    ("apify", "T"): lambda r: dict(link=g(r, "url"), type=g(r, "type"), caption=g(r, "caption"), image=g(r, "displayUrl"),
                                   likes=r.get("likesCount"), comments=r.get("commentsCount"), date=g(r, "timestamp"),
                                   pinned=r.get("isPinned")),
    ("brightdata", "T"): lambda r: dict(link=g(r, "url"), type=g(r, "content_type"), caption=g(r, "description"),
                                        image=g(r, "photos", "thumbnail"), likes=r.get("likes"), comments=r.get("num_comments"),
                                        date=g(r, "date_posted"), pinned=r.get("is_pinned")),
    ("scrapecreators", "T"): lambda r: dict(link=g(r, "code"), type=g(r, "media_type"), caption=g(r, "caption.text"),
                                            image=g(r, "image_versions2.candidates.0.url"), likes=r.get("like_count"),
                                            comments=r.get("comment_count"), date=g(r, "taken_at"), pinned=pinned_app(r)),
    ("rocketapi", "T"): lambda r: dict(link=g(r, "code"), type=g(r, "media_type"), caption=g(r, "caption.text"),
                                       image=g(r, "image_versions2.candidates.0.url"), likes=r.get("like_count"),
                                       comments=r.get("comment_count"), date=g(r, "taken_at"), pinned=pinned_app(r)),
    ("hasdata", "T"): lambda r: dict(link=g(r, "url"), type=g(r, "type"), caption=g(r, "caption"),
                                     image=g(r, "displayUrl", "images.0"), likes=r.get("likesCount"),
                                     comments=r.get("commentsCount"), date=g(r, "timestamp"), pinned=r.get("isPinned")),

    ("lobstr", "C"): lambda r: dict(id=g(r, "id"), text=g(r, "text"), author=g(r, "author.username"), date=g(r, "created_at"),
                                    likes=r.get("like_count"), replies=r.get("reply_count")),
    ("unipile", "C"): lambda r: dict(id=g(r, "id"), text=g(r, "text"), author=g(r, "author.public_identifier", "author.name"),
                                     date=g(r, "created_at"), likes=likes_of(r.get("reactions_counter")),
                                     replies=r.get("reply_counter")),
    ("apify", "C"): lambda r: dict(id=g(r, "id"), text=g(r, "text"), author=g(r, "ownerUsername"), date=g(r, "timestamp"),
                                   likes=r.get("likesCount"), replies=r.get("repliesCount")),
    ("brightdata", "C"): lambda r: dict(id=g(r, "comment_id"), text=g(r, "comment"), author=g(r, "comment_user"),
                                        date=g(r, "comment_date"), likes=r.get("likes_number"), replies=r.get("replies_number")),
    ("scrapecreators", "C"): lambda r: dict(id=g(r, "id"), text=g(r, "text"), author=g(r, "user.username"),
                                            date=g(r, "created_at"), likes=r.get("comment_like_count"),
                                            replies=r.get("child_comment_count")),
    ("rocketapi", "C"): lambda r: dict(id=g(r, "pk"), text=g(r, "text"), author=g(r, "user.username"), date=g(r, "created_at"),
                                       likes=r.get("comment_like_count"), replies=r.get("child_comment_count")),
    ("hasdata", "C"): lambda r: dict(id=g(r, "id"), text=g(r, "text"), author=g(r, "owner.username"), date=g(r, "timestamp"),
                                     likes=r.get("likesCount"), replies=r.get("repliesCount")),

    ("lobstr", "H"): lambda r: dict(link=g(r, "url"), caption=g(r, "caption"), likes=r.get("like_count"),
                                    comments=r.get("comment_count"), date=g(r, "posted_at"), author=g(r, "owner.username")),
    ("unipile", "H"): lambda r: dict(link=g(r, "share_url"), caption=g(r, "text"), likes=likes_of(r.get("reactions_counter")),
                                     comments=r.get("comments_counter"), date=g(r, "created_at"),
                                     author=g(r, "author.public_identifier", "author.name")),
    ("apify", "H"): lambda r: dict(link=g(r, "url"), caption=g(r, "caption"), likes=r.get("likesCount"),
                                   comments=r.get("commentsCount"), date=g(r, "timestamp"), author=g(r, "ownerUsername")),
    ("scrapecreators", "H"): lambda r: dict(link=g(r, "url"), caption=g(r, "caption"), likes=r.get("like_count"),
                                            comments=r.get("comment_count"), date=g(r, "taken_at", "timestamp"),
                                            author=g(r, "owner.username")),
    ("rocketapi", "H"): lambda r: dict(link=g(r, "code"), caption=g(r, "caption.text"), likes=r.get("like_count"),
                                       comments=r.get("comment_count"), date=g(r, "taken_at"), author=g(r, "user.username")),
    ("hasdata", "H"): lambda r: dict(link=g(r, "url"), caption=g(r, "caption"), likes=r.get("likesCount"),
                                     comments=r.get("commentsCount"), date=g(r, "timestamp"),
                                     author=g(r, "owner.username", "ownerUsername")),

    ("lobstr", "F"): lambda r: dict(username=g(r, "username"), name=g(r, "name"), picture=g(r, "avatar_url"),
                                    verified=r.get("is_verified"), private=r.get("is_private")),
    ("unipile", "F"): lambda r: dict(username=g(r, "public_identifier"), name=g(r, "display_name"),
                                     picture=g(r, "public_picture_url"), verified=r.get("is_verified"),
                                     private=r.get("is_private")),
}


# Each API's best public plan, paid monthly, read on 28 December 2026 (its pricing page); a tier "on quote" does not
# count. EUR at the ECB reference rate of 28/12/2026, 1.0677.
EUR = 1.0677
BEST = {"lobstr": "Team, $500 a month for 1,000,000 credits ($0.50 per 1,000 credits)",
        "unipile": "flat, from 49 EUR a month for up to 10 accounts down to 3 EUR an account a month above 5,000",
        "apify": "Business ($999 a month): profile $1.60, post $1.00 + details $0.60, comment $1.90, hashtag result $1.90 per 1,000",
        "brightdata": "Scale, $499 a month, $1.30 per 1,000 records",
        "scrapecreators": "Business, $497 for 500,000 credits, 1 credit a request",
        "rocketapi": "Enterprise, 499 EUR a month for 1,000,000 requests",
        "hasdata": "Growth, $208 a month for 3,000,000 credits, 10 credits a request"}
APIFY_GOLD = {"profile": 0.0016, "about-account": 0.004, "post": 0.001, "post-details": 0.0006, "music-data": 0.004,
              "comment": 0.0019, "result": 0.0019}


def cost(api, job, key, a):
    """What the call costs on the API's best plan, in dollars; None for a flat price."""
    j = a.get("json")
    if api == "lobstr":
        return ((j.get("cost") or {}).get("credits") or 0) * 0.0005
    if api == "unipile":
        return None
    if api == "apify":
        ch = json.loads((ROOT / "results" / "apify_charges.json").read_text()).get(f"apify/{job}/{key}-"
                                                                                 f"{a.get('_attempt', 1)}") or {}
        return sum(APIFY_GOLD.get(e, 0) * n for e, n in (ch.get("chargedEventCounts") or {}).items())
    if api == "brightdata":
        return 0.0013 * len(records(api, job, j))
    if api == "scrapecreators":
        return (j.get("credits_charged") or 1) * 497 / 500_000
    if api == "rocketapi":
        return 499 * EUR / 1_000_000
    if api == "hasdata":
        return 10 * 208 / 3_000_000


def last_answer(api, job, key):
    ps = sorted((RAW / api / job).glob(f"{key}-*.json"), key=lambda p: p.name)
    if not ps:
        return None
    a = json.loads(ps[-1].read_text())
    a["_attempt"] = int(ps[-1].stem.rsplit("-", 1)[1])
    if api == "lobstr" and job == "T":
        a = with_details(a)
    return a


def with_details(a):
    """lobstr.io's posts: the posts/list page with each post's posts/get answer laid over it (bench/lobstr_details.py),
    the seconds and credits of both added up, as Apify's post scraper does inside one run."""
    j = dict(a["json"] or {})
    secs, credits, merged = a.get("seconds") or 0, (j.get("cost") or {}).get("credits") or 0, []
    for r in j.get("results") or []:
        ps = sorted((RAW / "lobstr" / "TD").glob(f"{r['shortcode']}-*.json"), key=lambda p: p.name)
        d = json.loads(ps[-1].read_text()) if ps else None
        got = ((d or {}).get("json") or {}).get("results") or []
        if d and got:
            secs += d.get("seconds") or 0
            credits += ((d["json"].get("cost") or {}).get("credits") or 0)
            r = {**r, **{k: v for k, v in got[0].items() if v not in (None, "", [], {}) and k != "image"}}
        merged.append(r)
    j["results"], j["cost"] = merged, {"credits": credits}
    return {**a, "json": j, "seconds": round(secs, 2)}


def answered(api, a):
    from run import ok
    return ok(api, a)


def job_stats(api, job):
    if (api, job) not in EXTRACT:
        return None
    calls = [(k, last_answer(api, job, k)) for k in ITEMS[job]]
    if not any(a for _, a in calls):
        return None
    good_k = [(k, a) for k, a in calls if a and answered(api, a)]
    good = [a for _, a in good_k]
    costs = [cost(api, job, k, a) for k, a in good_k]
    recs = [EXTRACT[(api, job)](r) for a in good for r in records(api, job, a["json"]) if isinstance(r, dict)]
    per_call = [len([r for r in records(api, job, a["json"]) if isinstance(r, dict)]) for a in good]
    given = [f for f in FIELDS[job] if any(r.get(f) not in (None, "", [], {}) for r in recs)]
    return {"asked": len(ITEMS[job]), "answered": len(good), "median_s": round(statistics.median(a["seconds"] for a in good), 1)
            if good else None, "records": sum(per_call), "per_call": round(sum(per_call) / len(good), 1) if good else 0,
            "fields": given, "missing": [f for f in FIELDS[job] if f not in given],
            "per_1000": None if any(c is None for c in costs) or not sum(per_call)
            else round(sum(costs) / sum(per_call) * 1000, 3)}


def summary():
    return {job: {api: s for api in APIS if (s := job_stats(api, job))} for job in JOBS}


if __name__ == "__main__":
    s = summary()
    if sys.argv[1:] == ["readme"]:
        TITLE = {"P": "Profiles (10)", "T": "Posts of a profile (3 profiles, the first page)",
                 "C": "Comments of a post (3 posts, the first page)", "H": "Posts by a word (3 searches, the first page)",
                 "F": "Followers of a profile (3 profiles, the first page, read with one connected account)"}
        UNIT = {"P": "profiles", "T": "posts", "C": "comments", "H": "posts", "F": "followers"}
        for job, rows in s.items():
            print(f"\n### {TITLE[job]}\n")
            print(f"| API | Answered | Median seconds | {UNIT[job].capitalize()} a call | Fields given (of {len(FIELDS[job])}) "
                  f"| Missing | Per 1,000 {UNIT[job]} |")
            print("| --- | --- | --- | --- | --- | --- | --- |")
            for api, r in rows.items():
                price = "flat price" if r["per_1000"] is None else f"${r['per_1000']:.2f}"
                print(f"| {NAMES[api]} | {r['answered']} of {r['asked']} | {r['median_s']} | {r['per_call']:g} | "
                      f"{len(r['fields'])} | {', '.join(r['missing']) or 'none'} | {price} |")
    elif sys.argv[1:] == ["json"]:
        (ROOT / "results" / "summary.json").write_text(json.dumps(s, indent=1))
        print("results/summary.json written")
    else:
        for job, rows in s.items():
            print(f"\n## {JOBS[job]} ({len(ITEMS[job])}), fields of {len(FIELDS[job])}")
            for api, r in rows.items():
                print(f"{NAMES[api]:15} {r['answered']}/{r['asked']}  {r['median_s']:>6}s  {r['per_call']:>5} a call  "
                      f"{len(r['fields'])} fields  {'flat' if r['per_1000'] is None else '$%.3f' % r['per_1000']:>7} per 1,000  "
                      f"missing: {', '.join(r['missing']) or '-'}")
