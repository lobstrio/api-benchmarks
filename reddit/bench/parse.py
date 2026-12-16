"""What an answer holds, read the same way for every API: the Reddit ids of its posts (search, subreddit) or of its
comments (comments), at any depth, each once, without the t3_ or t1_ prefix."""
import re

POST = re.compile(r"/comments/([a-z0-9]{5,10})(?:/|$)")
TEXT = ("body", "text", "comment", "content")
CID = ("comment_id", "id", "name")


def _list(api, job, j):
    """The answer's list of posts."""
    if isinstance(j, list):
        return [x for x in j if isinstance(x, dict) and (x.get("type") or x.get("dataType") or "post") == "post"]
    if not isinstance(j, dict):
        return []
    d = j.get("data") if isinstance(j.get("data"), dict) else j
    for k in ("results", "posts", "organic_results", "body"):
        v = d.get(k)
        if isinstance(v, dict):
            v = list(v.values())
        if isinstance(v, list) and v:
            return [x for x in v if isinstance(x, dict)]
    return []


def post_id(x):
    for k in ("url", "permalink", "link", "post_url"):
        m = POST.search(str(x.get(k) or ""))
        if m:
            return m.group(1)
    for k in ("post_id", "parsedId", "id"):
        v = str(x.get(k) or "")
        if re.fullmatch(r"(t3_)?[a-z0-9]{5,10}", v):
            return v.removeprefix("t3_")


def _comments(o, out):
    if isinstance(o, dict):
        d = o["data"] if o.get("kind") == "t1" and isinstance(o.get("data"), dict) else o
        if "title" not in d and any(isinstance(d.get(k), str) for k in TEXT) and d.get("type", "comment") == "comment" \
                and d.get("dataType", "comment") == "comment" and d.get("object", "comment") == "comment":
            for k in CID:
                v = str(d.get(k) or "")
                if re.fullmatch(r"(t1_)?[a-z0-9]{5,10}", v):
                    out.append(v.removeprefix("t1_"))
                    break
        for v in o.values():
            _comments(v, out)
    elif isinstance(o, list):
        for v in o:
            _comments(v, out)
    return out


def items(api, job, a):
    j = a.get("json") if isinstance(a, dict) else None
    if job == "comments":
        got = _comments(j, [])
    else:
        got = [post_id(x) for x in _list(api, job, j)]
    seen, out = set(), []
    for i in got:
        if i and i not in seen:
            seen.add(i)
            out.append(i)
    return out
