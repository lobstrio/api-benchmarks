"""Every review of one business (reviews.json), per vendor: the calls, the time, the reviews it gave (distinct), and
the same basket of fields filled across them: results/reviews.json and a table. Names as each vendor writes them
(answers of 06/12/2026)."""
import json
from common import ROOT, items

KEYS = ("text", "comment", "review_text", "reviewText", "content", "snippet")
BASKET = {
    "rating": ("rating", "stars", "review_rating"),
    "text": ("text", "comment", "review_text", "content"),
    "date": ("date", "created_at", "iso_date", "reviewCreatedAt", "time_created", "datetime_utc"),
    "reviewer": ("user", "reviewer", "author", "author_name", "author_title"),
    "owner response": ("response", "owner_replies", "owner_reply", "bizUserPublicReply", "business_response",
                       "owner_response", "reply"),
    "photos": ("photos", "images", "review_imgs", "review_photos"),
    "reactions": ("reactions", "feedback", "useful", "votes"),
}


def nonempty(v):
    """A value with something in it: an object counts only if one of its values does (Apify's empty reply object)."""
    if isinstance(v, dict):
        return any(nonempty(x) for x in v.values())
    if isinstance(v, list):
        return any(nonempty(x) for x in v)
    if isinstance(v, str):
        return bool(v.strip())
    return v not in (None, 0, False)


def has(o, names):
    return any(nonempty(o.get(k)) for k in names)


def key_of(r):
    for k in ("id", "review_id", "encid"):
        if r.get(k):
            return str(r[k])
    t = r.get("text") or r.get("comment") or r.get("review_text") or ""
    return str(t)[:80]


if __name__ == "__main__":
    biz = json.loads((ROOT / "reviews.json").read_text())
    calls = [json.loads(l) for l in open(ROOT / "results" / "calls.jsonl") if '"job": "reviews"' in l]
    out = {}
    for vdir in sorted((ROOT / "raw").iterdir()):
        v = vdir.name
        files = sorted((vdir / "reviews").glob(f"{biz['alias']}-*.json"), key=lambda p: int(p.stem.rsplit("-", 1)[1])) \
            if (vdir / "reviews").exists() else []
        if not files:
            continue
        seen, counts, status = {}, {k: 0 for k in BASKET}, []
        for f in files:
            a = json.loads(f.read_text())
            status.append(a["status"])
            for r in items(a.get("json"), KEYS):
                seen.setdefault(key_of(r), r)
        for r in seen.values():
            for k, names in BASKET.items():
                counts[k] += has(r, names)
        mine = [c for c in calls if c["vendor"] == v]
        out[v] = {"calls": len(files), "statuses": status, "reviews": len(seen),
                  "seconds": round(sum(json.loads(f.read_text())["seconds"] for f in files), 1), "fields": counts}
    (ROOT / "results" / "reviews.json").write_text(json.dumps(out, indent=1))
    vs = list(out)
    print(f"{biz['alias']}: {biz['review_count']} reviews on Yelp")
    print("".ljust(16) + "".join(v[:10].rjust(11) for v in vs))
    for row in ("calls", "reviews", "seconds"):
        print(row.ljust(16) + "".join(str(out[v][row]).rjust(11) for v in vs))
    for k in BASKET:
        print(k.ljust(16) + "".join(str(out[v]["fields"][k]).rjust(11) for v in vs))
