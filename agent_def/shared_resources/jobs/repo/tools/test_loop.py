#!/usr/bin/env python3
"""Self-test of tools/loop.py's parts that need no Slurm: the inbox item it writes,
the audit-view count, the commit wait and the "analysis made a change" test.
    python3 tools/test_loop.py   (ends with '0 expectation(s) failed')"""
import sys
import tempfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import loop  # noqa: E402

failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


contract = sorted(Path("/managed/agent_resources/contracts/versions").glob("v*")) if Path("/managed/agent_resources/contracts/versions").exists() else []
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    root = tmp / "jobs"; (root / "spool" / "proj").mkdir(parents=True)
    project = tmp / "project"; (project / "workspace" / "meta_comms" / "inbox").mkdir(parents=True)
    loop.ROOT = root
    loop.setup_of = lambda agent: project if agent == "proj" else None   # the registry's answer
    p = loop.add_item("proj", "Analysis loop pass 1: close the audit findings", loop.analysis_item_body(1))
    expect(p.exists() and p.read_text().startswith("---\ntitle: Analysis loop pass 1") and "priority: before-other-work" in p.read_text(),
           "an inbox item in the Meta-Agent's format")
    p2 = loop.add_item("proj", "Analysis loop pass 1: close the audit findings", "again")
    expect(p2 != p and p2.exists(), "a second item of the same title on the same day gets its own file")
    if contract:
        (project / "contract.lock.yaml").write_text(yaml.safe_dump({"contract": {"version": contract[-1].name, "commit": "0" * 40, "path": str(contract[-1])}}))
        ws = project / "workspace"
        (ws / "claims").mkdir(); (ws / "artifacts" / "A01_x").mkdir(parents=True); (ws / "audit" / "rationale" / "A01").mkdir(parents=True)
        (ws / "artifacts" / "A01_x" / "manifest.yaml").write_text(yaml.safe_dump({"artifact_id": "A01", "output": {"path": "d", "sha256": "a" * 64}, "created_at": "2026-01-01T00:00:00+0000"}))
        (ws / "claims" / "claims.yaml").write_text(yaml.safe_dump({"claims": [{"claim_id": "C001", "status": "stated", "kind": "descriptive", "importance": "main", "statement": "x", "evidence": [{"id": "A01", "role": "data"}]}]}))
        (ws / "audit" / "rationale" / "A01" / "audit.yaml").write_text(yaml.safe_dump({"audit_type": "rationale", "status": "WARN", "evaluated_at": "2026-02-01T00:00:00+0000", "subjects": [{"id": "A01", "sha256": "a" * 64}]}))
        c, s, by = loop.audit_counts(project)
        expect(c == 1 and s == 1 and by.get("WARN") == 1, f"audit_counts reads the view: {c} claim, {s} subject, {by}")
        (ws / "audit" / "rationale" / "A01" / "audit.yaml").write_text(yaml.safe_dump({"audit_type": "rationale", "status": "PASS", "evaluated_at": "2026-02-01T00:00:00+0000", "subjects": [{"id": "A01", "sha256": "a" * 64}]}))
        c, s, by = loop.audit_counts(project)
        expect(c == 0 and s == 0, "a PASS view counts zero")
        checks = [{"check_id": "R-A01-001", "status": "PASS"}, {"check_id": "R-A01-002", "status": "WARN", "cause": "declaration"},
                  {"check_id": "R-A01-003", "status": "NOT_RUN", "cause": "unmeasurable"}, {"check_id": "R-A01-004", "status": "NOT_RUN", "cause": "defect"}]
        (ws / "audit" / "rationale" / "A01" / "audit.yaml").write_text(yaml.safe_dump({"audit_type": "rationale", "status": "WARN", "evaluated_at": "2026-02-01T00:00:00+0000", "subjects": [{"id": "A01", "sha256": "a" * 64}], "checks": checks}))
        n, by = loop.open_findings(project)
        expect(n == 2 and by == {"rationale": 2}, f"open findings count FAIL, WARN and a closable NOT_RUN, not an unmeasurable one: {n} {by}")
        closed = checks + [{"check_id": "R-A01-005", "status": "WARN", "cause": "precision", "closed": True}]
        (ws / "audit" / "rationale" / "A01" / "audit.yaml").write_text(yaml.safe_dump({"audit_type": "rationale", "status": "WARN", "evaluated_at": "2026-02-01T00:00:00+0000", "subjects": [{"id": "A01", "sha256": "a" * 64}], "checks": closed}))
        n, by = loop.open_findings(project)
        expect(n == 2 and by == {"rationale": 2}, f"a check the auditor marked closed is not an open finding: {n} {by}")
        (ws / "audit" / "rationale" / "A01" / "audit.yaml").write_text(yaml.safe_dump({"audit_type": "rationale", "status": "PASS", "evaluated_at": "2026-02-01T00:00:00+0000", "subjects": [{"id": "A01", "sha256": "b" * 64}], "checks": checks[:1]}))
        view = loop.audit_view(project)
        n, by = loop.open_findings(project, view)
        expect(loop.stale_cells(view) == 1 and n == 1 and by == {"stale": 1}, f"a STALE cell counts as one open finding: {n} {by}")
    else:
        print("skip audit_counts: no contract worktree here")

    # Findings nobody can close are not counted, whatever the contract version here:
    # the view is passed in, so these cases need no worktree (contract 0.1.56's
    # accepted_checks and superseded_claims).
    p2 = tmp / "project2"
    (p2 / "workspace" / "audit" / "statistics" / "C002").mkdir(parents=True)
    (p2 / "workspace" / "audit" / "rationale" / "A01").mkdir(parents=True)
    (p2 / "workspace" / "audit" / "statistics" / "C002" / "audit.yaml").write_text(yaml.safe_dump(
        {"audit_type": "statistics", "status": "FAIL", "subjects": [{"id": "C002", "sha256": "a" * 64}],
         "checks": [{"check_id": "S-C002-uncertainty", "status": "FAIL", "cause": "defect"}]}))
    (p2 / "workspace" / "audit" / "rationale" / "A01" / "audit.yaml").write_text(yaml.safe_dump(
        {"audit_type": "rationale", "status": "WARN", "subjects": [{"id": "A01", "sha256": "a" * 64}],
         "checks": [{"check_id": "R-A01-reason", "status": "WARN", "cause": "declaration"}]}))
    empty = {"claims": [], "subjects": []}
    n, by = loop.open_findings(p2, dict(empty))
    expect(n == 2 and by == {"statistics": 1, "rationale": 1}, f"both findings count when neither is settled: {n} {by}")
    n, by = loop.open_findings(p2, dict(empty, superseded_claims=["C002"]))
    expect(n == 1 and by == {"rationale": 1}, f"a finding in a superseded claim's result is nobody's to close: {n} {by}")
    n, by = loop.open_findings(p2, dict(empty, accepted_checks=["R-A01-reason"]))
    expect(n == 1 and by == {"statistics": 1}, f"a finding the project has accepted is not open work: {n} {by}")
    n, by = loop.open_findings(p2, dict(empty, superseded_claims=["C002"], accepted_checks=["R-A01-reason"]))
    expect(n == 0 and by == {}, f"the 2026-10-14 impasse counts zero: {n} {by}")

    # The commit wait and the change test, on a throwaway repository.
    import subprocess
    repo = tmp / "repo"; (repo / "workspace" / "audit" / "rationale").mkdir(parents=True)
    def sh(*a): return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, check=True)
    sh("init", "-q"); sh("config", "user.email", "t@t"); sh("config", "user.name", "t")
    (repo / "workspace" / "a.txt").write_text("1\n"); sh("add", "-A"); sh("commit", "-q", "-m", "analysis")
    before = loop.last_commit(repo, *loop.ANALYSIS_PATHSPEC)
    (repo / "workspace" / "audit" / "rationale" / "r.yaml").write_text("x\n"); sh("add", "-A"); sh("commit", "-q", "-m", "audit")
    expect(loop.last_commit(repo, *loop.ANALYSIS_PATHSPEC) == before, "an audit-results commit does not count as an analysis change")
    expect(loop.last_commit(repo, "workspace") != before, "but it does move the last commit under workspace/")
    (repo / "workspace" / "a.txt").write_text("2\n")
    sh("add", "-A"); sh("commit", "-q", "-m", "analysis 2")
    expect(loop.last_commit(repo, *loop.ANALYSIS_PATHSPEC) != before, "the analysis commit moves the analysis subtree's last commit")

    # The loop commits its own workspace (D-53): analysis now, audit results batched.
    repo2 = tmp / "repo2"; (repo2 / "workspace" / "audit" / "rationale").mkdir(parents=True)
    (repo2 / "workspace" / "scientific_context").mkdir()
    def sh2(*a): return subprocess.run(["git", "-C", str(repo2), *a], capture_output=True, text=True, check=True)
    sh2("init", "-q"); sh2("config", "user.email", "t@t"); sh2("config", "user.name", "t")
    (repo2 / "workspace" / "scripts").mkdir(); (repo2 / "workspace" / "scripts" / "a.R").write_text("1\n")
    sh2("add", "-A"); sh2("commit", "-q", "-m", "base")
    (repo2 / "workspace" / "meta_comms").mkdir(parents=True)
    (repo2 / "workspace" / "meta_comms" / "commit_message.md").write_text("Close A01 by declaration\n")
    (repo2 / "workspace" / "scripts" / "a.R").write_text("2\n")
    (repo2 / "workspace" / "audit" / "rationale" / "A01.yaml").write_text("status: WARN\n")
    a_before = loop.last_commit(repo2, *loop.ANALYSIS_PATHSPEC)
    head = loop.commit_analysis(repo2, "brudno")
    expect(head != a_before, "commit_analysis commits the workspace and moves the analysis subtree HEAD")
    msg = subprocess.run(["git", "-C", str(repo2), "log", "-1", "--format=%s"], capture_output=True, text=True).stdout
    expect(msg.startswith("Close A01 by declaration"), f"commit_analysis uses the session's commit message: {msg.strip()}")
    left = subprocess.run(["git", "-C", str(repo2), "status", "--porcelain"], capture_output=True, text=True).stdout
    expect("workspace/audit" in left, "commit_analysis leaves the audit results uncommitted (they are batched)")
    nfiles = loop.commit_audit_results(repo2, "loop through pass 5")
    clean = subprocess.run(["git", "-C", str(repo2), "status", "--porcelain", "--", "workspace/audit", "workspace/scientific_context"], capture_output=True, text=True).stdout.strip()
    expect(nfiles >= 1 and clean == "", f"commit_audit_results commits the auditor subtrees (n={nfiles}, left={clean!r})")
    loop.hold_autocommit(repo2, True, "job1")
    expect((repo2 / loop.LOOP_MARKER).exists(), "hold_autocommit writes the marker")
    loop.hold_autocommit(repo2, False)
    expect(not (repo2 / loop.LOOP_MARKER).exists(), "hold_autocommit removes the marker")


print(f"{failed} expectation(s) failed")
sys.exit(1 if failed else 0)
