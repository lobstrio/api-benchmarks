"""results/summary.md from results/search.json, get.json and reviews.json (run the three parse_*.py first)."""
import json
from common import ROOT

NAMES = {"yelp": "Yelp Places API", "serpapi": "SerpApi", "searchapi": "SearchApi", "hasdata": "HasData",
         "outscraper": "Outscraper", "unwrangle": "Unwrangle", "apify": "Apify", "brightdata": "Bright Data",
         "lobstr": "lobstr.io"}


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


if __name__ == "__main__":
    R = ROOT / "results"
    s, g, r = (json.loads((R / f).read_text()) for f in ("search.json", "get.json", "reviews.json"))
    md = ["# Results, 6 December 2026 (lobstr.io's search: 8 December 2026, after it moved to 20 businesses a page)", "", "## Search: \"pizza\" in Brooklyn, NY, first 50 organic results", ""]
    md.append(table(["API", "calls", "seconds", "organic", "sponsored", "of the 20 businesses"],
                    [[NAMES[v], x["calls"], x["seconds"], x["organic"], x["sponsored"], x["found_of_20"]] for v, x in s.items()]))
    md += ["", "## 20 businesses: answered, median seconds, and how many of them hold each field", ""]
    vs = list(g)
    fields = list(next(iter(g.values()))["fields"])
    md.append(table(["", *[NAMES[v] for v in vs]],
                    [["answered", *[f"{g[v]['answered']}/{g[v]['asked']}" for v in vs]],
                     ["median seconds", *[g[v]["median_seconds"] or "-" for v in vs]],
                     *[[f, *[g[v]["fields"][f] for v in vs]] for f in fields]]))
    md += ["", "## Every review of Brooklyn DOP (117 on Yelp)", ""]
    vs = list(r)
    fields = list(next(iter(r.values()))["fields"])
    md.append(table(["", *[NAMES[v] for v in vs]],
                    [["calls", *[r[v]["calls"] for v in vs]], ["seconds", *[r[v]["seconds"] for v in vs]],
                     ["reviews", *[r[v]["reviews"] for v in vs]],
                     *[[f, *[r[v]["fields"][f] for v in vs]] for f in fields]]))
    md += ["", "Brooklyn DOP had no owner response on Yelp that day: the row is 0 for everyone.", ""]
    (R / "summary.md").write_text("\n".join(md))
    print("\n".join(md))
