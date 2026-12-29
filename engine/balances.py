"""What each account has left, by the APIs' own account routes, to measure what a run consumed (before and after):
raw/balances-<label>.json (never committed). No key is printed: each is told apart by the first 8 characters of its
sha256 (fp). An API whose module has no balance() (no such route), or whose key is not in .env, is left out.
--depth reads the accounts of the depth (DEPTH_KEYS); --dry sends nothing and prints the requests.
Usage: python3 -m engine balances <op> <label> [--depth] [--dry]"""
import datetime, hashlib, json, sys
from engine import http, spec


def fp(name):
    return hashlib.sha256(http.key(name).encode()).hexdigest()[:8] if name else None


def main(args):
    flags = {a for a in args if a.startswith("--")}
    args = [a for a in args if not a.startswith("--")]
    op = spec.load(args[0], depth="--depth" in flags)
    if "--dry" in flags:
        http.DRY = []
    out = {"at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
    for v in list(op.apis) + list(op.OTHERS):
        mod = sys.modules[op.adapter(v).__module__]
        if not hasattr(mod, "balance"):
            continue
        http.TAG = {"api": v}
        try:
            out[v] = {"fp": fp(getattr(mod, "KEY", None)), **mod.balance()}
        except KeyError:  # no key in .env for this API
            continue
    if http.DRY is not None:
        print("\n".join(json.dumps(r) for r in http.DRY))
        return
    http.save(f"balances-{args[1] if len(args) > 1 else 'now'}.json", out)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
