"""Each API's records for a job, under the same names for every API (FIELDS), and Google's own (the classic Explore
page's widget data, raw/google/page-<n>.json):
- 1: one record per point: date (the point's first day, YYYY-MM-DD), values (one per term, in the terms' order),
  partial (the last, unfinished point);
- 2: one record per region: code (US-CA), name, value;
- 3: one record per row: query, value (0 to 100 for top, the rise in % for rising, "Breakout" kept as Google writes
  it), kind (top or rising), link;
- 4: one record per trend: title, volume, increase, started, queries (the searches the trend groups), news.
A field counts as given when one record of the API's answer holds a value."""
import datetime, html, json, re
from common import RAW

FIELDS = {"1": ["date", "values", "partial"], "2": ["code", "name", "value"], "3": ["query", "value", "kind", "link"],
          "4": ["title", "volume", "increase", "started", "queries", "news"]}


def g(d, *paths):
    """The first value found at one of the dotted paths ("a.b.0.c"), None when none holds one."""
    for p in paths:
        x = d
        for part in p.split("."):
            if isinstance(x, dict):
                x = x.get(part)
            elif isinstance(x, list) and part.isdigit() and int(part) < len(x):
                x = x[int(part)]
            else:
                x = None
            if x is None:
                break
        if x not in (None, "", [], {}):
            return x
    return None


def day(ts=None, text=None):
    """A point's first day: from a Unix time (Google's weekly points start at 00:00 UTC) or a date text."""
    if ts not in (None, ""):
        return datetime.datetime.fromtimestamp(int(ts), datetime.UTC).strftime("%Y-%m-%d")
    if text:
        t = str(text)[:10]
        try:
            return datetime.date.fromisoformat(t).isoformat()
        except ValueError:
            pass
        for fmt in ("%b %d, %Y", "%b %d %Y"):
            try:
                first = str(text).replace("\u2009", " ").split("\u2013")[0].split(" - ")[0].strip()
                if "," not in first and "," in str(text):  # "Dec 28 - Jan 3, 2026": the year is at the end
                    first = f"{first}, {str(text).rsplit(',', 1)[1].strip()}"
                return datetime.datetime.strptime(first, fmt).strftime("%Y-%m-%d")
            except ValueError:
                continue
    return None


def num(v):
    """A value as Google gives it: an integer, or a text such as "Breakout" or "+250%" kept as is."""
    if isinstance(v, bool) or v is None:
        return v
    if isinstance(v, (int, float)):
        return int(v) if float(v).is_integer() else v
    s = str(v).strip()
    if s.replace(",", "").lstrip("+").rstrip("%").isdigit():
        return int(s.replace(",", "").lstrip("+").rstrip("%"))
    return s


# Google's own, from the classic Explore page.
def google(page=None):
    """{"1": records, "2": records, "3": records} from the widget data the page got for "coffee" and "tea"."""
    ps = sorted((RAW / "google").glob("page-*.json"))
    if not ps:
        return None
    p = json.loads((page or ps[-1]).read_text())
    out = {}
    for r in p["responses"]:
        j, req, u = r.get("json"), r.get("req") or {}, r["url"]
        if not isinstance(j, dict):
            continue
        if "/widgetdata/multiline" in u:
            out["1"] = [{"date": day(t.get("time")), "values": [num(v) for v in t.get("value") or []],
                         "partial": bool(t.get("isPartial"))} for t in g(j, "default.timelineData") or []]
        elif "/widgetdata/comparedgeo" in u and len(req.get("comparisonItem") or []) == 1 and kw(req) == ["coffee"]:
            out["2"] = [{"code": x.get("geoCode"), "name": x.get("geoName"), "value": num((x.get("value") or [None])[0]),
                         "has_data": (x.get("hasData") or [None])[0]} for x in g(j, "default.geoMapData") or []]
        elif "/widgetdata/relatedsearches" in u and kw(req) == ["coffee"] and "QUERIES" in json.dumps(req).upper():
            rows = []
            for kind, lst in zip(("top", "rising"), g(j, "default.rankedList") or []):
                for x in lst.get("rankedKeyword") or []:
                    rows.append({"query": x.get("query"), "value": num(x["formattedValue"] if kind == "rising"
                                                                       and x.get("formattedValue") == "Breakout"
                                                                       else x.get("value")),
                                 "kind": kind, "link": x.get("link")})
            out["3"] = rows
    return out


def kw(req):
    """The terms of a widget's request."""
    terms = []
    for c in req.get("comparisonItem") or []:
        for k in g(c, "complexKeywordsRestriction.keyword") or []:
            terms.append(k.get("value"))
    for k in g(req, "restriction.complexKeywordsRestriction.keyword") or []:
        terms.append(k.get("value"))
    return terms


# Each API's records, under our names.
def records(api, job, j):
    try:
        return _records(api, job, j) or []
    except (AttributeError, TypeError, KeyError, IndexError):
        return []


def _vals(values, key="extracted_value"):
    return [num(v.get(key, v.get("value"))) if isinstance(v, dict) else num(v) for v in values or []]


