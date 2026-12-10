"""Picks the listings the get and seller jobs read: the 20 that the most APIs' searches returned (ties in the order the
APIs are listed in vendors.ALL, then their order in each answer). Writes listings.json."""
import json
from common import ROOT, RAW, listings, listing_id
from vendors import ALL

count, first, apis = {}, {}, {}
for api in ALL:
    f = RAW / api / "search" / "query-0.json"
    if not f.exists():
        continue
    for x in listings(json.loads(f.read_text()).get("json")):
        i = listing_id(x)
        if api in apis.setdefault(i, []):
            continue
        apis[i].append(api)
        count[i] = count.get(i, 0) + 1
        first.setdefault(i, len(first))
top = sorted(count, key=lambda i: (-count[i], first[i]))[:20]
(ROOT / "listings.json").write_text(json.dumps(
    [{"id": i, "url": f"https://www.facebook.com/marketplace/item/{i}/", "found_by": apis[i]} for i in top], indent=1))
print(f"{len(count)} distinct listings; picked {len(top)}:", [count[i] for i in top])
