"""An operation's spec, <op>/spec.py: what is its own (its unit, its APIs and their prices, how its records are read
where that is specific), the engine's defaults for the rest. The searches are in <op>/inputs.json: `searches`, and
`depth`, the ids of the searches paged for the depth."""
import importlib.util, json
from engine import http


class API:
    """One API measured on the operation: its adapter (a class of engine/vendors/<vendor>.py, named after the operation)
    and its price on its best public plan: `call` dollars a call, or `record` dollars a record plus `run` dollars a
    call, for an API that charges by the record. `plan` says which plan and what a call costs, `source` where it was read.
    depth_pages: pages at most for the depth (DEPTH_PAGES by default); depth_budget: (dollars for the depth, dollars a
    run at most), for an API whose depth is one run (an Apify Actor): a search is not run when it could pass the budget;
    depth_reverse: the depth searches in the reverse order (the smallest first)."""

    def __init__(self, adapter, plan, source, call=None, record=None, run=None, name=None, depth_pages=None,
                 depth_budget=None, depth_reverse=False):
        self.adapter, self.plan, self.source = adapter, plan, source
        self.call, self.record, self.run = call, record, run
        self.name = name
        self.depth_pages, self.depth_budget, self.depth_reverse = depth_pages, depth_budget, depth_reverse


# What an operation leaves to the engine. A spec sets one by name to change it (the 5 first operations set some, to
# keep the files of their run of 27 and 28 December 2026 as they were written).
DEFAULTS = {
    "UNIT": "records",            # what a record is, in the plural: "videos", "products"...
    "OTHERS": {},                 # adapters of APIs left out of the tables: run them by naming them (run <op> 10 name)
    "KEYS": {},                   # key name an adapter asks for -> its name in .env for this operation
    "DEPTH_KEYS": {},             # the same, for the depth only
    "TIMEOUT": 120,               # seconds a call, unless the adapter says otherwise
    "FOLLOW_REDIRECTS": False,
    "P50": "median",              # or "rank": the nearest rank, as p95
    "DEPTH_PAGES": 10,
    "DEPTH_STOP_ON_REPEAT": False,  # stop the paging at a page that brings no new record
    "DEPTH_LABELS": {},           # depth search id -> how measures.json names it ('"query" on site' by default)
    # results/depth.json: what each search keeps, which means, the APIs in the order of the spec or of the files.
    "DEPTH_JSON": {"fields": ("unit", "rows", "calls", "stop", "pages"), "means": ("unit", "calls"),
                   "first_page_failed": True, "order": "apis"},
    "PRICES_HEADING": "## Prices used",
    "FINAL_NEWLINE": True,        # measures.json ends with a newline
}


class Op:
    def __init__(self, folder):
        self.folder = folder
        self.root = http.REPO / folder
        self.raw = self.root / "raw"
        self.results = self.root / "results"
        self.inputs = json.loads((self.root / "inputs.json").read_text())
        p = self.root / "spec.py"
        m = importlib.util.module_from_spec(importlib.util.spec_from_file_location(f"spec_{folder.replace('-', '_')}", p))
        m.__spec__.loader.exec_module(m)
        self.spec = m
        self.apis = m.APIS

    def __getattr__(self, name):
        if name in DEFAULTS:
            return getattr(self.spec, name, DEFAULTS[name])
        return getattr(self.spec, name)

    def hook(self, name):
        return getattr(self.spec, name, None)

    @property
    def operation(self):
        return self.inputs["operation"]

    @property
    def searches(self):
        return self.inputs["searches"]

    def depth_ids(self):
        return self.inputs.get("depth") or []

    def search(self, sid):
        return next(s for s in self.searches if s["id"] == sid)

    def adapter(self, name):
        return (self.apis[name].adapter if name in self.apis else self.OTHERS[name])

    def name(self, v):
        api = self.apis.get(v)
        return (api.name if api and api.name else v)


def load(folder, depth=False):
    folder = folder.rstrip("/").split("/")[-1]
    op = Op(folder)
    http.ROOT = op.root
    http.KEYS = {**op.KEYS, **(op.DEPTH_KEYS if depth else {})}
    http.TIMEOUT = op.TIMEOUT
    http.FOLLOW = op.FOLLOW_REDIRECTS
    return op


def read(adapter, answer, check_status=True):
    """The records of one answer, as the adapter reads them (a list of dicts with an `id`); none for a failed call."""
    if check_status and not http.ok(answer):
        return []
    try:
        return adapter.records(answer.get("json"))
    except Exception:
        return []


def distinct(records):
    return list(dict.fromkeys(r["id"] for r in records if r.get("id")))
