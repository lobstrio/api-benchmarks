"""From the searches, the 20 businesses of businesses.json and the business of reviews.json: the organic results found
by the most vendors in their first 50, ties broken by their average position (as the Google Maps test did). The
reviews' business: of those 20, the one whose review count (Yelp's own API) is the closest to 150, so that every
vendor can be asked for all of them."""
import json, re, statistics
from collections import defaultdict
from common import ROOT, items

KEYS = ("name", "title", "business_name", "businessName", "alias")


def alias_of(x):
    for k in ("alias", "placeAlias"):
        if isinstance(x.get(k), str) and x[k]:
            return x[k]
    for k in ("link", "url", "business_url", "yelpUrl", "company_url", "query"):
        m = re.search(r"/biz/([^/?#]+)", str(x.get(k) or ""))
        if m:
            return m.group(1)


def id_of(x):
    for k in ("place_id", "placeId", "id", "encid", "bizId", "biz_id"):
        v = x.get(k)
        if isinstance(v, str) and re.fullmatch(r"[A-Za-z0-9_-]{22}", v):
            return v
    v = x.get("place_ids")
    return v[0] if isinstance(v, list) and v else None


def sponsored(x):
    return bool(x.get("sponsored") or x.get("is_ad") or x.get("ad") is True or x.get("isAd"))


def organic(vendor):
    out = []
    for f in sorted((ROOT / "raw" / vendor / "search").glob("*.json"), key=lambda p: int(p.stem.rsplit("-", 1)[1])):
        a = json.loads(f.read_text())
        if a["status"] not in (200, 201):
            continue
        out += [x for x in items(a["json"], KEYS) if not sponsored(x)]
    return out[:50]


if __name__ == "__main__":
    seen, pos, ids = defaultdict(set), defaultdict(list), {}
    for vdir in sorted((ROOT / "raw").iterdir()):
        for i, x in enumerate(organic(vdir.name)):
            a = alias_of(x)
            if not a:
                continue
            seen[a].add(vdir.name)
            pos[a].append(i + 1)
            ids.setdefault(a, id_of(x))
            if not ids[a]:
                ids[a] = id_of(x)
    ranked = sorted(seen, key=lambda a: (-len(seen[a]), statistics.mean(pos[a])))
    top = ranked[:20]
    counts = {}
    for x in items(json.loads((ROOT / "raw/yelp/search/pizza-brooklyn-0.json").read_text())["json"], KEYS):
        counts[x["alias"]] = x.get("review_count")
    biz = [{"id": ids[a], "alias": a, "url": f"https://www.yelp.com/biz/{a}", "vendors": len(seen[a]),
            "position": round(statistics.mean(pos[a]), 1), "review_count": counts.get(a)} for a in top]
    (ROOT / "businesses.json").write_text(json.dumps(biz, indent=1))
    for b in biz:
        print(b)
    pick = min((b for b in biz if b["review_count"] and b["id"]), key=lambda b: abs(b["review_count"] - 150))
    (ROOT / "reviews.json").write_text(json.dumps({**pick, "want": 100000, "max_pages": 60}, indent=1))
    print("reviews of:", pick)
