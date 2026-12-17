"""What an answer holds, read the same way for every API: the ASINs of a search (each once, at any depth, under a key
named asin) and which of them are flagged sponsored; the offers of a product (the longest list of objects with a price
and a seller, each named by its seller, price and condition, so that a page an API repeats is seen as one)."""
import json, re

ASIN = re.compile(r"^[A-Z0-9]{10}$")


def _walk(x):
    yield x
    if isinstance(x, dict):
        for v in x.values():
            yield from _walk(v)
    elif isinstance(x, list):
        for v in x:
            yield from _walk(v)


def body(a):
    return a.get("json") if isinstance(a, dict) else None


def asins(a):
    """The ASINs of a search answer, in order, each once; and those flagged sponsored."""
    seen, sponsored = [], set()
    for d in _walk(body(a)):
        if not isinstance(d, dict):
            continue
        v = next((d[k] for k in d if k.lower() in ("asin", "product_asin", "data_asin")), None)
        if isinstance(v, str) and ASIN.match(v.upper()):
            v = v.upper()
            if v not in seen:
                seen.append(v)
            flags = [d[k] for k in d if "sponsor" in k.lower() or k.lower() in ("is_ad", "ad", "type")]
            if any(f is True or (isinstance(f, str) and "sponsor" in f.lower()) for f in flags):
                sponsored.add(v)
    return seen, sponsored


def _offerish(d):
    keys = " ".join(k.lower() for k in d)
    return isinstance(d, dict) and "price" in keys and any(w in keys for w in ("seller", "merchant", "sold_by", "shop"))


def offers(a):
    """The longest list of offers in the answer, each once by seller, condition and price."""
    best = []
    for x in _walk(body(a)):
        if isinstance(x, list) and x and all(isinstance(d, dict) for d in x):
            rows = [d for d in x if _offerish(d)]
            if len(rows) > len(best):
                best = rows
    return [_offer_key(d) for d in best]


def _pick(d, words):
    for k, v in d.items():
        if any(w in k.lower() for w in words):
            if isinstance(v, dict):
                v = next((v[x] for x in ("name", "id", "amount", "value", "raw", "title", "text") if v.get(x) not in (None, "")), v)
            if v not in (None, "", [], {}):
                return v
    return None


def _offer_key(d):
    """An offer, the same on every page an API repeats it: its seller, its price and its condition."""
    return json.dumps([_pick(d, ("seller", "merchant", "sold_by", "shop")), _pick(d, ("price",)),
                       _pick(d, ("condition",))], sort_keys=True, default=str)


def _flag(v):
    return v is True or (isinstance(v, str) and v.lower() in ("true", "sponsored", "amazon_paid"))


def search_rows(api, a):
    """The products of a search answer as the API sorts them: (asin, sponsored), read where each API puts them."""
    j = body(a)
    if api == "lobstr":
        rows = [(r.get("asin") or (r.get("ids") or {}).get("asin"), r.get("is_sponsored")) for r in (j or {}).get("results", [])]
    elif api == "rainforest":
        rows = [(r.get("asin"), r.get("sponsored")) for r in (j or {}).get("search_results", [])]
        rows += [(r.get("asin"), True) for b in (j or {}).get("ad_blocks", []) for r in b.get("products", [])]
    elif api == "scraperapi":
        rows = [(r.get("asin"), r.get("type") != "search_product" or r.get("is_sponsored")) for r in (j or {}).get("results", [])]
    elif api == "serpapi":
        rows = [(r.get("asin"), r.get("sponsored")) for r in (j or {}).get("organic_results", [])]
        for k in ("sponsored_results", "product_ads", "sponsored_brands"):
            for r in (j or {}).get(k, []) or []:
                if isinstance(r, dict):
                    for p in [r, *r.get("products", [])]:
                        if p.get("asin"):
                            rows.append((p.get("asin"), True))
    elif api == "oxylabs":
        res = ((j or {}).get("results") or [{}])[0].get("json", {}).get("results", {})
        rows = [(r.get("asin"), r.get("is_sponsored") or k == "paid") for k, v in res.items() if isinstance(v, list) for r in v]
    elif api == "dataforseo":
        items = (((j or {}).get("tasks") or [{}])[0].get("result") or [{}])[0].get("items") or []
        rows = [(r.get("data_asin") or r.get("asin"), r.get("type") == "amazon_paid") for r in items]
    elif api == "brightdata":
        rows = [(r.get("asin"), r.get("sponsored")) for r in (j if isinstance(j, list) else [])]
    elif api == "apify":
        rows = [(r.get("asin"), r.get("isSponsored")) for r in (j if isinstance(j, list) else [])]
    elif api == "scrapingbee":
        rows = [(r.get("asin"), r.get("is_sponsored")) for r in (j or {}).get("products", [])]
    elif api == "scrapingdog":
        rows = [(r.get("asin"), r.get("sponsored")) for r in (j or {}).get("results", [])]
        rows += [(r.get("asin"), True) for b in (j or {}).get("sponsored_brands", []) or [] for r in b.get("products", [])]
        rows += [(r.get("asin"), True) for r in (j or {}).get("sponsored_brand_videos", []) or []]
    elif api == "rapidapi":
        rows = [(r.get("asin"), r.get("is_sponsored")) for r in ((j or {}).get("data") or {}).get("products", [])]
    else:
        rows = [(x, x in asins(a)[1]) for x in asins(a)[0]]
    return [(x.upper(), _flag(s)) for x, s in rows if isinstance(x, str) and ASIN.match(x.upper())]
