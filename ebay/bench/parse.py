"""Reads each API's answer, as it gives it, where it puts it:
    search_rows(api, json): a search's listings, in the answer's order: {id, price, currency, sponsored};
    listing(api, json): one listing's fields (title, price, condition, seller, item specifics, description, images,
        shipping), a value or None where the answer has none;
    profile(api, json): a seller's feedback score, positive %, items sold, member since, location;
    feedback(api, json): (the feedback entries, the total the answer states or None);
    sold_rows(api, json): sold listings: {id, price, currency, sold_on (YYYY-MM-DD) or None};
    count(api, step, json): what run.py logs a call returned.
Oxylabs answers eBay's page as HTML: its search rows are the distinct item numbers its HTML links to, nothing more."""
import re
from datetime import datetime

ITEM = re.compile(r"/itm/(?:[^/?\"']+/)?(\d{10,13})")



# The lines of eBay's item specifics block that are a listing's own fields elsewhere: memo23 returns all four as
# specifics, five APIs the condition, lobstr.io none (its condition, quantities, id and category are fields of their own).
# Left out, every API is counted on the same item specifics (17 on 255527717679, 24/12/2026).
OWN_LINES = {"condition", "quantity", "item number", "category"}


def _spec_name(x):
    if isinstance(x, dict):
        for k in ("name", "label", "key", "title", "specification_name"):
            if k in x:
                return x[k]
        return next(iter(x), "")
    return x


def _specs(items):
    names = list(items) if isinstance(items, dict) else [_spec_name(x) for x in _list(items)]
    return sum(1 for n in names if str(n).strip().rstrip(":").casefold() not in OWN_LINES)


def _walk(x):
    yield x
    if isinstance(x, dict):
        for v in x.values():
            yield from _walk(v)
    elif isinstance(x, list):
        for v in x:
            yield from _walk(v)


def longest(j):
    """The longest list of objects anywhere in an answer."""
    best = []
    for x in _walk(j):
        if isinstance(x, list) and x and all(isinstance(d, dict) for d in x) and len(x) > len(best):
            best = x
    return best


def _list(x):
    return x if isinstance(x, list) else []


def _d(x):
    return x if isinstance(x, dict) else {}


def _id(url):
    m = ITEM.search(url or "")
    return m.group(1) if m else None


def _cur(s):
    s = s or ""
    if "EUR" in s or "\u20ac" in s:
        return "EUR"
    if "$" in s or s.strip().startswith("US "):
        return "USD"
    return None


def _num(s):
    """A price as text ("$949.95", "EUR 649,95", "1.234,50 EUR") to a number."""
    if isinstance(s, (int, float)):
        return float(s)
    if not isinstance(s, str):
        return None
    t = re.sub(r"[^\d.,]", "", s.split(" to ")[0].split(" bis ")[0])
    if not t:
        return None
    if "," in t and (t.rfind(",") > t.rfind(".")):  # German style: 1.234,50
        t = t.replace(".", "").replace(",", ".")
    else:
        t = t.replace(",", "")
    try:
        return float(t)
    except ValueError:
        return None


def _oxy_html(j):
    r = (_list(_d(j).get("results")) or [{}])[0]
    return r.get("html") or r.get("content") or ""


# ---------------------------------------------------------------- A. search

