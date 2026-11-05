#!/usr/bin/env python3
"""How many audit rounds each finding has survived, read from the audit results themselves.

    python3 tools/finding_rounds.py <project workspace> [--cap 3] [--json]

A finding is one check id on one subject. A round is one evaluation of that
subject by that audit: every file in `audit/<type>/<subject>/superseded/` and the
current `audit.yaml`, in the order they were evaluated. A finding that is still
open in the latest evaluation has survived every consecutive evaluation it has
been open in, and one that closed took that many rounds to close.

Rounds are counted across loops, not within one. Of the seven analysis loops the
Brudno project has run, every one stopped after two or three passes, so a finding
reaches its third round in a later loop or in an audit run outside one: the count
has to come from the results' own history and from nowhere else (D-298).

A finding the user accepted is closed from the day it was accepted, not open for
ever: `dispositions.yaml` is read for that, and without it one accepted Brudno
check reads as open for sixteen rounds. A check the auditor marked `closed`, and a
`NOT_RUN` it cannot measure by construction, are nobody's to close and are not
findings here, which is the rule `loop.py` counts open findings by.

The cap is three rounds (D-298). A finding still open after three is marked for
escalation: the project manager asks the user whether the approach should change,
rather than commissioning a fourth fix. Nothing here changes whether a finding is
true or what a FAIL blocks.
"""
import argparse
import json
import sys
from pathlib import Path

import yaml

CAP = 3


def read(p):
    try:
        return yaml.safe_load(Path(p).read_text()) or {}
    except (OSError, yaml.YAMLError):
        return {}


def accepted_on(workspace):
    """(audit, subject, check_id) -> the date the user accepted it, from dispositions.yaml."""
    out = {}
    for d in read(Path(workspace) / "dispositions.yaml").get("dispositions") or []:
        key = (d.get("audit"), str(d.get("subject")), d.get("check_id"))
        when = str(d.get("decided_at") or "")
        if all(key) and when:
            out[key] = when
    return out


def evaluations(subject_dir):
    """Every evaluation of one subject, oldest first: the superseded ones and the current."""
    docs = []
    for p in sorted((subject_dir / "superseded").glob("*.yaml")):
        doc = read(p)
        if doc:
            docs.append((str(doc.get("evaluated_at") or p.stem), doc))
    cur = read(subject_dir / "audit.yaml")
    if cur:
        docs.append((str(cur.get("evaluated_at") or "9999"), cur))
    return [d for _, d in sorted(docs, key=lambda t: t[0])]


def is_open(check, audit, subject, when, accepted):
    """The rule loop.py counts by, plus: accepted on or before this evaluation is closed."""
    if check.get("closed"):
        return False
    decided = accepted.get((audit, subject, check.get("check_id")))
    if decided and str(when)[:10] >= decided[:10]:
        return False
    st = check.get("status")
    return st in ("FAIL", "WARN") or (st == "NOT_RUN" and check.get("cause") != "unmeasurable")


def scan(workspace, cap=CAP):
    """Walk every subject once and return (finding runs, subject runs).

    A finding run is one stretch of consecutive evaluations in which one check was
    open: the rounds it took to close, or the rounds it has survived if it is still
    open in the latest evaluation. A finding raised, closed and raised again is two
    runs, because each closure took its own number of rounds. A subject run is the
    same for a whole subject, which is open while any check on it is: the figure
    comparable to a pull request's rounds, since a pull request passes only when all
    of its findings close.

    One walk, because reading a project's whole audit history is minutes of file
    reads over the shared filesystem and the dashboard does this every pass."""
    workspace = Path(workspace)
    accepted = accepted_on(workspace)
    rows, subject_runs = [], []
    for subject_dir in sorted((workspace / "audit").glob("*/*")):
        if not subject_dir.is_dir():
            continue
        audit, subject = subject_dir.parts[-2], subject_dir.parts[-1]
        docs = evaluations(subject_dir)
        if not docs:
            continue
        streak, last_seen, subject_streak = {}, {}, 0

        def close(cid, open_now=False):
            if streak.get(cid):
                rows.append({"audit": audit, "subject": subject, "check_id": cid,
                             "rounds": streak[cid], "open": open_now,
                             "last_seen": last_seen.get(cid),
                             "escalate": open_now and streak[cid] >= cap})
            streak[cid] = 0

        for doc in docs:
            when = doc.get("evaluated_at")
            seen, any_open = set(), False
            for ch in doc.get("checks") or []:
                cid = ch.get("check_id")
                if not cid or cid in seen:
                    continue
                seen.add(cid)
                if is_open(ch, audit, subject, when, accepted):
                    any_open = True
                    streak[cid] = streak.get(cid, 0) + 1
                    last_seen[cid] = when
                else:
                    close(cid)
            for cid in list(streak):          # a check the audit stopped reporting is closed
                if cid not in seen:
                    close(cid)
            if any_open:
                subject_streak += 1
            else:
                if subject_streak:
                    subject_runs.append(subject_streak)
                subject_streak = 0
        for cid in sorted(k for k, v in streak.items() if v):
            close(cid, open_now=True)
    return rows, subject_runs


