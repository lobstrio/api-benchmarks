"""Runs `get` or `reviews` for the 20 places of places.json, vendors in an order drawn per place, one attempt each.
Scrapingdog: the first 2 places of each search only (its free 100 credits)."""
import json, random, sys
sys.path.insert(0, ".")
import common, vendors

op = sys.argv[1]                       # get | reviews
only = sys.argv[2].split(",") if len(sys.argv) > 2 else None
places = json.loads((common.ROOT / "places.json").read_text())
names = [n for n, c in vendors.ALL.items() if hasattr(c, op) and n not in ("piloterr",) and (not only or n in only)]
for i, p in enumerate(places):
    order = names[:]
    random.Random(f"{op}:{p['place_id']}").shuffle(order)
    for n in order:
        if n == "scrapingdog" and op != "photos" and i % 5 >= 2:
            continue
        a = getattr(vendors.ALL[n], op)(p)
        common.save(n, op, p["place_id"], a)
        print(f"{i:2} {n:12} status={a['status']} {a['seconds']}s bytes={a['bytes']} err={(a['text'] or '')[:90]}", flush=True)
