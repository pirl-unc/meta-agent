#!/usr/bin/env python3
"""Self-test of commit_audits.py against a temporary project repository.
    python3 tools/test_commit_audits.py   (ends with '0 expectation(s) failed')"""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import shutil  # noqa: E402
import yaml  # noqa: E402
import registry  # noqa: E402
from commit_audits import commit_quiet  # noqa: E402

failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    project = tmp / "project"
    (project / "workspace" / "audit" / "rationale").mkdir(parents=True)
    (project / "workspace" / "audit" / "figures").mkdir(parents=True)
    (project / ".gitignore").write_text("workspace/meta_comms/\ncontract.lock.yaml\n")   # as the real project: the channel is runtime state
    subprocess.run(["git", "-C", str(project), "init", "-q"], check=True)
    subprocess.run(["git", "-C", str(project), "add", ".gitignore"], check=True)
    subprocess.run(["git", "-C", str(project), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "start"], check=True)
    root = tmp / "jobs"; root.mkdir()
    # The registry says which subtree each agent writes: the real agents.yaml, a site of four.
    code = tmp / "code"; code.mkdir()
    shutil.copy(Path(__file__).resolve().parents[1] / "agents.yaml", code / "agents.yaml")
    (project / "contract.lock.yaml").write_text(yaml.safe_dump({"contract": {"version": "v0.1.0"}, "image": {"version": "v0.1.0"}}))
    # The release the lock pins has to be on disk: a plan that cannot resolve it raises,
    # audit_binds() takes that as "not plannable here" and the pass commits nothing, which
    # is how every expectation below passed vacuously for a while.
    (tmp / "resources" / "contracts" / "versions" / "v0.1.0").mkdir(parents=True)
    site = {"paths": {k: str(tmp / k) for k in ("resources", "rerun_root", "trust_homes", "loki_copies", "tools", "references")},
            "projects": {"project": {"path": str(project), "data": str(tmp / "data")}},
            "agents": {"rationale": {"role": "rationale", "setup": str(tmp / "r"), "project": "project"},
                       "figure_fidelity": {"role": "figure_fidelity", "setup": str(tmp / "f"), "project": "project"},
                       "scientific_context": {"role": "scientific_context", "setup": str(tmp / "s"), "project": "project"},
                       # the Presenter writes workspace/presentations, inside the analysis
                       # agent's own context: the case D-202 is about
                       "presenter": {"role": "presenter", "setup": str(tmp / "p"), "project": "project"},
                       "proj": {"role": "analysis", "setup": str(project), "project": "project"}}}
    (code / "site.yaml").write_text(yaml.safe_dump(site))
    root = registry.Registry(code, root)
    (project / "workspace" / "scientific_context").mkdir()
    (project / "workspace" / "scientific_context" / "review.yaml").write_text("review_id: SCR\n")
    # the analysis agent: binds workspace/ whole, leaves a commit message
    (project / "workspace" / "scripts").mkdir(); (project / "workspace" / "scripts" / "01.R").write_text("x\n")
    (project / "workspace" / "meta_comms").mkdir()
    (project / "workspace" / "meta_comms" / "commit_message.md").write_text("Fix the wording of A02\n\nDetails.\n")
    (project / "workspace" / "audit" / "rationale" / "A01.yaml").write_text("status: PASS\n")
    (project / "workspace" / "audit" / "figures" / "F01.yaml").write_text("status: PASS\n")
    subprocess.run(["git", "-C", str(project), "config", "user.name", "t"]); subprocess.run(["git", "-C", str(project), "config", "user.email", "t@t"])
    (project / "workspace" / "presentations").mkdir()
    (project / "workspace" / "presentations" / "deck.yaml").write_text("built_at: mid-write\n")
    logs = []

    # D-202: the Presenter is live, so its subtree is skipped. The analysis agent is quiet,
    # and its context is workspace/ whole, so before the fix its row committed the deck.
    n = commit_quiet(root, skip={"figure_fidelity", "scientific_context", "presenter"}, log=logs.append)
    # -uall: porcelain collapses an untracked directory to its name, so name every file
    status = subprocess.run(["git", "-C", str(project), "status", "--porcelain", "-uall"],
                            capture_output=True, text=True).stdout
    expect("presentations/deck.yaml" in status,
           "a live Presenter's deck is not committed by the quiet analysis agent's row")
    committed = subprocess.run(["git", "-C", str(project), "log", "--format=", "--name-only", "-2"],
                               capture_output=True, text=True).stdout
    expect("presentations" not in committed,
           "no commit names a presentations file while the Presenter is live")
    subprocess.run(["git", "-C", str(project), "reset", "-q", "--hard", "HEAD~" + str(n)], check=True)
    subprocess.run(["git", "-C", str(project), "clean", "-qfd"], check=True)

    # restore what the reset removed, then the original cases
    (project / "workspace" / "scripts").mkdir(exist_ok=True)
    (project / "workspace" / "scripts" / "01.R").write_text("x\n")
    (project / "workspace" / "meta_comms").mkdir(exist_ok=True)
    (project / "workspace" / "meta_comms" / "commit_message.md").write_text("Fix the wording of A02\n\nDetails.\n")
    (project / "workspace" / "audit" / "rationale").mkdir(parents=True, exist_ok=True)
    (project / "workspace" / "audit" / "figures").mkdir(parents=True, exist_ok=True)
    (project / "workspace" / "audit" / "rationale" / "A01.yaml").write_text("status: PASS\n")
    (project / "workspace" / "audit" / "figures" / "F01.yaml").write_text("status: PASS\n")
    (project / "workspace" / "scientific_context").mkdir(exist_ok=True)
    (project / "workspace" / "scientific_context" / "review.yaml").write_text("review_id: SCR\n")
    (project / "workspace" / "presentations").mkdir(exist_ok=True)
    (project / "workspace" / "presentations" / "deck.yaml").write_text("built_at: mid-write\n")

    n = commit_quiet(root, skip={"figure_fidelity", "scientific_context", "presenter", "proj"}, log=logs.append)
    expect(n == 1, "one commit when one of five agents is quiet")
    status = subprocess.run(["git", "-C", str(project), "status", "--porcelain"], capture_output=True, text=True).stdout
    expect("audit/figures" in status and "rationale" not in status, "the skipped auditor's file stays uncommitted, the other is committed")
    last = subprocess.run(["git", "-C", str(project), "log", "-1", "--format=%s"], capture_output=True, text=True).stdout
    expect(last.startswith("Audit results: rationale, 1 file(s)"), f"commit message names the agent: {last.strip()}")
    n = commit_quiet(root, skip=set(), dry_run=True, log=logs.append)
    expect(n == 0 and any("would be committed" in l for l in logs), "dry run commits nothing and says what it would do")
    n = commit_quiet(root, skip=set(), log=logs.append)
    expect(n == 4, "the other four are committed once no longer skipped, the review's subtree, "
                   "the Presenter's and the analysis workspace included")
    deck = subprocess.run(["git", "-C", str(project), "log", "-1", "--format=%s", "--",
                           "workspace/presentations"], capture_output=True, text=True).stdout
    expect("presenter" in deck, "the deck's commit names the Presenter, not the workspace: " + deck.strip())
    last = subprocess.run(["git", "-C", str(project), "log", "-1", "--format=%s%n%b", "--", "workspace/scripts"], capture_output=True, text=True).stdout
    expect(last.startswith("Fix the wording of A02") and "committed by the job system" in last, "the analysis agent's own commit message is used: " + last.splitlines()[0])
    expect(not (project / "workspace" / "meta_comms" / "commit_message.md").exists(), "the message file is consumed")
    status = subprocess.run(["git", "-C", str(project), "status", "--porcelain"], capture_output=True, text=True).stdout
    expect(status.strip() == "", "nothing left uncommitted: " + status.strip()[:80])
    n = commit_quiet(root, skip=set(), log=logs.append)
    expect(n == 0, "nothing to commit the second time")

    # A loop marker holds the host off; a stale one is ignored.
    from commit_audits import LOOP_MARKER, loop_holds
    (project / "workspace" / "audit" / "rationale" / "A02.yaml").write_text("status: WARN\n")
    (project / LOOP_MARKER).write_text("2999-01-01 loop\n")
    expect(loop_holds(project), "a fresh loop marker holds")
    n = commit_quiet(root, skip=set(), log=logs.append)
    expect(n == 0, "the host commits nothing while a loop holds the project")
    import os as _os
    _os.utime(project / LOOP_MARKER, (0, 0))
    expect(not loop_holds(project), "a day-old marker is ignored")
    n = commit_quiet(root, skip=set(), log=logs.append)
    expect(n == 1, "once the marker is stale the host commits the waiting results")
    (project / LOOP_MARKER).unlink()

    # --- what the ignore rules now cover is untracked, inside that folder alone -------
    # An agent that adds a rule for something already tracked had to ask a person to run
    # `git rm --cached`, which is what the Brudno manager was doing on 2026-10-29.
    cache = project / "workspace" / "audit" / "rationale" / "lib" / "__pycache__"
    cache.mkdir(parents=True)
    (cache / "helpers.pyc").write_text("compiled\n")
    subprocess.run(["git", "-C", str(project), "add", "-f",
                    "workspace/audit/rationale/lib/__pycache__/helpers.pyc"], check=True)
    subprocess.run(["git", "-C", str(project), "commit", "-q", "-m", "tracked by mistake"], check=True)
    (project / "workspace" / "audit" / "rationale" / ".gitignore").write_text("__pycache__/\n")
    n = commit_quiet(root, skip={"figure_fidelity", "scientific_context", "presenter", "proj"},
                     log=logs.append)
    tracked = subprocess.run(["git", "-C", str(project), "ls-files", "--",
                              "workspace/audit/rationale/lib/__pycache__"],
                             capture_output=True, text=True).stdout
    expect(n >= 1 and not tracked.strip(),
           f"a tracked file the folder's new ignore rule covers is untracked by the commit (commits: {n}, left: {tracked.strip()!r})")
    expect(cache.joinpath("helpers.pyc").exists(),
           "and the file itself is left on disk, only the index entry goes")
    last = subprocess.run(["git", "-C", str(project), "log", "-1", "--format=%B"],
                          capture_output=True, text=True).stdout
    expect("ignore rules now cover" in last, "and the commit message says what it untracked")
    other = project / "workspace" / "audit" / "figures" / "lib" / "__pycache__"
    other.mkdir(parents=True)
    (other / "f.pyc").write_text("compiled\n")
    subprocess.run(["git", "-C", str(project), "add", "-f",
                    "workspace/audit/figures/lib/__pycache__/f.pyc"], check=True)
    subprocess.run(["git", "-C", str(project), "commit", "-q", "-m", "another agent's"], check=True)
    (project / "workspace" / "audit" / "rationale" / "A02.yaml").write_text("status: PASS\n")
    n = commit_quiet(root, skip={"figure_fidelity", "scientific_context", "presenter", "proj"},
                     log=logs.append)
    still = subprocess.run(["git", "-C", str(project), "ls-files", "--",
                            "workspace/audit/figures/lib/__pycache__"],
                           capture_output=True, text=True).stdout
    expect(still.strip() != "",
           "and another agent's tracked file is left alone, ignore rule or not")

    # --- an agent asks for its own folder to be committed while its session runs ------
    from commit_audits import commit_requests, REQUEST_FILE, REQUEST_DONE
    jobs_dir = tmp / "jobs"
    (root_spool := jobs_dir / "spool" / "rationale").mkdir(parents=True, exist_ok=True)
    (project / "workspace" / "audit" / "rationale" / "A03.yaml").write_text("status: WARN\n")
    (root_spool / REQUEST_FILE).write_text("rationale: A03 after the round\n")
    n = commit_requests(root, jobs_dir, log=logs.append)
    last = subprocess.run(["git", "-C", str(project), "log", "-1", "--format=%B"],
                          capture_output=True, text=True).stdout
    expect(n == 1 and "A03 after the round" in last,
           "an agent that asks gets its folder committed with the message it gave, live or not")
    expect("Asked for by the rationale agent" in last,
           "and the commit says who asked for it rather than claiming a session ended")
    expect(not (root_spool / REQUEST_FILE).exists() and (root_spool / REQUEST_DONE).exists(),
           "and the request is renamed rather than removed, so the agent can see it was taken up")
    (root_spool / REQUEST_FILE).write_text("nothing changed here\n")
    n = commit_requests(root, jobs_dir, log=logs.append)
    expect(n == 0 and any("nothing under its folder had changed" in m for m in logs),
           "a request with nothing to commit makes no commit and says so")
    stray = jobs_dir / "spool" / "not_an_agent_here"
    stray.mkdir(parents=True, exist_ok=True)
    (stray / REQUEST_FILE).write_text("")
    n = commit_requests(root, jobs_dir, log=logs.append)
    expect(n == 0 and (stray / REQUEST_DONE).exists(),
           "a request from a spool with no folder of its own in a project here is consumed, not left to repeat")

print(f"{failed} expectation(s) failed")
sys.exit(1 if failed else 0)
