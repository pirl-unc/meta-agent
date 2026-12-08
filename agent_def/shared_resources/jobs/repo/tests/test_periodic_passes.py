#!/usr/bin/env python3
"""Self-test for the broker's periodic list.

The cluster has no user crontab, so this program keeps the clock for every
recurring chore. What this pins is the clock itself: an entry runs when its
interval has elapsed and not before, each entry keeps its own stamp, an entry
naming work the program does not know is skipped with a line in the log, and a
chore that raises never stops the ones after it (D-281).

    python3 tests/test_periodic_passes.py
"""
import os
import pathlib
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import broker

FAILED = []


def expect(ok, what, detail=""):
    print(("ok    " if ok else "FAIL  ") + what + (f"  [{detail}]" if not ok and detail else ""))
    if not ok:
        FAILED.append(what)


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp())
    root = tmp / "jobs"
    root.mkdir()
    ran = []

    def quick(policy, r, queue, entry):
        ran.append(entry["name"])

    def angry(policy, r, queue, entry):
        ran.append(entry["name"])
        raise RuntimeError("this chore is broken")

    passes = [{"name": "often", "do": "quick", "every_seconds": 60},
              {"name": "rarely", "do": "quick", "every_seconds": 86400},
              {"name": "broken", "do": "angry", "every_seconds": 60},
              {"name": "nonsense", "do": "no such work", "every_seconds": 60},
              {"name": "clockless", "do": "quick", "every_seconds": 0}]
    old_list, old_kinds, old_log = broker.periodic_list, broker.PASS_KINDS, broker.log
    lines = []
    broker.periodic_list = lambda: passes
    broker.PASS_KINDS = {"quick": quick, "angry": angry}
    broker.log = lambda m: lines.append(m)
    try:
        broker.periodic_passes({}, root, [])
        expect(ran == ["often", "rarely", "broken"],
               f"every entry with an interval and known work runs the first time: {ran}")
        expect((root / ".last_often").exists() and (root / ".last_rarely").exists(),
               "each entry keeps its own stamp")
        expect(not (root / ".last_clockless").exists(),
               "an entry with no interval is not stamped as though it had run")
        expect(any("nonsense" in m for m in lines) and any("clockless" in m for m in lines),
               f"and both are said in the log: {lines}")
        expect(any("broken" in m and "RuntimeError" in m for m in lines),
               "a chore that raises is logged, and the ones after it still ran")

        ran.clear()
        broker.periodic_passes({}, root, [])
        expect(ran == [], f"nothing runs again inside its own interval: {ran}")

        old = time.time() - 120
        os.utime(root / ".last_often", (old, old))
        os.utime(root / ".last_rarely", (old, old))
        ran.clear()
        broker.periodic_passes({}, root, [])
        expect(ran == ["often"],
               f"only the entry whose own interval has elapsed runs again, and "
               f"the day-long one does not although its stamp moved: {ran}")
    finally:
        broker.periodic_list, broker.PASS_KINDS, broker.log = old_list, old_kinds, old_log

    # The list the released file actually carries, since a typo in it is silent.
    entries = broker.periodic_list()
    expect([e["name"] for e in entries] == ["digest_check", "revisits", "context_load",
                                            "instruction_set", "handoff_export"],
           f"periodic.yaml carries the five passes: {[e.get('name') for e in entries]}")
    weekly = [e for e in entries if e.get("every_seconds") == 604800]
    expect([e["name"] for e in weekly] == ["context_load", "instruction_set"],
           f"the two weekly measurements are the context load and the instruction set: "
           f"{[e.get('name') for e in weekly]}")
    expect(all("{meta_agent}" in " ".join(e.get("command") or []) for e in weekly),
           "and both run a tool of the Meta-Agent's, by the symbol site.yaml resolves")
    expect(all(e.get("do") in broker.PASS_KINDS for e in entries),
           "and each names work the program knows how to do")
    expect(all(int(e.get("every_seconds") or 0) > 0 for e in entries),
           "and each names an interval")

    print("\n" + ("every check passed" if not FAILED else f"{len(FAILED)} failed"))
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
