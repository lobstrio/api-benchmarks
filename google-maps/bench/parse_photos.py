"""Reads every raw `photos` answer: what a photo comes with (basket C: image, original size, author, date, video, location)."""
import json
from common import RAW, void


def _list(vendor, j):
    if vendor == "outscraper":
        d = (j.get("data") or [[]])[0]
        d = d[0] if isinstance(d, list) and d else d
        return d.get("photos_data") if isinstance(d, dict) else None
    if vendor == "lobstr":
        return j.get("results")
    if vendor == "apify":
        r = j[0] if isinstance(j, list) and j else {}
        return [{"image": u} for u in (r.get("imageUrls") or [])] if r else None
    return j.get("photos") if isinstance(j, dict) else None


def norm(vendor, p):
    img = p.get("image") or p.get("url") or p.get("photo_url_big") or p.get("photo_url") or (p.get("name") if vendor == "google" else None)
    size = bool(p.get("width") or p.get("widthPx") or p.get("original_photo_url"))
    author = bool(p.get("author") or p.get("authorAttributions"))
    date = bool(p.get("uploaded_on") or p.get("photo_date"))
    video = "kind" in p or "photo_source_video" in p
    where = bool(p.get("location") or p.get("latitude"))
    return {"image": bool(img) and vendor != "google", "size": size, "author": author, "date": date, "video": video, "where": where}


def photos(vendor, place_id):
    p = RAW / vendor / "photos" / f"{place_id}.json"
    if not p.exists():
        return None
    a = json.loads(p.read_text())
    if void(a):
        return None
    lst = _list(vendor, a["json"]) if a["json"] is not None and a["status"] in (200, 201) else None
    out = {"status": a["status"], "seconds": a["seconds"], "ok": lst is not None}
    if lst is not None:
        out["items"] = [norm(vendor, x) for x in lst if isinstance(x, dict)]
    return out