def _records(api, job, j):
    if api == "lobstr":
        rs = j.get("results") or []
        if job == "4":
            return [{"title": r.get("query"), "volume": r.get("search_volume"), "increase": r.get("increase_percent"),
                     "started": r.get("started_at"), "queries": r.get("queries"), "news": g(r, "news", "articles")}
                    for r in rs]
        if job == "1":  # pending: the brief's record, a point with its date, a value per term and whether it is partial
            return [{"date": day(text=g(r, "date", "start_date", "starts_at")),
                     "values": [num(v) for v in (r.get("values") or [])] if isinstance(r.get("values"), list)
                     else list((r.get("values") or {}).values()), "partial": r.get("is_partial")} for r in rs]
        if job == "2":
            return [{"code": g(r, "code", "geo.code"), "name": g(r, "name", "geo.name"), "value": num(g(r, "value"))}
                    for r in rs]
        if job == "3":
            return [{"query": r.get("query"), "value": num(r.get("value")), "kind": r.get("kind"),
                     "link": g(r, "url", "explore_url", "source_url")} for r in rs]

    if api == "serpapi":
        if job == "1":
            return [{"date": day(t.get("timestamp"), t.get("date")), "values": _vals(t.get("values")),
                     "partial": t.get("partial_data")} for t in g(j, "interest_over_time.timeline_data") or []]
        if job == "2":
            return [{"code": x.get("geo"), "name": x.get("location"), "value": num(x.get("extracted_value", x.get("value")))}
                    for x in j.get("interest_by_region") or []]
        if job == "3":
            return [{"query": x.get("query"), "value": num("Breakout" if x.get("value") == "Breakout" else x.get("extracted_value")),
                     "kind": kind, "link": x.get("link")}
                    for kind in ("top", "rising") for x in g(j, f"related_queries.{kind}") or []]
        if job == "4":
            return [{"title": x.get("query"), "volume": x.get("search_volume"), "increase": x.get("increase_percentage"),
                     "started": x.get("start_timestamp"), "queries": x.get("trend_breakdown"),
                     "news": g(x, "news", "articles")} for x in j.get("trending_searches") or []]

    if api == "apify":
        items = [i for i in j if isinstance(i, dict)] if isinstance(j, list) else []
        if not items:
            return []
        it = items[0]
        if job == "1":
            return [{"date": day(t.get("time")), "values": [num(v) for v in t.get("value") or []],
                     "partial": t.get("isPartial")} for t in it.get("interestOverTime_timelineData") or []]
        if job == "2":
            return [{"code": x.get("geoCode"), "name": x.get("geoName"), "value": num((x.get("value") or [None])[0])}
                    for x in it.get("interestBySubregion") or []]
        if job == "3":
            return [{"query": x.get("query"), "value": num(x["formattedValue"] if x.get("formattedValue") == "Breakout"
                                                           else x.get("value")),
                     "kind": kind, "link": x.get("link")}
                    for kind in ("top", "rising") for x in it.get(f"relatedQueries_{kind}") or []]

    if api == "dataforseo":
        items = g(j, "tasks.0.result.0.items") or []
        want = {"1": "google_trends_graph", "2": "google_trends_map", "3": "google_trends_queries_list"}[job]
        it = next((i for i in items if i.get("type") == want), {})
        if job == "1":
            return [{"date": day(text=t.get("date_from")), "values": [num(v) for v in t.get("values") or []],
                     "partial": t.get("missing_data")} for t in it.get("data") or []]
        if job == "2":
            return [{"code": x.get("geo_id"), "name": x.get("geo_name"), "value": num((x.get("values") or [None])[0])}
                    for x in it.get("data") or []]
        if job == "3":
            return [{"query": x.get("query"), "value": num(x.get("value")), "kind": kind, "link": x.get("link")}
                    for kind in ("top", "rising") for x in g(it, f"data.{kind}") or []]

    if api == "hasdata":
        if job == "1":
            return [{"date": day(t.get("timestamp"), t.get("date")), "values": _vals(t.get("values"), "extractedValue"),
                     "partial": t.get("isPartial")} for t in g(j, "interestOverTime.timelineData") or []]
        if job == "2":
            rows = g(j, "geoMap", "interestByRegion", "interestBySubregion") or []
            return [{"code": x.get("geo"), "name": x.get("location"),
                     "value": num(_vals(x.get("values"), "extractedValue")[0] if x.get("values") else x.get("value"))}
                    for x in rows]
        if job == "3":
            return [{"query": x.get("query"), "value": num("Breakout" if x.get("value") == "Breakout" else
                                                           x.get("extractedValue", x.get("value"))),
                     "kind": kind, "link": x.get("link")}
                    for kind in ("top", "rising") for x in g(j, f"relatedQueries.{kind}") or []]

    if api == "brightdata":  # job 4: the Trending Now page as HTML (its first page of 25), one row a trend
        if job == "4" and isinstance(j, dict) and j.get("html"):
            out = []
            for row in re.findall(r"<tr\b[^>]*>(.*?)</tr>", j["html"], re.S):
                text = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", row))).strip()
                m = re.match(r"(.+?) (\d[\d.,]*[KM]?\+) searches", text)
                if not m:
                    continue
                inc = re.search(r"arrow_upward ([\d,]+)%", text)
                started = re.search(r"(\d+ (?:minute|hour|day)s? ago)", text)
                out.append({"title": m.group(1), "volume": m.group(2), "increase": num(inc.group(1)) if inc else None,
                            "started": started.group(1) if started else None,
                            "queries": list(dict.fromkeys(re.findall(r'data-term="([^"]*)"', row))) or None,
                            "news": None})
            return out
        return []
    return []
