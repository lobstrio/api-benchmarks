"""Rainforest API (Traject Data): GET api.rainforestapi.com/request, 1 credit a request (docs.trajectdata.com/rainforestapi)."""
from engine.http import call, key
from engine import read
from engine.read import d

KEY = "RAINFOREST_API_KEY"


def balance():
    a = d(d(call("GET", "https://api.rainforestapi.com/account", params={"api_key": key(KEY)}, timeout=30)["json"]).get("account_info"))
    return {"credits_used": a.get("credits_used"), "credits_remaining": a.get("credits_remaining")}


class amazon_products_search:
    """type search, amazon_domain amazon.com, search_term, page."""
    def search(s):
        return amazon_products_search.page(s, 1, None)

    def page(s, n, prev):
        if n > 1:
            p = d(d(prev).get("json")).get("pagination") or {}
            if not (bool(p.get("next_page_link")) and (p.get("total_pages") or 0) > n - 1):
                return None
        return call("GET", "https://api.rainforestapi.com/request", params={
            "type": "search", "amazon_domain": "amazon.com", "search_term": s["query"], "page": n, "api_key": key(KEY)})

    def records(j):
        j = d(j)
        return read.products([(r, r.get("sponsored")) for r in j.get("search_results") or []] +
                             [(r, True) for r in read.inner(j.get("ad_blocks")) + read.inner(j.get("video_blocks"))])