def search_rows(api, j):
    j = j if isinstance(j, (dict, list)) else {}
    if api == "lobstr":
        return [{"id": r.get("id"), "price": _d(r.get("price")).get("amount"), "currency": _d(r.get("price")).get("currency"),
                 "sponsored": bool(r.get("sponsored"))} for r in _list(j.get("results"))]
    if api == "serpapi":
        out = []
        for r in _list(j.get("organic_results")):
            p = _d(r.get("price"))
            raw = p.get("raw") or _d(p.get("from")).get("raw")
            ext = p.get("extracted") if p.get("extracted") is not None else _d(p.get("from")).get("extracted")
            out.append({"id": r.get("product_id") or _id(r.get("link")), "price": ext, "currency": _cur(raw),
                        "sponsored": bool(r.get("sponsored"))})
        return out
    if api == "searchapi":
        return [{"id": r.get("item_id") or _id(r.get("link")), "price": r.get("extracted_price"), "currency": _cur(r.get("price")),
                 "sponsored": bool(r.get("is_sponsored"))} for r in _list(j.get("organic_results"))]
    if api == "scraperapi":
        return [{"id": _id(r.get("product_url")), "price": _d(r.get("item_price")).get("value"),
                 "currency": _d(r.get("item_price")).get("currency"), "sponsored": None} for r in _list(j.get("results"))]
    if api == "reefapi":
        return [{"id": r.get("item_id"), "price": _d(r.get("price")).get("value"), "currency": _d(r.get("price")).get("currency"),
                 "sponsored": None} for r in _list(_d(j.get("data")).get("results"))]
    if api == "scrapingdog":
        return [{"id": r.get("itemId") or _id(r.get("link")), "price": r.get("extracted_price"), "currency": _cur(r.get("price")),
                 "sponsored": bool(r.get("is_sponsored"))} for r in _list(j.get("search_results"))]
    if api == "oxylabs":
        ids = list(dict.fromkeys(ITEM.findall(_oxy_html(j))))
        return [{"id": i, "price": None, "currency": None, "sponsored": None} for i in ids]
    if api == "brightdata":
        return [{"id": r.get("product_id") or r.get("item_id") or _id(r.get("url")), "price": _num(r.get("price")),
                 "currency": r.get("currency"), "sponsored": None} for r in _list(j) if not r.get("error")]
    if api == "apify_memo23":
        return [{"id": str(r.get("itemId") or _id(r.get("url")) or ""), "price": r.get("priceValue"),
                 "currency": r.get("currency"), "sponsored": None} for r in _list(j) if not r.get("_analytics")]
    return []


# ---------------------------------------------------------------- B. one listing

def _desc(text, link):
    """A description as the answer gives it: its text and length, a link to eBay's description page only, or none."""
    if isinstance(text, str) and text.strip() and not text.strip().startswith("http"):
        # Counted as text the reader sees: an HTML description is measured without its tags, so 177 characters of
        # markup holding the seller's two sentences count 67, as the same two sentences given as plain text do.
        plain = re.sub(r"\s*\n\s*", "\n", re.sub(r"<[^>]+>", "\n", text)).strip()
        kind = "HTML" if plain != text.strip() else "text"
        return {"description": kind, "description_length": len(plain)}
    if (isinstance(text, str) and text.strip().startswith("http")) or link:
        return {"description": "link only", "description_length": None}
    return {"description": None, "description_length": None}


