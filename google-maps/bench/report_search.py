"""Search metrics per vendor: places returned, distance to the requested point, overlap with the consensus,
agreement on phone / website / review count with the other vendors (no ground truth yet: consensus of >= 3)."""
import collections, json, math, statistics, sys
sys.path.insert(0, ".")
import common, parse

V = ["serpapi", "searchapi", "serper", "scrapingdog", "hasdata", "dataforseo", "scrapebadger", "apify", "outscraper", "lobstr", "google"]


def km(a, b, c, d):
    if None in (a, b, c, d):
        return None
    r = math.radians
    h = math.sin(r(c - a) / 2) ** 2 + math.cos(r(a)) * math.cos(r(c)) * math.sin(r(d - b) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def run():
    inp = common.inputs()
    res = {v: {s["id"]: parse.places(v, s["id"]) for s in inp["searches"]} for v in V}
    rows = {}
    for s in inp["searches"]:
        seen = collections.defaultdict(dict)                    # place_id -> vendor -> place
        for v in V:
            for p in (res[v][s["id"]] or {}).get("places", []):
                if p["place_id"]:
                    seen[p["place_id"]][v] = p
        for v in V:
            r = res[v][s["id"]] or {}
            st = rows.setdefault(v, collections.defaultdict(list))
            st["seconds"].append(r.get("seconds"))
            for p in r.get("places", []):
                st["places"].append(1)
                d = km(s["lat"], s["lng"], p.get("lat"), p.get("lng"))
                if d is not None:
                    st["km"].append(d)
                others = {w: q for w, q in seen[p["place_id"]].items() if w != v}
                st["shared"].append(len(others) >= 2)            # also found by at least 2 other vendors
                for f in ("phone_v", "website_v", "count_v"):
                    vals = [q.get(f) for q in others.values() if q.get(f) is not None]
                    if len(vals) >= 2 and p.get(f) is not None:
                        maj = statistics.median(vals) if f == "count_v" else collections.Counter(vals).most_common(1)[0][0]
                        ok = abs(p[f] - maj) <= max(2, 0.02 * maj) if f == "count_v" else p[f] == maj
                        st[f].append(ok)
    out = {}
    for v, st in rows.items():
        k = sorted(st["km"])
        pct = lambda xs: round(100 * sum(xs) / len(xs)) if xs else None
        out[v] = {"places": len(st["places"]), "median_s": statistics.median([x for x in st["seconds"] if x is not None]),
                  "median_km": round(statistics.median(k), 1) if k else None,
                  "within_15km": pct([x <= 15 for x in k]), "found_by_2_others": pct(st["shared"]),
                  "phone_agrees": pct(st["phone_v"]), "website_agrees": pct(st["website_v"]),
                  "count_agrees": pct(st["count_v"])}
    return out


if __name__ == "__main__":
    out = run()
    cols = ["places", "median_s", "median_km", "within_15km", "found_by_2_others", "phone_agrees", "website_agrees", "count_agrees"]
    print(f"{'vendor':13}" + "".join(f"{c[:12]:>13}" for c in cols))
    for v, m in out.items():
        print(f"{v:13}" + "".join(f"{str(m[c]):>13}" for c in cols))
    json.dump(out, open(common.ROOT / "results" / "search.json", "w") if (common.ROOT / "results").exists() else open("/dev/null", "w"), indent=1)
