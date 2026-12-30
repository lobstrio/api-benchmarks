"""Jobs 1 to 3 again, minutes after a person loaded Google's classic Explore page and downloaded its CSVs (the ground
truth, google-csv/): Google's values move with the sample it draws, so the comparison is fair only at the same time.
One call per API and job, kept as raw/<api>/<job>/<item>-sync-<n>.json, a line each in results/sync_calls.jsonl:
    python3 bench/sync.py <label> serpapi apify dataforseo hasdata"""
import datetime, json, sys
from common import RAW, ROOT
from run import ALL, METHOD, JOBS, ok, save
from parse import records

label, apis = sys.argv[1], sys.argv[2:]
for api in apis:
    for job in ("1", "2", "3"):
        m = getattr(ALL[api], METHOD[job])
        if isinstance(m, str):
            continue
        j = JOBS[job]
        a = m(j)
        save(api, job, f"{j['item']}-sync-{label}", a)
        good = ok(api, a)
        row = {"label": label, "api": api, "job": job, "status": a.get("status"), "seconds": a.get("seconds"),
               "records": len(records(api, job, a["json"])) if good else 0,
               "at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
        with open(ROOT / "results" / "sync_calls.jsonl", "a") as f:
            f.write(json.dumps(row) + "\n")
        print(json.dumps(row), flush=True)
