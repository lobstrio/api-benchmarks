"""Scores the seller job: for each listing's seller, what the seller call returned (lobstr.io: sellers/get, then
reviews/list; socialapis.io: /seller). Writes results/seller.json."""
import json
from common import ROOT, RAW
from basket import flat


def answer(api, i, n):
    f = RAW / api / "seller" / f"{i}-{n}.json"
    return json.loads(f.read_text()) if f.exists() else None


def code(a):
    j = (a or {}).get("json")
    return ((j or {}).get("error") or {}).get("code") if isinstance(j, dict) and isinstance(j.get("error"), dict) else (j or {}).get("error_code") if isinstance(j, dict) else None


def main():
    ids = [x["id"] for x in json.loads((ROOT / "listings.json").read_text())]
    rows = {"lobstr": [], "socialapis": []}
    for i in ids:
        p, r = answer("lobstr", i, 0), answer("lobstr", i, 1)
        if p:
            s = (p["json"].get("results") or [{}])[0] if p["status"] == 200 else {}
            rating = s.get("rating") or {}
            rows["lobstr"].append({
                "listing": i, "profile_status": p["status"], "profile_error": code(p), "seconds": p["seconds"],
                "rating": rating.get("value"), "ratings": rating.get("count"),
                "ratings_private": s.get("ratings_private"), "listings_count": s.get("listings_count"),
                "joined": (s.get("joined_at") or "")[:4] or None, "featured_reviews": len(s.get("reviews") or []),
                "fields": sum(v not in (None, "", "list[0]") for v in flat(s).values()) if s else 0,
                "reviews_status": r and r["status"], "reviews_error": code(r),
                "reviews": len((r["json"].get("results") or [])) if r and r["status"] == 200 else 0})
        q = answer("socialapis", i, 0)
        if q:
            rows["socialapis"].append({"listing": i, "status": q["status"], "error": code(q), "seconds": q["seconds"],
                                       "charged": ((q.get("json") or {}).get("meta") or {}).get("creditsCharged")})
    L = rows["lobstr"]
    print("lobstr profiles", sum(x["profile_status"] == 200 for x in L), "of", len(L),
          "| with a public rating", sum(bool(x["rating"]) for x in L),
          "| review lists", sum(x["reviews_status"] == 200 for x in L), "reviews", sum(x["reviews"] for x in L),
          "| reviews_private", sum(x["reviews_error"] == "reviews_private" for x in L),
          "| median profile fields", sorted(x["fields"] for x in L if x["fields"])[len([x for x in L if x["fields"]]) // 2] if L else None)
    for x in L:
        print("  ", x["listing"], x["profile_status"], x["profile_error"], x["rating"], x["ratings"], x["joined"],
              x["listings_count"], "featured", x["featured_reviews"], "| reviews", x["reviews_status"], x["reviews_error"], x["reviews"])
    S = rows["socialapis"]
    print("socialapis", sum(x["status"] == 200 for x in S), "of", len(S), {x["error"] for x in S}, "charged", sum(x["charged"] or 0 for x in S))
    (ROOT / "results" / "seller.json").write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
