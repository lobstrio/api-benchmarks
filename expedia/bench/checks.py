"""Two single calls that tell what a job left open, logged like the others (results/calls.jsonl):
    python3 bench/checks.py stayapi_page50   # StayAPI, per_page 50: its description says 50 at most, its parameter 5
    python3 bench/checks.py stayapi_last     # StayAPI, the last page (page 535 of 5 reviews): does it reach the end?
"""
import sys
from common import save
from run import line, log
from vendors import stayapi

CHECKS = {
    "stayapi_page50": ("stayapi", lambda: stayapi._get(0, per_page=50)),
    "stayapi_last": ("stayapi", lambda: stayapi._get(535)),
}

if __name__ == "__main__":
    for name in sys.argv[1:]:
        api, f = CHECKS[name]
        a = f()
        save(api, name, "1", a)
        log(line(api, name, 1, a))
