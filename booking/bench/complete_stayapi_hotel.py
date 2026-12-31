"""Run once on 31/12/2026: StayAPI's job 3 first called its details and rooms endpoints only (10:50 UTC); the rest of
the hotel is on three more endpoints (facilities, review scores, price calendar), called here once each, a few minutes
later, and added to the same answer as steps of job 3, attempt 1. One line in results/calls.jsonl.

    python3 bench/complete_stayapi_hotel.py
"""
import json, time
from common import RAW, INPUTS, save
from vendors import stayapi, _steps
from run import log, ok, billed
from parse import records

item = INPUTS["jobs"]["3"]["item"]
p = RAW / "stayapi" / "3" / f"{item}-1.json"
a = json.loads(p.read_text())
if any(s["step"] == "hotel/facilities" for s in a.get("steps") or []):
    raise SystemExit("already completed")
hid = stayapi._ids()["hotel_id"]
t0 = time.perf_counter()
rest = stayapi._rest(INPUTS, hid)
more = _steps(t0, rest)
a["json"].update(more["json"])
a["steps"] += more["steps"]
a["seconds"] = round(a["seconds"] + more["seconds"], 3)
a["bytes"] += more["bytes"]
a["completed"] = "facilities, review scores and price calendar called at " + time.strftime("%H:%M:%SZ", time.gmtime())
save("stayapi", "3", f"{item}-1", a)
log({"api": "stayapi", "job": "3", "item": item, "attempt": 1, "part": "rest of the hotel", "status": more["status"],
     "seconds": more["seconds"], "bytes": more["bytes"], "records": len(records("stayapi", "3", a["json"])),
     "billed": {"requests": sum(1 for s in more["steps"] if s["status"] == 200)}, "steps": more["steps"],
     "error": None if all(s["status"] == 200 for s in more["steps"]) else more.get("text")})
