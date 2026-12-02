"""DataForSEO Google Reviews has no live mode: post one task per place (standard queue), then fetch each task.
Time is measured from the post to the first answer that holds the reviews (docs.dataforseo.com/v3/business_data)."""
import json, sys, time
sys.path.insert(0, ".")
import common, vendors

places = json.loads((common.ROOT / "places.json").read_text())
auth = vendors.dataforseo._auth()
t0 = time.time()
post = common.call("POST", "https://api.dataforseo.com/v3/business_data/google/reviews/task_post", headers=auth,
                   json=[{"place_id": p["place_id"], "depth": 20, "sort_by": "newest", "language_code": "en",
                          "location_code": 2840, "tag": p["place_id"]} for p in places])
common.save("dataforseo", "reviews_post", "all", post)
tasks = {t["data"]["tag"]: t["id"] for t in (post["json"] or {}).get("tasks", []) if t.get("id")}
print("posted", len(tasks), post["status"], flush=True)
pending = dict(tasks)
while pending and time.time() - t0 < 1800:
    time.sleep(20)
    for pid, tid in list(pending.items()):
        a = common.call("GET", f"https://api.dataforseo.com/v3/business_data/google/reviews/task_get/{tid}", headers=auth)
        t = ((a["json"] or {}).get("tasks") or [{}])[0]
        if t.get("status_code") == 20000 and t.get("result"):
            a["seconds"] = round(time.time() - t0, 1)        # post to ready
            common.save("dataforseo", "reviews", pid, a)
            pending.pop(pid)
            print(pid[:12], "ready", a["seconds"], "s", flush=True)
        elif t.get("status_code") not in (40601, 40602, 20000, None):
            common.save("dataforseo", "reviews", pid, a)
            pending.pop(pid)
            print(pid[:12], "error", t.get("status_code"), t.get("status_message"), flush=True)
print("left", len(pending))