def listing(api, j):
    j = j if isinstance(j, (dict, list)) else {}
    f = {}
    if api == "lobstr":
        r = (_list(j.get("results")) or [{}])[0]
        f = {"title": r.get("title"), "price": _d(r.get("price")).get("amount"), "currency": _d(r.get("price")).get("currency"),
             "condition": r.get("condition"), "seller": _d(r.get("seller")).get("username"),
             "specifics": _specs(r.get("aspects")) if "aspects" in r else None,
             "images": len(_list(r.get("images"))) or (1 if r.get("image_url") else 0), "shipping": r.get("shipping"),
             **_desc(r.get("description"), None)}
    elif api == "serpapi":
        p, s = _d(j.get("product_results")), _d(j.get("seller_results"))
        groups = _list(_d(p.get("specifications")).get("groups"))
        spec = _specs([f for g in groups if g.get("type") == "about_this_item" for sec in _list(g.get("sections"))
                       for f in _list(sec.get("fields"))])
        bin_ = _d(_d(_d(p.get("buy")).get("buy_it_now")).get("price"))
        opts = _list(_d(p.get("shipping")).get("options"))
        ship = ("free" if opts and opts[0].get("free") else _d(opts[0].get("price")).get("amount")) if opts else None
        f = {"title": p.get("title"), "price": bin_.get("amount"), "currency": bin_.get("currency"), "condition": p.get("condition"),
             "seller": s.get("ssn") or s.get("username"), "specifics": spec, "images": len(_list(p.get("media"))),
             "shipping": ship, **_desc(None, p.get("full_description_link"))}
    elif api == "searchapi":
        it, pr = _d(j.get("item")), _d(j.get("product"))
        f = {"title": it.get("title"), "price": it.get("extracted_price"), "currency": _cur(it.get("price")),
             "condition": it.get("condition"), "seller": _d(it.get("seller")).get("username"), "specifics": 0,
             "catalog_specifics": sum(len(_list(s.get("specifications"))) for s in _list(pr.get("specifications"))),
             "images": len(_list(it.get("images"))), "shipping": it.get("shipping"),
             **_desc(it.get("item_description_from_seller"), None)}
    elif api == "scraperapi":
        f = {"title": j.get("title"), "price": _d(j.get("price")).get("value"), "currency": _d(j.get("price")).get("currency"),
             "condition": j.get("condition"), "seller": _d(j.get("seller")).get("name") or _d(j.get("seller")).get("username"),
             "specifics": _specs(j.get("item_specifics")), "images": len(_list(j.get("images"))),
             "shipping": j.get("shipping_notes") or _d(j.get("shipping_costs")).get("value"),
             **_desc(None, j.get("item_description_from_seller_url"))}
    elif api == "reefapi":
        it = _d(_d(j.get("data")).get("item"))
        f = {"title": it.get("title"), "price": _d(it.get("price")).get("value"), "currency": _d(it.get("price")).get("currency"),
             "condition": it.get("condition"), "seller": _d(it.get("seller")).get("username") or _d(it.get("seller")).get("name"),
             "specifics": _specs(_d(it.get("item_specifics"))), "images": len(_list(it.get("images"))),
             "shipping": "free" if _d(it.get("shipping")).get("free") else _d(it.get("shipping")).get("rate"),
             **_desc(it.get("description"), it.get("description_url"))}
    elif api == "scrapingdog":
        p = _d(j.get("product_results"))
        f = {"title": p.get("title"), "price": p.get("extracted_price"), "currency": _cur(p.get("price")),
             "condition": p.get("condition"), "seller": _d(p.get("seller")).get("name"),
             "specifics": _specs(p.get("specifications")),
             "images": len(_list(p.get("images"))), "shipping": _d(p.get("shipping_details")).get("shipping_cost"),
             **_desc(p.get("item_description_from_seller"), None)}
    elif api == "oxylabs":
        h = _oxy_html(j)
        f = {"title": None, "price": None, "currency": None, "condition": None, "seller": None, "specifics": None,
             "images": None, "shipping": None, "description": None, "description_length": None, "html_bytes": len(h)}
    elif api == "brightdata":
        r = next((x for x in _list(j) if not x.get("error")), {})
        f = {"title": r.get("title"), "price": _num(r.get("price")), "currency": r.get("currency"), "condition": r.get("condition"),
             "seller": r.get("seller_name"), "specifics": _specs(r.get("product_specifications")),
             "images": len(_list(r.get("images"))), "shipping": r.get("shipping"),
             **_desc(r.get("description_from_the_seller") or r.get("description"), None)}
    elif api == "apify_caffein":
        r = (_list(j) or [{}])[0]
        f = {"title": r.get("title"), "price": _num(r.get("price")), "currency": r.get("currency"), "condition": r.get("condition"),
             "seller": _d(r.get("seller")).get("username"), "specifics": _specs(_d(r.get("itemSpecifics"))),
             "images": len(_list(r.get("images"))), "shipping": r.get("shipping"), **_desc(r.get("description"), None)}
    elif api == "apify_memo23":
        r = (_list(j) or [{}])[0]
        f = {"title": r.get("title"), "price": r.get("priceValue"), "currency": r.get("currency"), "condition": r.get("condition"),
             "seller": r.get("sellerUsername"), "specifics": _specs(_d(r.get("itemSpecifics"))), "images": len(_list(r.get("images"))),
             "shipping": r.get("shipping"), **_desc(r.get("description"), None)}
    return f


# ---------------------------------------------------------------- C. seller