def findings(workspace, cap=CAP):
    """Every finding run, open or closed. `scan` does the work."""
    return scan(workspace, cap)[0]


def shares(counts):
    """Mean rounds to close, and the share closed in one round, in three or more, in five or more."""
    n = len(counts)
    if not n:
        return {"closed": 0, "mean": None, "one_round": None, "three_or_more": None, "five_or_more": None}
    return {"closed": n,
            "mean": round(sum(counts) / n, 2),
            "one_round": round(sum(c == 1 for c in counts) / n, 3),
            "three_or_more": round(sum(c >= 3 for c in counts) / n, 3),
            "five_or_more": round(sum(c >= 5 for c in counts) / n, 3)}


def summary(workspace, cap=CAP):
    rows, by_subject = scan(workspace, cap)
    by_finding = [r["rounds"] for r in rows if not r["open"]]
    return {"cap": cap,
            "escalate": [r for r in rows if r["escalate"]],
            "open": [r for r in rows if r["open"]],
            "per_finding": shares(by_finding),
            "per_step": shares(by_subject)}


def fingerprint(workspace):
    """What the count depends on: how many result files there are and the newest change.

    A stat of the tree costs a second; parsing it costs a minute, and the dashboard
    asks every pass."""
    workspace = Path(workspace)
    n, newest = 0, 0.0
    for pat in ("audit/*/*/audit.yaml", "audit/*/*/superseded/*.yaml", "dispositions.yaml"):
        for f in workspace.glob(pat):
            try:
                n, newest = n + 1, max(newest, f.stat().st_mtime)
            except OSError:
                pass
    return {"files": n, "newest": round(newest, 3)}


def summary_cached(workspace, cache, cap=CAP):
    """`summary`, kept in `cache` (a YAML file) until a result file is added or changes."""
    cache, workspace = Path(cache), Path(workspace)
    fp = fingerprint(workspace)
    held = read(cache)
    key = str(workspace)
    entry = (held.get("projects") or {}).get(key) or {}
    if entry.get("fingerprint") == fp and entry.get("cap") == cap:
        return entry["summary"]
    s = summary(workspace, cap)
    held.setdefault("projects", {})[key] = {"fingerprint": fp, "cap": cap, "summary": s}
    try:
        cache.parent.mkdir(parents=True, exist_ok=True)
        tmp = cache.with_suffix(".tmp")
        tmp.write_text(yaml.safe_dump(held, sort_keys=False))
        tmp.replace(cache)
    except OSError:
        pass
    return s


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("workspace", help="the project workspace that holds audit/ and dispositions.yaml")
    ap.add_argument("--cap", type=int, default=CAP, help=f"rounds a finding may survive (default {CAP})")
    ap.add_argument("--json", action="store_true", help="print the summary as JSON")
    a = ap.parse_args(argv)
    s = summary(a.workspace, a.cap)
    if a.json:
        print(json.dumps(s, indent=2, default=str))
        return 0
    for r in s["escalate"]:
        print(f"escalate: {r['audit']}/{r['subject']} {r['check_id']}: open after {r['rounds']} rounds")
    f, p = s["per_finding"], s["per_step"]
    print(f"findings closed: {f['closed']}, mean rounds {f['mean']}, "
          f"one round {f['one_round']}, three or more {f['three_or_more']}, five or more {f['five_or_more']}")
    print(f"steps closed:    {p['closed']}, mean rounds {p['mean']}, "
          f"one round {p['one_round']}, three or more {p['three_or_more']}, five or more {p['five_or_more']}")
    print(f"open findings:   {len(s['open'])}, of which {len(s['escalate'])} at or past the cap of {s['cap']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
