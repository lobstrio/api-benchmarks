"""Reads every API's answers of the get job (raw/<api>/get/<pin>.json) and writes results/get.json: per API and pin,
whether the answer is that pin (its image), and what it holds of it: saves, comments, the image at full size, the
page the pin links to, and Pinterest's mark of an image made or changed by AI."""
import json, pathlib, re
from common import ROOT, RAW

PINS = json.loads((ROOT / "pins.json").read_text())
APIS = ("lobstr", "apify", "apify_sf", "brightdata", "scrapecreators", "sociavault", "captapi", "rapidapi")


def pin_of(api, j):
    """The pin object of an answer."""
    if isinstance(j, list):
        j = j[0] if j else None
    if not isinstance(j, dict):
        return None
    if api == "lobstr":
        return (j.get("results") or [None])[0]
    for k in ("data", "pin"):
        if isinstance(j.get(k), dict) and (k == "pin" or len(j) < 8):
            j = j[k]
    if isinstance(j.get("pin"), dict):
        j = j["pin"]
    return j


def values(o, key_re, skip=("related", "board", "pinner", "owner", "author", "creator", "nativeCreator", "native_creator",
                             "originPinner", "origin_pinner", "originAuthor", "comments", "carousel", "story")):
    """Every (path, value) whose key matches, the pin's own (not its board's, pinner's or related pins')."""
    out = []

    def walk(x, path):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in skip and isinstance(v, (dict, list)):
                    continue
                p = f"{path}.{k}" if path else k
                if re.search(key_re, k, re.I) and not isinstance(v, (dict, list)):
                    out.append((p, v))
                walk(v, p)
        elif isinstance(x, list):
            for i, v in enumerate(x[:3]):
                walk(v, f"{path}[{i}]")
    walk(o, "")
    return out


def first_number(pairs):
    for p, v in pairs:
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return v, p
        if isinstance(v, str) and v.isdigit():
            return int(v), p
    return None, None


def read(api, pin):
    f = RAW / api / "get" / f"{pin['pin']}.json"
    if not f.exists():
        return None
    a = json.loads(f.read_text())
    p = pin_of(api, a.get("json"))
    text = json.dumps(p) if p else ""
    same = pin["image_signature"] in text
    saves, saves_at = first_number(values(p, r"^(saves|saves_count|save_count)$")) if p else (None, None)
    comments, _ = first_number(values(p, r"^(comment_?count|comments_?count|comments_num|comments)$")) if p else (None, None)
    full = bool(re.search(r"/originals/[0-9a-f]{2}/", text))
    links = [v for _, v in values(p, r"^(link|linkUrl|link_url|destination_url|outbound_link|source_link|tracked_link|trackedLink)$")
             if isinstance(v, str) and v.startswith("http") and "pinterest.com" not in v] if p else []
    ai = [v for _, v in values(p, r"digital.*source|source.*type|genai")] if p else []
    return {"status": a["status"], "seconds": a["seconds"], "bytes": a["bytes"], "same_pin": same, "saves": saves,
            "saves_at": saves_at, "comments": comments, "full_size": full, "link": links[0] if links else None,
            "ai_mark": next((v for v in ai if v not in (None, "")), None)}


if __name__ == "__main__":
    out = {api: {pin["pin"]: read(api, pin) for pin in PINS} for api in APIS}
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "get.json").write_text(json.dumps(out, indent=1))
    truth_link = {pin["pin"]: (out["lobstr"].get(pin["pin"]) or {}).get("link") for pin in PINS}
    print(f"{'api':15} same pin  saves  comments  full size  link (of {sum(bool(v) for v in truth_link.values())} lobstr has)  AI mark  median s")
    for api in APIS:
        rows = [r for r in out[api].values() if r]
        ok = [r for r in rows if r["same_pin"]]
        sec = sorted(r["seconds"] for r in rows)
        print(f"{api:15} {len(ok):2}/20     {sum(r['saves'] is not None for r in ok):2}     {sum(r['comments'] is not None for r in ok):2}        "
              f"{sum(r['full_size'] for r in ok):2}         {sum(bool(r['link']) for r in ok):2}                       "
              f"{sum(r['ai_mark'] is not None for r in ok):2}      {sec[len(sec)//2]:.1f}")
