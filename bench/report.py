"""One table per job from the raw answers: python3 report.py > ../results/summary.md (and results/*.json)."""
import collections, json, statistics, sys
sys.path.insert(0, ".")
import common, parse, parse_get, parse_reviews, parse_photos, report_search

V = ["serpapi", "searchapi", "serper", "scrapingdog", "hasdata", "dataforseo", "scrapebadger", "apify", "outscraper", "lobstr", "google", "brightdata"]
places = json.loads((common.ROOT / "places.json").read_text())
pct = lambda xs: f"{round(100 * sum(xs) / len(xs))}%" if xs else "n/a"
med = lambda xs: f"{statistics.median(xs):.1f} s" if xs else "n/a"


def search():
    m = report_search.run()
    lines = ["| Vendor | Places | Median time | Median distance to the point asked | Within 15 km | Also found by 2 others |", "|---|---|---|---|---|---|"]
    for v in [v for v in V if v in m]:
        x = m[v]
        lines.append(f"| {v} | {x['places']} | {x['median_s']:.1f} s | {x['median_km']} km | {x['within_15km']}% | {x['found_by_2_others']}% |")
    return m, lines


def get():
    R = {v: {p["place_id"]: parse_get.place(v, p["place_id"]) for p in places} for v in V}
    out, lines = {}, ["| Vendor | Calls | Place returned | Median time | Slowest | Top-level fields (median) | Values at every depth (median) | Hours | Phone, website, review count agree |", "|---|---|---|---|---|---|---|---|---|"]
    for v in V:
        rs = [r for r in R[v].values() if r]
        ok = [r for r in rs if r["found"]]
        ag = []
        for pid, r in R[v].items():
            if not r or not r["found"]:
                continue
            for f in ("phone_v", "website_v", "count_v"):
                others = [R[w][pid].get(f) for w in V if w != v and R[w].get(pid) and R[w][pid]["found"] and R[w][pid].get(f) is not None]
                if len(others) >= 2 and r.get(f) is not None:
                    maj = statistics.median(others) if f == "count_v" else collections.Counter(others).most_common(1)[0][0]
                    ag.append(abs(r[f] - maj) <= max(2, 0.02 * maj) if f == "count_v" else r[f] == maj)
        secs = [r["seconds"] for r in rs]
        out[v] = {"calls": len(rs), "found": len(ok)}
        lines.append(f"| {v} | {len(rs)} | {len(ok)} | {med(secs)} | {max(secs):.1f} s | {statistics.median([r['fields'] for r in ok]) if ok else 'n/a'} | {statistics.median([r['values'] for r in ok]) if ok else 'n/a'} | "
                     f"{pct([r['hours'] for r in ok])} | {pct(ag)} |")
    return out, lines


def reviews():
    V2 = [v for v in V if v != "brightdata"]     # no page of reviews: a collection of the whole history, apart
    R = {v: {p["place_id"]: parse_reviews.reviews(v, p["place_id"]) for p in places} for v in V2}
    lines = ["| Vendor | Calls | Answered | Reviews a page | Median time | Text | Absolute date | Author | Owner replies, where others show some |", "|---|---|---|---|---|---|---|---|---|"]
    for v in V2:
        rs = [r for r in R[v].values() if r]
        ok = [r for r in rs if r["ok"]]
        items = [i for r in ok for i in r["items"]]
        rep = []
        for pid, r in R[v].items():
            if not r or not r["ok"]:
                continue
            others = [any(i["reply"] for i in R[w][pid]["items"]) for w in V2 if w != v and R[w].get(pid) and R[w][pid]["ok"]]
            if sum(others) >= 2:
                rep.append(any(i["reply"] for i in r["items"]))
        lines.append(f"| {v} | {len(rs)} | {len(ok)} | {statistics.median([len(r['items']) for r in ok]) if ok else 'n/a'} | "
                     f"{med([r['seconds'] for r in rs])} | {pct([i['text'] for i in items])} | {pct([bool(i['date']) for i in items])} | "
                     f"{pct([i['author'] for i in items])} | {pct(rep)} |")
    return lines


def photos():
    V3 = ["serpapi", "searchapi", "scrapingdog", "hasdata", "scrapebadger", "outscraper", "apify", "lobstr", "google"]
    lines = ["| Vendor | Calls | Answered | Photos a page | Median time | Image link | Original size | Author | Date | Photo or video | Where taken |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for v in V3:
        rs = [r for r in (parse_photos.photos(v, p["place_id"]) for p in places) if r]
        ok = [r for r in rs if r["ok"]]
        items = [i for r in ok for i in r["items"]]
        lines.append(f"| {v} | {len(rs)} | {len(ok)} | {statistics.median([len(r['items']) for r in ok]) if ok else 'n/a'} | "
                     f"{med([r['seconds'] for r in rs])} | " + " | ".join(pct([i[k] for i in items]) for k in ("image", "size", "author", "date", "video", "where")) + " |")
    return lines


if __name__ == "__main__":
    m, s = search()
    g, gl = get()
    rv = reviews()
    print("## Search (4 searches, page 1)\n"); print("\n".join(s))
    print("\n## Place (20 places)\n"); print("\n".join(gl))
    print("\n## Reviews (20 places, first page, newest first)\n"); print("\n".join(rv))
    print("\n## Photos (20 places, first page)\n"); print("\n".join(photos()))
