"""lobstr.io's posts job, second step: instagram/posts/list gives the grid a visitor sees (no likes, comments or date),
so the likes, comments and date of each post come from instagram/posts/get, one call per post, as Apify does inside
its post scraper (billed as "post-details"). Reads the posts of lobstr.io's last T answers, calls posts/get once per
post (a second time only if the first failed), keeps each answer in raw/lobstr/TD/<shortcode>-<attempt>.json.
    python3 bench/lobstr_details.py"""
import json
from common import RAW, save
from vendors import lobstr
from run import ITEMS, attempts, key_of, ok, log


def main():
    for n, item in enumerate(ITEMS["T"], 1):
        done = attempts("lobstr", "T", key_of(item, n))
        if not done:
            continue
        for r in json.loads(done[-1].read_text())["json"].get("results") or []:
            key = r["shortcode"]
            prev = attempts("lobstr", "TD", key)
            if prev and ok("lobstr", json.loads(prev[-1].read_text())):
                continue
            if len(prev) >= 2:
                continue
            a = lobstr._run("posts/get", {"post": r["url"]})
            save("lobstr", "TD", f"{key}-{len(prev) + 1}", a)
            good = ok("lobstr", a)
            log({"api": "lobstr", "job": "TD", "item": key, "attempt": len(prev) + 1, "status": a.get("status"),
                 "seconds": a.get("seconds"), "bytes": a.get("bytes"),
                 "error": None if good else (a.get("text") or json.dumps(a.get("json")))[:300]})


if __name__ == "__main__":
    main()
