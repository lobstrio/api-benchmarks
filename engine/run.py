"""Runs the searches of inputs.json on the APIs of an operation, one attempt per call, no retry. The APIs run side by
side (one thread each), each through the searches one at a time in the same drawn order (inputs.json's date is the
seed), so that every API meets a search at about the same moment. An answer already on disk is not asked again (a run
can be resumed), unless it was refused for our own account (engine.http.void); a call refused because the plan's calls
at a time were all in progress (a key shared with other runs) is asked again 3 seconds later, 20 times at most.
Answers in raw/<api>/search/<search>.json (never committed).
--dry sends nothing and reads no key: it prints the requests the run would send, one JSON line each, whatever is on
disk.
Usage: python3 -m engine run <op> [how many searches] [api,api] [--dry]"""
import concurrent.futures, datetime, json, random, sys, time
from engine import http, spec


def ask(f):
    """One call through f(), asked again while our plan's calls at a time are all in progress."""
    for _ in range(20):
        at = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        a = f()
        if not http.busy(a):
            break
        time.sleep(3)
    return a, at


def api(op, name, searches):
    adapter = op.adapter(name)
    for i, s in enumerate(searches):
        p = op.raw / name / "search" / f"{s['id']}.json"
        if http.DRY is None and p.exists() and not http.void(json.loads(p.read_text())):
            continue
        http.TAG = {"api": name, "search": s["id"]}
        a, at = ask(lambda: adapter.search(s))
        a["at"] = at
        http.save(f"{name}/search/{s['id']}.json", a)
        if http.DRY is None:
            n = len(spec.distinct(spec.read(adapter, a)))
            print(f"{name:14} {i:3} {s['id']:36} status={a['status']} {a['seconds']}s {op.UNIT}={n} "
                  f"err={(a['text'] or '')[:80]}", flush=True)


def main(args):
    dry = "--dry" in args
    args = [a for a in args if a != "--dry"]
    op = spec.load(args[0])
    n = int(args[1]) if len(args) > 1 else None
    only = args[2].split(",") if len(args) > 2 else list(op.apis)
    searches = list(op.searches)
    random.Random(op.inputs["date"]).shuffle(searches)
    searches = searches[:n] if n else searches
    if dry:
        http.DRY = []
        for name in only:
            api(op, name, searches)
        print("\n".join(json.dumps(r) for r in http.DRY))
        return
    with concurrent.futures.ThreadPoolExecutor(len(only)) as pool:
        list(pool.map(lambda name: api(op, name, searches), only))


if __name__ == "__main__":
    main(sys.argv[1:])
