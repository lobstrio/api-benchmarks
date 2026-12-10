"""Scores the search job: for each API, the listings of its first page, its seconds, and how many of those listings
hold each field of the SEARCH basket (basket.py). Writes results/search.json."""
import json
from common import ROOT, RAW, listings, listing_id
from basket import SEARCH, has
from vendors import ALL


def page(api, job="search", key="query-0"):
    a = json.loads((RAW / api / job / f"{key}.json").read_text())
    ls, seen = [], set()
    for x in listings(a.get("json")) if a["status"] in (200, 201) else []:
        i = listing_id(x)
        if i not in seen:
            seen.add(i)
            ls.append(x)
    return a, ls


def main():
    out = {}
    for api in ALL:
        if not (RAW / api / "search" / "query-0.json").exists():
            continue
        a, ls = page(api)
        fields = {k: sum(k in has(x, SEARCH) for x in ls) for k in SEARCH}
        out[api] = {"status": a["status"], "seconds": a["seconds"], "listings": len(ls), "fields": fields,
                    "fields_held": sum(v > 0 for v in fields.values())}
        print(f"{api:15} {a['status']} {a['seconds']:6.1f}s listings {len(ls):3}  fields {out[api]['fields_held']:2}/{len(SEARCH)}",
              " ".join(f"{k.replace(' ', '_')}:{v}" for k, v in fields.items()))
    (ROOT / "results" / "search.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
