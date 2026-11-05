#!/usr/bin/env python3
"""Checks for finding_rounds.py, over audit results written for the purpose.

    python3 tools/test_finding_rounds.py

Each case is one the counter has to get right for the cap to mean anything: a
finding that survives four rounds and is still open, one that closed after two,
one the user accepted part way through, one the auditor marked closed, and a
NOT_RUN it cannot measure. The rounds are counted across the evaluations of one
subject, which is how a finding reaches its third round in a later loop (D-298).

The results are written under a temporary directory that the standard library
hands back when the run ends; nothing here deletes a file.
"""
import sys
import tempfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import finding_rounds as fr

FAILED = []
TOTAL = 0


def check(name, got, want):
    global TOTAL
    TOTAL += 1
    if got != want:
        FAILED.append(f"{name}: got {got!r}, wanted {want!r}")


def result(when, checks):
    return {"audit_type": "rationale", "evaluated_at": when,
            "subjects": [{"id": "A01"}], "checks": checks}


def write(ws, audit, subject, docs):
    """docs oldest first; the last one is the current audit.yaml."""
    d = Path(ws) / "audit" / audit / subject
    (d / "superseded").mkdir(parents=True, exist_ok=True)
    for doc in docs[:-1]:
        (d / "superseded" / f"{doc['evaluated_at'].replace(':', '')}.yaml").write_text(yaml.safe_dump(doc))
    (d / "audit.yaml").write_text(yaml.safe_dump(docs[-1]))


def cases(ws):
    ws = Path(ws)
    # One check open in four evaluations, one that closed in the second, one the
    # auditor closed, and a NOT_RUN it cannot measure.
    stuck = {"check_id": "R-A01-reason", "status": "FAIL"}
    fixed = {"check_id": "R-A01-scope", "status": "FAIL"}
    passed = {"check_id": "R-A01-scope", "status": "PASS"}
    shut = {"check_id": "R-A01-shut", "status": "WARN", "closed": True}
    cannot = {"check_id": "R-A01-cannot", "status": "NOT_RUN", "cause": "unmeasurable"}
    write(ws, "rationale", "A01", [
        result("2026-10-01T10:00:00+0000", [stuck, fixed, shut, cannot]),
        result("2026-10-02T10:00:00+0000", [stuck, passed, shut, cannot]),
        result("2026-10-03T10:00:00+0000", [stuck, passed, shut, cannot]),
        result("2026-10-04T10:00:00+0000", [stuck, passed, shut, cannot]),
    ])
    # A second subject whose one finding the user accepted on the third day.
    taken = {"check_id": "R-A02-reason", "status": "WARN"}
    write(ws, "rationale", "A02", [
        result("2026-10-01T10:00:00+0000", [taken]),
        result("2026-10-02T10:00:00+0000", [taken]),
        result("2026-10-03T10:00:00+0000", [taken]),
    ])
    (ws / "dispositions.yaml").write_text(yaml.safe_dump({"dispositions": [
        {"audit": "rationale", "subject": "A02", "check_id": "R-A02-reason",
         "decided_by": "Dante S Bortone", "decided_at": "2026-10-03"}]}))

    rows = {(r["subject"], r["check_id"]): r for r in fr.findings(ws)}
    check("the stuck finding's rounds", rows[("A01", "R-A01-reason")]["rounds"], 4)
    check("the stuck finding is open", rows[("A01", "R-A01-reason")]["open"], True)
    check("the stuck finding escalates", rows[("A01", "R-A01-reason")]["escalate"], True)
    check("the fixed finding's rounds", rows[("A01", "R-A01-scope")]["rounds"], 1)
    check("the fixed finding is closed", rows[("A01", "R-A01-scope")]["open"], False)
    check("the fixed finding does not escalate", rows[("A01", "R-A01-scope")]["escalate"], False)
    check("a check the auditor closed is no finding", ("A01", "R-A01-shut") in rows, False)
    check("an unmeasurable NOT_RUN is no finding", ("A01", "R-A01-cannot") in rows, False)
    check("an accepted finding stops counting", rows[("A02", "R-A02-reason")]["rounds"], 2)
    check("an accepted finding is closed", rows[("A02", "R-A02-reason")]["open"], False)
    check("an accepted finding does not escalate", rows[("A02", "R-A02-reason")]["escalate"], False)

    s = fr.summary(ws)
    check("one finding at the cap", len(s["escalate"]), 1)
    check("two findings closed", s["per_finding"]["closed"], 2)
    check("mean rounds to close", s["per_finding"]["mean"], 1.5)
    check("share closed in one round", s["per_finding"]["one_round"], 0.5)
    check("the subject still open is not counted as closed", s["per_step"]["closed"], 1)
    check("the subject that closed took two rounds", s["per_step"]["mean"], 2.0)
    check("a cap of five escalates nothing", len(fr.summary(ws, cap=5)["escalate"]), 0)


def main():
    with tempfile.TemporaryDirectory(prefix="finding_rounds_") as ws:
        cases(ws)
    for f in FAILED:
        print("FAIL:", f)
    print(f"{len(FAILED)} of {TOTAL} checks failed" if FAILED else f"ok: {TOTAL} checks passed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
