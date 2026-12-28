"""The homes of one answer, per API: a list of dicts, each with the home's zpid (`id`) and its record as returned."""


def _rows(vendor, j):
    if vendor == "lobstr":
        return [(x.get("id"), x) for x in (j or {}).get("results") or []] if isinstance(j, dict) else []
    if vendor == "apify":
        return [(x.get("zpid"), x) for x in j if isinstance(x, dict) and x.get("zpid")] if isinstance(j, list) else []
    if vendor == "hasdata":
        return [(x.get("id"), x) for x in (j or {}).get("properties") or []] if isinstance(j, dict) else []
    if vendor == "realtyapi":
        return [((x.get("property") or {}).get("zpid"), x.get("property") or {}) for x in (j or {}).get("searchResults") or []] \
            if isinstance(j, dict) else []
    if vendor == "openwebninja":
        d = (j or {}).get("data") if isinstance(j, dict) else None
        return [(x.get("zpid"), x) for x in d if isinstance(x, dict)] if isinstance(d, list) else []
    if vendor == "zillapi":
        return [(x.get("zpid"), x) for x in (j or {}).get("data") or []] if isinstance(j, dict) else []
    return []


def homes(vendor, answer):
    if not answer or answer.get("status") not in (200, 201):
        return []
    return [{"id": str(i), "record": r} for i, r in _rows(vendor, answer.get("json")) if i is not None]
