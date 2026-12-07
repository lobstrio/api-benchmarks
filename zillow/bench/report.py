"""results/summary.md from results/search.json, get.json and sold.json (run the three parse_*.py first)."""
import json
from common import ROOT

NAMES = {"lobstr": "lobstr.io", "realtyapi": "RealtyAPI", "openwebninja": "OpenWeb Ninja", "hasdata": "HasData",
         "apify": "Apify", "zillapi": "ZillAPI", "brightdata": "Bright Data"}


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


if __name__ == "__main__":
    R = ROOT / "results"
    s, g, d = (json.loads((R / f).read_text()) for f in ("search.json", "get.json", "sold.json"))
    vs = [v for v in NAMES if v in s]
    md = ["# Results, 7 December 2026", "",
          "## Search: homes for sale in Austin, TX, until 80 homes", ""]
    fields = list(next(iter(s.values()))["fields"])
    md.append(table(["", *[NAMES[v] for v in vs]],
                    [["calls", *[s[v]["calls"] for v in vs]],
                     ["homes", *[s[v]["homes"] for v in vs]],
                     ["seconds, in all", *[s[v]["total_seconds"] for v in vs]],
                     ["KB a home", *[s[v]["kb_per_home"] for v in vs]],
                     *[[f, *[f"{s[v]['fields'][f]}/{s[v]['counted']}" for v in vs]] for f in fields]]))
    md += ["", "## 20 homes read whole: answered, median seconds and KB, and how many hold each field", ""]
    vs = [v for v in NAMES if v in g]
    fields = list(next(iter(g.values()))["fields"])
    md.append(table(["", *[NAMES[v] for v in vs]],
                    [["answered", *[f"{g[v]['answered']}/{g[v]['asked']}" for v in vs]],
                     ["median seconds", *[g[v]["median_seconds"] or "-" for v in vs]],
                     ["median KB", *[g[v]["median_kb"] or "-" for v in vs]],
                     *[[f, *[f"{g[v]['fields'][f]}/{g[v]['answered']}" for v in vs]] for f in fields]]))
    md += ["", "Zillow showed a Zestimate on 2 of the 20 homes, in its search and on their pages: the row counts those.", "",
           "## Sold homes in Miami, FL: the first page", ""]
    vs = [v for v in NAMES if v in d]
    md.append(table(["", *[NAMES[v] for v in vs]],
                    [["seconds", *[round(d[v]["seconds"], 1) for v in vs]], ["homes", *[d[v]["homes"] for v in vs]],
                     ["with the sale price", *[d[v]["sale_price"] for v in vs]],
                     ["with the sale date", *[d[v]["sale_date"] for v in vs]]]))
    md += ["", "Not run: HasData (its free credits had run out) and Bright Data (stopped after 4 minutes; its search of",
           "Austin had taken 11).", ""]
    (R / "summary.md").write_text("\n".join(md))
    print("\n".join(md))
