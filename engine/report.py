"""The measures of a run, per API, from the raw answers (raw/, never committed): results/depth.json (from raw/depth/,
engine.depth.summary), results/measures.json (the file the operation's page on lobstr.io reads), results/calls.ndjson
(one line per call) and results/summary.md (engine.summary).

Availability: the calls that returned at least one record (a call refused for our own account is left out,
engine.http.void). Records a call: the distinct ids of an answer (spec.read: where the API puts them), their mean over
the calls that returned records. Speed: the time of every call, failed calls included, its median (p50; or its nearest
rank, P50 "rank") and its 95th percentile (p95, nearest rank). Price: what the calls cost on each API's best public plan
(spec.API: a call, or a record and a run), over the records they returned; a call that returned nothing is not billed.
Depth: the mean over the depth searches of the distinct records reached and of the calls it took.
--check writes nothing: it says, file by file, whether results/ would change.
Usage: python3 -m engine report <op> [--check]"""
import json, statistics, sys
from engine import depth, http, spec, summary


def q(xs, p):
    """The nearest rank of the share p of xs."""
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p * (len(xs) - 1))))] if xs else None


def pct(xs):
    return round(100 * sum(xs) / len(xs), 1) if xs else None


class Ctx:
    """What the report read: per API its answers (search, answer, records) and the calls refused for our own account;
    the lines of calls.ndjson; results/depth.json."""
    def __init__(self, op):
        self.op, self.answers, self.voids, self.calls = op, {}, {}, []
        for v, api in op.apis.items():
            self.answers[v], self.voids[v] = [], 0
            for s in op.searches:
                p = op.raw / v / "search" / f"{s['id']}.json"
                if not p.exists():
                    continue
                a = json.loads(p.read_text())
                if http.void(a):
                    self.voids[v] += 1
                    continue
                records = spec.read(api.adapter, a)
                self.answers[v].append((s, a, records))
                line = {"vendor": v, "search": s["id"], "at": a.get("at"), "status": a.get("status"),
                        "seconds": a.get("seconds"), op.UNIT: len(spec.distinct(records))}
                if op.hook("call_fields"):
                    line.update(op.call_fields(v, a, records))
                self.calls.append(line)
        self.depth_json = None
        if any((op.raw / "depth").glob("*.json")):
            self.depth = depth.summary(op)
            self.depth_json = json.dumps(self.depth, indent=1)
        else:
            f = op.results / "depth.json"
            self.depth = json.loads(f.read_text()) if f.exists() else {}


def label(op, sid):
    """A depth search as measures.json names it."""
    s = op.search(sid)
    site = op.inputs.get("site")
    return op.DEPTH_LABELS.get(sid) or (f'"{s["query"]}" on {site}' if site else s["query"])


def measures(ctx):
    op, out = ctx.op, {}
    for v, api in op.apis.items():
        rows = ctx.answers[v]
        if not rows:
            continue
        counts = [len(spec.distinct(r)) for _, _, r in rows]
        secs = [a.get("seconds") or 0 for _, a, _ in rows]
        got = [c for c in counts if c]
        records = sum(got)
        cost = (api.call or 0) * len(got) + (api.record or 0) * records + (api.run or 0) * len(got)
        priced = api.call is not None or api.record is not None
        d = ctx.depth.get(v) or {}
        out[v] = {
            "calls": len(counts), "availability": pct([c > 0 for c in counts]),
            "records_per_call": round(float(statistics.mean(got)), 1) if got else None,
            "p50_s": q(secs, 0.5) if op.P50 == "rank" else round(statistics.median(secs), 3), "p95_s": q(secs, 0.95),
            "usd_per_1000_records": round(1000 * cost / records, 4) if priced and records else None,
            "price_basis": api.plan, "price_source": api.source,
            "depth_records": d.get("mean_" + op.UNIT), "depth_calls": d.get("mean_calls"),
        }
    return {"operation": op.operation, "ran": op.inputs["date"], "searches": len(op.searches), "unit": op.UNIT,
            "depth_searches": [label(op, x) for x in op.depth_ids()], "vendors": out}


def files(op):
    ctx = Ctx(op)
    res = (op.hook("measures") or measures)(ctx)
    out = {"measures.json": json.dumps(res, indent=1) + ("\n" if op.FINAL_NEWLINE else ""),
           "calls.ndjson": "".join(json.dumps(c) + "\n" for c in ctx.calls),
           "summary.md": (op.hook("summary") or summary.default)(res, ctx)}
    if ctx.depth_json is not None:
        out["depth.json"] = ctx.depth_json
    return out


def main(args):
    op = spec.load(args[0])
    out = files(op)
    if "--check" in args:
        same = True
        for name in ("measures.json", "summary.md", "depth.json", "calls.ndjson"):
            if name not in out:
                print(f"{op.folder}/results/{name}: not made (no raw/depth/)")
                continue
            f = op.results / name
            ok = f.exists() and f.read_text() == out[name]
            same &= ok
            print(f"{op.folder}/results/{name}: {'identical' if ok else 'DIFFERS'}")
        sys.exit(0 if same else 1)
    op.results.mkdir(exist_ok=True)
    for name, text in out.items():
        (op.results / name).write_text(text)
    print(out["summary.md"])


if __name__ == "__main__":
    main(sys.argv[1:])
