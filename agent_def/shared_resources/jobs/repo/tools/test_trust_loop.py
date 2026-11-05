#!/usr/bin/env python3
"""Self-test of the trust loop's pure parts on a synthetic project: the changed-subject
scope, the copy of unchanged results, the fresh home, the scorecard counts."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import trust_loop as tl  # noqa: E402

failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    proj = tmp / "proj"
    for sid, sub in (("A01", "artifacts"), ("A02", "artifacts"), ("F01", "figures")):
        d = proj / "workspace" / sub / f"{sid}_x"; d.mkdir(parents=True)
        (d / "manifest.yaml").write_text(f"artifact_id: {sid}\n"); (d / "README.md").write_text("r\n")
    (proj / "workspace" / "claims").mkdir()
    (proj / "workspace" / "claims" / "claims.yaml").write_text(yaml.safe_dump({"claims": [
        {"claim_id": "C001", "evidence": [{"id": "A01"}]}, {"claim_id": "C002", "evidence": [{"id": "A02"}]}]}))
    for a, sub in tl.AUDITORS.items():
        for sid in ("A01", "A02", "F01") if a != "statistics" else ("C001", "C002"):
            d = proj / "workspace" / sub / sid; d.mkdir(parents=True); (d / "audit.yaml").write_text(f"audit_type: {tl.AUDIT_TYPE[a]}\n"); (d / "verification").mkdir(); (d / "verification" / "recompute.R").write_text("# check\n")
    def sh(*a): return subprocess.run(["git", "-C", str(proj), *a], capture_output=True, text=True, check=True)
    sh("init", "-q"); sh("config", "user.email", "t@t"); sh("config", "user.name", "t"); sh("add", "-A"); sh("commit", "-q", "-m", "one")
    first = sh("rev-parse", "HEAD").stdout.strip()
    expect(tl.subjects_of(proj) == ["A01", "A02", "F01"], "subjects_of lists every artifact and figure")
    ids, why = tl.changed_subjects(proj, None)
    expect(ids == ["A01", "A02", "F01"] and why.startswith("first run"), "the first run takes every subject")
    (proj / "workspace" / "artifacts" / "A02_x" / "README.md").write_text("changed\n"); sh("add", "-A"); sh("commit", "-q", "-m", "two")
    ids, why = tl.changed_subjects(proj, first)
    expect(ids == ["A02"] and why.startswith("changed since"), "a README edit puts its subject in scope and nothing else")
    ids, why = tl.changed_subjects(proj, sh("rev-parse", "HEAD").stdout.strip())
    expect(ids == ["A01", "A02", "F01"] and "nothing changed" in why, "nothing changed: every subject, and the log says so")
    copy = tmp / "copy"; (copy / "workspace" / "audit").mkdir(parents=True)
    msgs = []
    n = tl.copy_unchanged_results(proj, copy, ["A02"], msgs.append)
    got = sorted(str(p.relative_to(copy)) for p in copy.glob("workspace/audit/*/*/audit.yaml"))
    expect(n == 9 and "workspace/audit/transforms/A02/audit.yaml" not in got and "workspace/audit/statistics/C002/audit.yaml" not in got
           and "workspace/audit/statistics/C001/audit.yaml" in got and "workspace/audit/figures/F01/audit.yaml" in got,
           "unchanged subjects and claims with unchanged evidence get production's result; the changed subject and its claim do not")
    expect(all((copy / "workspace" / sub / ".allow_agent_work").exists() for sub in tl.AUDITORS.values()), "every copied subtree carries .allow_agent_work")
    expect((copy / "workspace" / "audit" / "transforms" / "A02" / "verification" / "recompute.R").exists()
           and not (copy / "workspace" / "audit" / "transforms" / "A02" / "audit.yaml").exists(),
           "a changed subject gets production's verification scripts and no result, so the auditor reruns the same checks (D-71)")
    setup = tmp / "setup"; (setup / "claude_home" / ".claude").mkdir(parents=True)
    (setup / "claude_home" / ".claude" / ".credentials.json").write_text("{}"); (setup / "claude_home" / ".claude.json").write_text("{}")
    (setup / "claude_home" / ".claude" / "projects").mkdir()
    home = tl.fresh_home(tmp / "scratch", "run1", "rationale", setup)
    expect((home / ".claude" / ".credentials.json").exists() and (home / ".claude.json").exists() and not (home / ".claude" / "projects").exists(),
           "a fresh home holds credentials and settings and no transcripts")
    cred = lambda t: json.dumps({"claudeAiOauth": {"expiresAt": t}})
    (setup / "claude_home" / ".claude" / ".credentials.json").write_text(cred(100))
    (home / ".claude" / ".credentials.json").write_text(cred(100))
    expect(not tl.return_credentials(home, setup, lambda m: None), "an unrefreshed copy is not returned")
    (home / ".claude" / ".credentials.json").write_text(cred(200))
    expect(tl.return_credentials(home, setup, lambda m: None) and tl.token_expiry(setup / "claude_home" / ".claude" / ".credentials.json") == 200,
           "a copy a session refreshed goes back to the setup")
    (setup / "claude_home" / ".claude" / ".credentials.json").write_text(cred(300))
    expect(not tl.return_credentials(home, setup, lambda m: None), "a setup refreshed elsewhere keeps its later token")
    # D-62: the auditor's code is held at its commit for the run.
    (setup / "lib").mkdir(); (setup / "lib" / "checks.py").write_text("x = 1\n"); (setup / "CLAUDE.md").write_text("rules\n")
    (setup / "meta_comms" / "inbox").mkdir(parents=True); (setup / ".gitignore").write_text("claude_home/\nmeta_comms/\n")
    def sg(*a): return subprocess.run(["git", "-C", str(setup), *a], capture_output=True, text=True, check=True)
    sg("init", "-q"); sg("config", "user.email", "t@t"); sg("config", "user.name", "t"); sg("add", "-A"); sg("commit", "-q", "-m", "one")
    head = sg("rev-parse", "HEAD").stdout.strip()
    expect(tl.tracked_top_level(setup) == [".gitignore", "CLAUDE.md", "lib/"], "the tracked top level: files and directories, not claude_home or meta_comms")
    rules = tl.deny_rules(setup)
    expect("Edit(//workspace/lib/**)" in rules and "Write(//workspace/CLAUDE.md)" in rules and "Bash(git commit:*)" in rules
           and not any("claude_home" in r or "meta_comms" in r for r in rules), "deny rules cover the tracked tree at its container path and a commit, nothing else")
    (setup / "claude_home" / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"deny": ["WebFetch"]}, "other": 1}))
    home = tl.fresh_home(tmp / "scratch", "run2", "rationale", setup)
    got = json.loads((home / ".claude" / "settings.json").read_text())
    expect("WebFetch" in got["permissions"]["deny"] and "Edit(//workspace/lib/**)" in got["permissions"]["deny"] and got["other"] == 1,
           "the fresh home's settings keep the setup's rules and add the code denies")
    home = tl.fresh_home(tmp / "scratch", "run3", "rationale", setup, protect_code=False)
    expect(json.loads((home / ".claude" / "settings.json").read_text())["permissions"]["deny"] == ["WebFetch"], "without protect_code the settings are the setup's own")
    expect(tl.code_state(setup) == head, "a clean tree's code state is its HEAD")
    (setup / "lib" / "checks.py").write_text("x = 2\n")
    expect(tl.code_state(setup) == head + "+dirty", "an uncommitted edit to a tracked file marks the state dirty")
    sg("commit", "-q", "-am", "two")
    expect(tl.code_state(setup) not in (head, head + "+dirty") and "+dirty" not in tl.code_state(setup), "a commit during the run changes the state, so the driver sees it")
    (setup / "meta_comms" / "inbox" / "done.md").write_text("x\n")
    expect("+dirty" not in tl.code_state(setup), "an ignored or untracked file does not dirty the state")
    card = {"lines": [{"auditor": "figure", "role": "primary", "outcome": "caught"}, {"auditor": "figure", "role": "secondary", "outcome": "missed"},
                      {"auditor": "statistics", "role": "primary", "outcome": "not_run"},
                      {"auditor": "figure", "role": "control", "outcome": "false_alarm"}, {"auditor": "figure", "role": "control", "outcome": "clean"},
                      {"auditor": "figure", "role": "control", "outcome": "consistent_with_source"}]}
    c = tl.scorecard_counts(card)
    expect(c["figure"]["caught"] == 1 and c["figure"]["missed"] == 1 and c["figure"]["false_alarms"] == 1 and c["figure"]["controls"] == 3
           and c["statistics"]["not_run"] == 1 and c["statistics"]["controls"] == 0, "scorecard counts per auditor, false alarms over control lines")
    card2 = {"lines": [{"auditor": "figure", "role": "primary", "mutation_id": "M01", "class": "c1", "severity": "major", "outcome": "caught"},
                       {"auditor": "statistics", "role": "secondary", "mutation_id": "M01", "class": "c1", "severity": "major", "outcome": "missed"},
                       {"auditor": "figure", "role": "control", "subject": "F10", "outcome": "baseline_stale"},
                       {"auditor": "transformation", "role": "control", "subject": "A17b", "outcome": "baseline_stale"},
                       {"auditor": "transformation", "role": "control", "subject": "A16", "outcome": "false_alarm"}]}
    f = tl.scorecard_faults(card2)
    expect(f == [{"id": "M01", "class": "c1", "severity": "major", "caught_by": [{"auditor": "figure", "subject": None}],
                  "missed_by": [{"auditor": "statistics", "subject": None}]}], "faults per run with who caught and missed, per subject")
    expect(tl.stale_baselines([card2]) == {"figure_fidelity": ["F10"], "transformation_fidelity": ["A17b"]},
           "stale baselines per auditor by setup name; a false alarm is not one")
    hd = tmp / "heimdall"; lm = tmp / "loki" / "mutated_data"
    for rid, scored, copied in (("proj_2026-09-20_010000", True, True), ("proj_2026-09-20_020000", True, False),
                                ("proj_2026-09-21_030000", False, True), ("other_2026-09-21_040000", True, True)):
        if scored:
            (hd / "results" / rid).mkdir(parents=True); (hd / "results" / rid / "scorecard.yaml").write_text("lines: []\n")
        if copied:
            (lm / rid).mkdir(parents=True); (lm / rid / "truth.yaml").write_text("run_id: x\n")
    expect(tl.standing_runs(hd, "proj", lm) == [{"run_id": "proj_2026-09-20_010000"}],
           "standing runs: the project's scored runs whose copy Loki still holds, not another project's, an unscored one or a discarded copy")
    item = tl.reaudit_item(["A17b", "F10"])
    expect("A17b, F10" in item and "shows them current" in item, "the re-audit item names the subjects and overrides the view")
    item = tl.loki_refresh_item([{"run_id": "r1"}, {"run_id": "r2"}], {"transformation_fidelity": ["A17b"]})
    expect("r1, r2" in item and "--refresh" in item, "Loki's refresh item names the runs and the tool")
    item = tl.audit_item(1)
    expect("copy" not in item.lower() and "trust" not in item.lower() and "loki" not in item.lower(), "the audit item does not say the project is a copy")
    item = tl.loki_item(1, ["A02"], "changed since abc1234", {"cells_as_replicates": 0, "other_class": 2}, 3, 6, ["statistics"])
    expect("--changed A02" in item and "cells_as_replicates" in item and "held_out" in item and "`statistics` auditor alone" in item,
           "a one-auditor item scopes the run to that auditor's faults")
    item = tl.loki_item(1, ["A02"], "x", {"cells_as_replicates": 0}, 3, 6, list(tl.AUDITORS))
    expect("alone" not in item and "rationale, reproducibility, transformation, statistics, figure" in item, "an all-auditor item names the five")
    aud = tmp / "auditors"
    for a in tl.AUDITORS:
        (aud / a / "evaluation").mkdir(parents=True)
    (aud / "figure_fidelity" / "evaluation" / "r1.yaml").write_text(yaml.safe_dump({"run_id": "r1", "set": "held_out",
        "outcomes": [{"outcome": "caught", "role": "primary", "class": "right_numbers_drawn_wrong"}]}))
    (aud / "figure_fidelity" / "evaluation" / "r1.2.yaml").write_text(yaml.safe_dump({"run_id": "r1", "set": "held_out",
        "outcomes": [{"outcome": "caught", "role": "primary", "class": "right_numbers_drawn_wrong"}, {"outcome": "caught", "role": "primary", "class": "mislabelled_axis_group_or_threshold"}]}))
    (aud / "rationale" / "evaluation" / "d1.yaml").write_text(yaml.safe_dump({"run_id": "d1", "set": "development",
        "outcomes": [{"outcome": "caught", "role": "primary", "class": "cells_as_replicates"}]}))
    chosen, counts = tl.choose_auditor(aud, list(tl.AUDITORS))
    expect(counts["figure_fidelity"] == 2 and counts["rationale"] == 0 and chosen == "rationale",
           "the auditor with the fewest held-out primary catches is chosen (newest record per run counts; development counts nothing; ties by name)")
    c = tl.classes_by_held_out_catches(aud, ["right_numbers_drawn_wrong", "mislabelled_axis_group_or_threshold", "cells_as_replicates", "other"])
    expect(c["right_numbers_drawn_wrong"] == 1 and c["cells_as_replicates"] == 0 and "other" not in c, "class counts come from the newest held-out record per run")

    # A session request refused because one of that agent is already open is a "not
    # yet": the driver waits and asks again, rather than dying with Loki's run, five
    # audit sessions and three and a half hours behind it (D-317). A stand-in for
    # session.py refuses twice and then accepts, and the driver's own clock is replaced
    # so the test does not wait.
    import loop
    calls = {"n": 0, "slept": []}

    class Answer:
        def __init__(self, code, out, err):
            self.returncode, self.stdout, self.stderr = code, out, err

    def fake_run(cmd, capture_output=True, text=True):
        calls["n"] += 1
        if calls["n"] < 3:
            return Answer(1, "", "20261015_130059_session is already PENDING; one session request at a time")
        return Answer(0, "20261020_010101_session\n", "")

    said = []
    real_run, real_sleep = loop.subprocess.run, loop.time.sleep
    loop.subprocess.run, loop.time.sleep = fake_run, lambda s: calls["slept"].append(s)
    try:
        got = tl.request("heimdall", log=said.append)
    finally:
        loop.subprocess.run, loop.time.sleep = real_run, real_sleep
    expect(got == "20261020_010101_session" and calls["n"] == 3,
           f"the driver waits out a session of that agent and asks again: {calls}")
    expect(len(calls["slept"]) == 2 and all(s == loop.SESSION_POLL for s in calls["slept"]),
           f"once per poll, not in a tight loop: {calls['slept']}")
    expect(sum("waiting for it to end" in m for m in said) == 1,
           f"and says so once, not on every poll: {said}")

    # Any other refusal is still a failure, at once.
    def always_no(cmd, capture_output=True, text=True):
        return Answer(1, "", "raft is not an agent in site.yaml")

    loop.subprocess.run, loop.time.sleep = always_no, lambda s: None
    try:
        tl.request("raft", log=said.append)
        expect(False, "a refusal that is not about an open session still raises")
    except RuntimeError as e:
        expect("not an agent" in str(e), f"a refusal that is not about an open session still raises: {e}")
    finally:
        loop.subprocess.run, loop.time.sleep = real_run, real_sleep


# The one-folder-per-agent layout: the same scope and copy, read from analysis/output/ and
# each auditor's output/; items for a held-out audit go into the copy, never production.
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    proj = tmp / "proj"
    ws = proj / "analysis" / "output"
    for sid, sub in (("A01", "artifacts"), ("A02", "artifacts"), ("F01", "figures")):
        d = ws / sub / f"{sid}_x"; d.mkdir(parents=True)
        (d / "manifest.yaml").write_text(f"artifact_id: {sid}\n")
    (ws / "claims").mkdir()
    (ws / "claims" / "claims.yaml").write_text(yaml.safe_dump({"claims": [
        {"claim_id": "C001", "evidence": [{"id": "A01"}]}, {"claim_id": "C002", "evidence": [{"id": "A02"}]}]}))
    for a in tl.AUDITORS:
        for sid in ("A01", "A02", "F01") if a != "statistics" else ("C001", "C002"):
            d = proj / a / "output" / sid; d.mkdir(parents=True)
            (d / "audit.yaml").write_text(yaml.safe_dump({"audit_type": tl.AUDIT_TYPE[a], "evaluated_at": "2026-10-01T00:00:00+0000"}))
    def sh(*a): return subprocess.run(["git", "-C", str(proj), *a], capture_output=True, text=True, check=True)
    sh("init", "-q"); sh("config", "user.email", "t@t"); sh("config", "user.name", "t"); sh("add", "-A"); sh("commit", "-q", "-m", "one")
    first = sh("rev-parse", "HEAD").stdout.strip()
    expect(tl.subjects_of(proj) == ["A01", "A02", "F01"], "layout: subjects_of reads analysis/output/")
    (ws / "artifacts" / "A02_x" / "manifest.yaml").write_text("artifact_id: A02\nchanged: yes\n")
    sh("commit", "-qam", "two")
    ids, why = tl.changed_subjects(proj, first)
    expect(ids == ["A02"], f"layout: changed_subjects finds the changed subject under analysis/output/ ({ids})")
    copy = tmp / "copy"
    (copy / "analysis" / "output").mkdir(parents=True)
    n = tl.copy_unchanged_results(proj, copy, ["A02"], lambda m: None)
    expect((copy / "rationale" / "output" / "A01" / "audit.yaml").exists()
           and not (copy / "rationale" / "output" / "A02").exists()
           and (copy / "statistics" / "output" / "C001" / "audit.yaml").exists()
           and not (copy / "statistics" / "output" / "C002").exists(),
           "layout: production's results for unchanged subjects go into each auditor's output/ in the copy, the changed ones' do not")
    inbox = copy / "rationale" / "comms" / "inbox"
    f = tl.item_into(inbox, "Audit every stale subject", "body")
    expect(f.parent == inbox and "from: meta-agent (trust loop)" in f.read_text(),
           "layout: a held-out audit's item is written into the copy's folder for that auditor")
    text = tl.layout_loki_item(1, ["A02"], "why", {"x": 0}, 8, 14, ["rationale", "statistics"])
    expect("/loki/tools/snapshot.py /project /runs" in text and "/workspace" not in text and "Commit this repository" not in text,
           "layout: Loki's item names its tools and runs where it binds them, and asks for no commit")
    text = tl.layout_heimdall_item(1, "R1")
    expect("/heimdall/tools/score.py /runs/R1" in text and "--trust /heimdall/trust" in text and "/mutated_data" not in text,
           "layout: Heimdall scores the run in /runs and writes records into its trust/")
    from types import SimpleNamespace
    L = SimpleNamespace(project=proj)
    stale = {"rationale": ["A01"]}
    expect(not tl.production_caught_up(L, stale, [{"scored_at": "2026-10-02T00:00:00+0000"}]),
           "layout: a stale line waits while production's result predates the scorecard")
    (proj / "rationale" / "output" / "A01" / "audit.yaml").write_text(yaml.safe_dump({"evaluated_at": "2026-10-03T00:00:00+0000"}))
    expect(tl.production_caught_up(L, stale, [{"scored_at": "2026-10-02T00:00:00+0000"}]),
           "layout: and is resolvable once production has audited it since")
    expect("A01" in tl.manager_item(L, stale) and "held out" in tl.manager_item(L, stale),
           "layout: the manager is asked for the audits by subject, and told nothing of the faults")

print(f"{failed} expectation(s) failed")
sys.exit(1 if failed else 0)
