"""lobstr.io's operations past the four jobs, on job 4's company: its reviews (indeed/reviews/list) and its salaries
(indeed/salaries/list), the data the other APIs did not return. One call each; answers in raw/lobstr/extra/ (not
committed), a line per call in results/extra_calls.jsonl.

    python3 bench/extra.py
"""
import datetime, json, os, sys

sys.path.insert(0, os.path.dirname(__file__))
from vendors import lobstr  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMPANY = json.load(open(os.path.join(HERE, "inputs.json")))["jobs"]["4"]["company"]
CALLS = [("reviews/list", {"company": COMPANY}), ("salaries/list", {"company": COMPANY})]


def main():
    os.makedirs(os.path.join(HERE, "raw", "lobstr", "extra"), exist_ok=True)
    for op, options in CALLS:
        a = lobstr._run(op, options)
        j = a.get("json") or {}
        name = op.replace("/", "-")
        json.dump(a, open(os.path.join(HERE, "raw", "lobstr", "extra", f"{name}.json"), "w"), indent=1)
        row = {"api": "lobstr", "operation": f"indeed/{op}", "options": options, "status": a.get("status"),
               "seconds": a.get("seconds"), "records": len(j.get("results") or []), "has_more": j.get("has_more"),
               "billed": j.get("cost"), "at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
        open(os.path.join(HERE, "results", "extra_calls.jsonl"), "a").write(json.dumps(row) + "\n")
        print(json.dumps(row))


if __name__ == "__main__":
    main()
