"""First answer of each job for each API (or those named), to read their formats; kept in raw/<api>/probe/."""
import json, sys
from concurrent.futures import ThreadPoolExecutor
from common import save
from vendors import ALL, INPUTS

JOBS = {"search": INPUTS["search"], "comments": INPUTS["post"], "subreddit": INPUTS["subreddit"]}


def one(api, job):
    a = getattr(ALL[api], job)(JOBS[job])
    if a is None:
        return api, job, None
    save(api, "probe", job, a)
    j = a.get("json")
    shape = list(j.keys())[:10] if isinstance(j, dict) else (f"list[{len(j)}]" if isinstance(j, list) else None)
    return api, job, f"{a['status']} {a['seconds']}s {a['bytes']}B {shape} {(a.get('text') or '')[:120] if a['status'] != 200 else ''}"


apis = sys.argv[2:] or list(ALL)
jobs = [sys.argv[1]] if len(sys.argv) > 1 and sys.argv[1] in JOBS else list(JOBS)
with ThreadPoolExecutor(10) as ex:
    for api, job, out in ex.map(lambda x: one(*x), [(a, j) for a in apis for j in jobs]):
        print(f"{api:18} {job:10} {out}")