def profile(api, j):
    j = j if isinstance(j, (dict, list)) else {}
    if api == "lobstr":
        r = (_list(j.get("results")) or [{}])[0]
        fb = _d(r.get("feedback"))
        return {"feedback_score": fb.get("score"), "feedback_count": fb.get("count"), "positive_pct": fb.get("positive_percent"),
                "items_sold": r.get("sold_count"), "member_since": r.get("member_since"), "location": r.get("location"),
                "positive_12_months": _d(fb.get("last_12_months")).get("positive")}
    if api == "serpapi":
        s = _d(j.get("seller_results"))
        return {"feedback_score": s.get("rating"), "positive_pct": s.get("positive_feedback_in_percentage"),
                "items_sold": s.get("sold_count"), "member_since": s.get("joined_at"), "location": s.get("location")}
    if api == "searchapi":
        s = _d(j.get("seller"))
        return {"feedback_score": s.get("reviews"), "positive_pct": s.get("positive_feedback_percent"),
                "items_sold": s.get("extracted_items_sold"), "member_since": s.get("joined"), "location": s.get("location"),
                "positive_12_months": _d(_d(j.get("feedback_ratings")).get("positive")).get("twelve_months")}
    if api == "reefapi":
        s = _d(_d(j.get("data")).get("seller_profile"))
        return {"feedback_score": s.get("feedback_score"), "positive_pct": s.get("feedback_positive_pct"),
                "items_sold": s.get("items_sold_display"), "member_since": s.get("member_since_iso") or s.get("member_since"),
                "location": s.get("location"),
                "positive_12_months": _d(_d(s.get("feedback_ratings")).get("positive")).get("m12")}
    return {}


def feedback(api, j):
    j = j if isinstance(j, (dict, list)) else {}
    if api == "lobstr":
        return _list(j.get("results")), j.get("total")
    if api == "serpapi":
        return _list(j.get("seller_feedback")), None
    if api == "apify_memo23":
        return [{**r, "id": r.get("feedbackId")} for r in _list(j) if r.get("feedbackId")], None
    return [], None


# ---------------------------------------------------------------- D. sold

def _date(s):
    """A sale date as the answer writes it, to YYYY-MM-DD; None when it gives none."""
    if not s or not isinstance(s, str):
        return None
    s = s.strip()
    m = re.match(r"(\d{4}-\d{2}-\d{2})", s)
    if m:
        return m.group(1)
    t = re.sub(r"^(Sold|Ended|Verkauft)\s*", "", s, flags=re.I).strip()
    for fmt in ("%b %d, %Y", "%d %b %Y", "%B %d, %Y", "%m/%d/%Y", "%d.%m.%Y", "%b-%d-%y"):
        try:
            return datetime.strptime(t, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return None


def sold_rows(api, j):
    j = j if isinstance(j, (dict, list)) else {}
    if api == "lobstr":
        return [{"id": r.get("id"), "title": r.get("title"), "price": _d(r.get("price")).get("amount"),
                 "currency": _d(r.get("price")).get("currency"), "sold_on": r.get("sold_on"), "is_sold": r.get("is_sold"),
                 "sponsored": bool(r.get("sponsored"))} for r in _list(j.get("results"))]
    if api in ("serpapi", "searchapi", "scraperapi"):
        rows = search_rows(api, j)
        return [{**r, "sold_on": None, "is_sold": None} for r in rows]
    if api == "apify_caffein":
        out = []
        for r in _list(j):
            if r.get("error"):
                continue
            p = r.get("soldPrice") if r.get("soldPrice") is not None else r.get("price")
            out.append({"id": str(r.get("itemId") or r.get("id") or _id(r.get("url")) or ""), "title": r.get("title"),
                        "price": _num(p), "currency": r.get("soldCurrency") or r.get("currency"),
                        "sold_on": _date(r.get("endedAt") or r.get("soldDate") or r.get("dateSold") or r.get("soldAt")),
                        "is_sold": True})
        return out
    if api == "apify_memo23":
        return [{"id": str(r.get("itemId") or _id(r.get("url")) or ""), "title": r.get("title"), "price": r.get("priceValue"),
                 "currency": r.get("currency"), "sold_on": r.get("soldDateIso") or _date(r.get("soldDate")),
                 "is_sold": r.get("sold")} for r in _list(j) if not r.get("_analytics")]
    return []


def count(api, step, j):
    if step == "search":
        return len(search_rows(api, j))
    if step == "sold":
        return len(sold_rows(api, j))
    if step in ("feedback", "feedback_all"):
        return len(feedback(api, j)[0])
    if isinstance(j, list):
        return len(j)
    return len(longest(j))
