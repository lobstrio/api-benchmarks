"""results/summary.md: measures.json for a reader. default() serves an operation as it is; a spec adds its own lines
under the table (notes(res, ctx)), or writes the whole summary (summary(res, ctx)) from the blocks here."""


def order(vs):
    """The APIs, the most available first, then the fastest."""
    return sorted(vs, key=lambda v: (-(vs[v]["availability"] or 0), vs[v]["p50_s"] or 999))


def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]


def title(res, site=None):
    return f"# {res['operation']}: {res['searches']} searches{' on ' + site if site else ''}, {len(res['vendors'])} APIs ({res['ran']})"


def prices(ctx, res):
    vs = res["vendors"]
    return [f"- {ctx.op.name(v)}: {vs[v]['price_basis']} ({vs[v]['price_source']})" for v in order(vs)]


def default(res, ctx):
    op, vs, unit = ctx.op, res["vendors"], res["unit"]
    rows = []
    for v in order(vs):
        m = vs[v]
        rows.append([op.name(v), m["calls"], f"{m['availability']}%", m["records_per_call"], f"{m['p50_s']} s", f"{m['p95_s']} s",
                     m["usd_per_1000_records"] if m["usd_per_1000_records"] is not None else "no paid plan",
                     f"{m['depth_records']} ({m['depth_calls']})" if m["depth_records"] is not None else "not measured"])
    lines = [title(res, op.inputs.get("site")), ""]
    lines += table(["API", "Calls", f"Returned {unit}", f"{unit.capitalize()} a call", "p50", "p95", f"$ per 1,000 {unit}",
                    f"Depth: {unit} (calls)"], rows)
    lines += [""] + (op.notes(res, ctx) if op.hook("notes") else [
        "Depth: " + ", ".join(res["depth_searches"]) + f", each paged until the API stops or {op.DEPTH_PAGES} pages: the "
        f"mean of the distinct {unit} reached and of the calls it took (results/depth.json)."])
    lines += ["", op.PRICES_HEADING, ""] + prices(ctx, res)
    return "\n".join(lines) + "\n"
