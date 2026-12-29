"""python3 -m engine <command> <op> [...], from the root of the repo (README.md):
  run <op> [how many searches] [api,api] [--dry]     the searches of inputs.json, a first page each
  depth <op> [api,api] [--search <id>] [--dry]       the depth searches, paged
  report <op> [--check]                              results/ from the raw answers
  balances <op> <label> [--depth] [--dry]            what each account has left"""
import sys
from engine import balances, depth, report, run

COMMANDS = {"run": run.main, "depth": depth.main, "report": report.main, "balances": balances.main}

if len(sys.argv) < 3 or sys.argv[1] not in COMMANDS:
    print(__doc__)
    sys.exit(2)
COMMANDS[sys.argv[1]](sys.argv[2:])
