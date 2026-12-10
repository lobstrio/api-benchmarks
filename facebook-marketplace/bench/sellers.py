"""The seller id each API's own listing answer gives, the one its seller call is fed with."""


def seller_id(api, answer):
    j = (answer or {}).get("json") or {}
    if api == "lobstr":
        r = (j.get("results") or [{}])[0]
        s = r.get("seller") or {}
        return s.get("user_id") or s.get("id")
    if api == "socialapis":
        d = (j.get("data") or {}).get("item_details") or {}
        s = d.get("marketplace_listing_seller") or d.get("seller") or {}
        return s.get("id")
