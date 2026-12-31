"""One-off of 31 December 2026: lobstr.io's job 3 again, once booking/hotels/get 1.1.0 (its description) and
booking/rooms/list 1.0.0 (every offer for the stay) went live, at about 12:40 UTC, after the four jobs had run
(10:42 to 11:04 UTC). The first answer stays in raw/ (attempt 1) and in results/calls.jsonl; this run is attempt 2,
two calls (hotels/get, then rooms/list), the same inputs. No other API is run again.

    python3 bench/rerun_lobstr_hotel.py"""
import json, os, sys

sys.path.insert(0, os.path.dirname(__file__))
from run import INPUTS, JOBS, attempts, billed, error_code, log, ok, records, save  # noqa: E402
from vendors import lobstr  # noqa: E402

done = attempts("lobstr", "3")
if len(done) != 1:
    sys.exit(f"expected one earlier attempt, found {len(done)}")
a = lobstr.hotel(INPUTS)
item = JOBS["3"]["item"]
save("lobstr", "3", f"{item}-2", a)
good = ok("lobstr", a)
recs = records("lobstr", "3", a["json"]) if good else []
log({"api": "lobstr", "job": "3", "item": item, "attempt": 2, "status": a.get("status"), "seconds": a.get("seconds"),
     "bytes": a.get("bytes"), "records": len(recs), "billed": billed("lobstr", a),
     "error": None if good else error_code("lobstr", a), "steps": a.get("steps"),
     "note": "run again after booking/hotels/get 1.1.0 and booking/rooms/list 1.0.0 went live"})
print(json.dumps(recs, indent=1, default=str)[:1500])
