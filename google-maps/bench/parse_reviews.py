"""Reads every raw `reviews` answer into basket B (README): rating, text, absolute date, author, owner reply."""
import json, re
from datetime import datetime, timezone
from common import RAW, void


def _list(vendor, j):
    if vendor == "outscraper":
        d = (j.get("data") or [{}])[0]
        return d.get("reviews_data") if isinstance(d, dict) else None
    if vendor == "dataforseo":
        return (((j.get("tasks") or [{}])[0].get("result") or [{}])[0] or {}).get("items")
    if vendor == "apify":
        return j if isinstance(j, list) else None
    if vendor == "lobstr":
        return j.get("results")
    if vendor == "google":
        return [{"rating": r.get("rating"), "text": (r.get("originalText") or r.get("text") or {}).get("text"),
                 "iso_date": r.get("publishTime"), "user": {"name": (r.get("authorAttribution") or {}).get("displayName")}}
                for r in j.get("reviews") or []] if j.get("id") else None
    for k in ("reviews", "reviews_results"):
        if isinstance(j.get(k), list):
            return j[k]


def _date(r):
    for k in ("iso_date", "isoDate", "review_datetime_utc", "publishedAtDate", "timestamp", "published_at"):
        v = r.get(k)
        if v:
            try:
                return datetime.fromisoformat(str(v).replace("Z", "+00:00").replace(" +00:00", "+00:00")).replace(tzinfo=None)
            except ValueError:
                try:
                    return datetime.strptime(str(v)[:19], "%m/%d/%Y %H:%M:%S")
                except ValueError:
                    continue
    return None


def norm(vendor, r):
    rating = r.get("rating")
    if isinstance(rating, dict):
        rating = rating.get("value")
    rating = rating if rating is not None else r.get("review_rating", r.get("stars"))
    ex = r.get("extracted_snippet")
    text = (ex.get("original") if isinstance(ex, dict) else None) or r.get("snippet") or r.get("text") or r.get("review_text")
    user = r.get("user") if isinstance(r.get("user"), dict) else (r.get("author") if isinstance(r.get("author"), dict) else {})
    author = user.get("name") or r.get("author_title") or r.get("name") or r.get("profile_name")
    resp = r.get("response") or r.get("response_from_owner") or r.get("owner_answer") or r.get("responseFromOwnerText") or r.get("owner_reply")
    if isinstance(resp, dict):
        resp = resp.get("snippet") or resp.get("text") or resp.get("extracted_snippet")
    return {"rating": rating is not None, "text": bool(text), "date": _date(r), "relative_only": bool(r.get("date")) and not _date(r),
            "author": bool(author), "reply": bool(resp), "id": r.get("review_id") or r.get("reviewId") or r.get("id")}


def reviews(vendor, place_id):
    p = RAW / vendor / "reviews" / f"{place_id}.json"
    if not p.exists():
        return None
    a = json.loads(p.read_text())
    if void(a):
        return None
    lst = _list(vendor, a["json"]) if a["json"] is not None and a["status"] in (200, 201) else None
    out = {"status": a["status"], "seconds": a["seconds"], "ok": lst is not None}
    if lst is not None:
        out["items"] = [norm(vendor, r) for r in lst if isinstance(r, dict)]
    return out
