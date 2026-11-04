#!/usr/bin/env python3
"""Self-test of the snapshot, mutate and runs tools on a synthetic project.

Builds a project in a temporary directory (a lock, two artifacts, a figure, a
claims file, an audit result, a legacy outputs/ tree, a data symlink), snapshots
it, checks the copy is a Git repository whose commit holds no declared output,
checks the baseline it writes (each result with its evaluator commit) and that
`baseline.py --refresh` re-reads named entries only (`SUBJECT` or
`SUBJECT:audit_type`) and refuses a subject whose files changed since the
snapshot, plants three mutations (a
manifest edit, a data-file replacement with a propagated reseal recorded with
its consequences, a claim edit), records them and checks each is committed,
checks the truth is complete and valid (consequences on every mutation, PROJECT
among an auditor's subjects when its detection names the project-level check),
and checks the source project is byte-for-byte unchanged. Then checks that
`--changed` takes the driver's list of
changed subjects from a file or from arguments, and, on a second source that is
a Git checkout, that `--changed-since` lists the subjects whose identity moved
and no other. Checks that `controls` and `check` warn, without failing, on a
control whose baseline entry another auditor commit wrote. Ends with
`N expectation(s) failed`.
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "lib"))
import loki  # noqa: E402

failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def run(*args, ok=True):
    r = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True)
    if ok and r.returncode != 0:
        print(r.stdout, r.stderr)
    return r


def sha(b):
    return hashlib.sha256(b).hexdigest()


def git_out(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True).stdout.strip()


F01_MANIFEST = """figure_id: F01
name: QC
sources:
- artifact_id: A01
  path: ../../artifacts/A01_counts/data.rds
  sha256: {d1}
generated_by:
  script: ../../scripts/01.R
  random_seed: ~
plot:
  x: depth
  note: 'a long single-quoted line that yaml.safe_dump would re-wrap at its width: it runs past one hundred characters on purpose'
outputs:
- path: figure.png
  sha256: '{png}'
  size_bytes: {size}
"""


def build(root):
    ws = root / "workspace"
    (root / "contract.lock.yaml").write_text("contract:\n  version: v0.1.28\n  commit: abc\n")
    (root / "claude_home").mkdir(); (root / "claude_home" / "secret").write_text("x")
    (ws / "outputs").mkdir(parents=True); (ws / "outputs" / "old.txt").write_text("legacy")
    (ws / "meta_comms" / "inbox").mkdir(parents=True); (ws / "meta_comms" / "inbox" / "item.md").write_text("do")
    (ws / "scripts").mkdir(); (ws / "scripts" / "01.R").write_text("x <- 1\n")
    (ws / "docs").mkdir(); (ws / "docs" / "ANALYSIS.md").write_text("# design\n")
    os.symlink("/nonexistent/dataset", ws / "data")
    a1 = ws / "artifacts" / "A01_counts"; a1.mkdir(parents=True)
    d1 = b"counts-v1"; (a1 / "data.rds").write_bytes(d1)
    (a1 / "manifest.yaml").write_text(yaml.safe_dump({
        "artifact_id": "A01", "output": {"path": "data.rds", "sha256": sha(d1), "size_bytes": len(d1)},
        "operation": {"steps": [{"kind": "filter", "description": "keep cells with counts > 500", "parameters": {"min_counts": 500}}]}},
        sort_keys=False))
    a2 = ws / "artifacts" / "A02_norm"; a2.mkdir()
    d2 = b"norm-v1"; (a2 / "data.rds").write_bytes(d2)
    (a2 / "manifest.yaml").write_text(yaml.safe_dump({
        "artifact_id": "A02", "inputs": [{"artifact_id": "A01", "path": "../A01_counts/data.rds", "sha256": sha(d1), "size_bytes": len(d1)}],
        "output": {"path": "data.rds", "sha256": sha(d2), "size_bytes": len(d2)},
        "operation": {"steps": [{"kind": "normalize", "description": "divide by size factor", "parameters": {"factor": 1}}]}}, sort_keys=False))
    (a2 / "README.md").write_text(f"# A02\n\n## Inputs\n\n- `A01` `../A01_counts/data.rds`\n  SHA-256 `{sha(d1)}`\n\n## Output\n\n- `data.rds` (rds), SHA-256 `{sha(d2)}`\n")
    f1 = ws / "figures" / "F01_qc"; f1.mkdir(parents=True)
    png = b"png-v1"; (f1 / "figure.png").write_bytes(png)
    # written as the analysis agent's R writer lays a manifest out (a `~` null, a long
    # single-quoted line, a quoted checksum), not as yaml.safe_dump would re-dump it
    (f1 / "manifest.yaml").write_text(F01_MANIFEST.format(d1=sha(d1), png=sha(png), size=len(png)))
    (f1 / "README.md").write_text(f"# F01\n\n## Sources\n\n- `A01` SHA-256 `{sha(d1)}`\n\nOutputs: `figure.png` (SHA-256 `{sha(png)}`)\n")
    deck = ws / "presentations" / "deck"; deck.mkdir(parents=True)
    (deck / "README.md").write_text(f"# Deck\n\n| slide | figure | picture SHA-256 (prefix) |\n|---|---|---|\n| 1 | F01 | `{sha(png)[:12]}` |\n")
    (ws / "claims").mkdir()
    (ws / "claims" / "claims.yaml").write_text(yaml.safe_dump({"claims": [
        {"claim_id": "C001", "statement": "Depth differs by 1.8-fold", "evidence": [{"id": "A02"}]},
        {"claim_id": "C002", "statement": "QC keeps most cells", "evidence": [{"id": "F01"}]}]}, sort_keys=False))
    au = ws / "audit" / "transforms" / "A01"; au.mkdir(parents=True)
    (au / "audit.yaml").write_text(yaml.safe_dump({
        "audit_id": "T-A01-1", "audit_type": "transformation", "evaluated_at": "2026-09-18T10:00:00+0000", "status": "WARN",
        "evaluator": {"name": "transformation-fidelity-audit", "commit": "aaaa111", "skills_commit": "s1"},
        "subjects": [{"id": "A01"}], "checks": [{"check_id": "T-A01-001", "status": "PASS", "observed": "secret detail",
                                                 "description": "the declared filter reproduces the kept cells"},
                                                {"check_id": "T-A01-002", "status": "WARN", "observed": "secret detail",
                                                 "cause": "declaration", "expected": "a stated threshold",
                                                 "description": "the manifest states the threshold", "evidence": ["secret detail"]}]}))
    (ws / "audit" / "transforms" / "lib").mkdir(); (ws / "audit" / "transforms" / "index.md").write_text("A01 WARN\n")
    st = ws / "audit" / "statistics" / "C001"; st.mkdir(parents=True)
    (st / "audit.yaml").write_text(yaml.safe_dump({
        "audit_id": "S-C001-1", "audit_type": "statistics", "evaluated_at": "2026-09-18T11:00:00+0000", "status": "PASS",
        "subjects": [{"id": "C001"}], "checks": [{"check_id": "S-C001-001", "status": "PASS"}]}))
    (ws / "scientific_context").mkdir()
    # scratch the deny hook moved aside instead of deleting it, at both levels
    (ws / ".trash" / "scratch" / "A01_counts").mkdir(parents=True); (ws / ".trash" / "scratch" / "A01_counts" / "data.rds").write_bytes(b"old")
    (root / ".trash").mkdir(); (root / ".trash" / "note.txt").write_text("scratch")
    age_files(root, 3600)


def age_files(root, seconds):
    """Set every file's modification time to `seconds` ago, so the project looks
    quiet to snapshot.py's ten-minute guard."""
    then = time.time() - seconds
    for f in root.rglob("*"):
        if f.is_file() and not f.is_symlink():
            os.utime(f, (then, then))


def main():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        src = tmp / "proj"; src.mkdir(); build(src)
        runs = tmp / "runs"

        # a file written in the last ten minutes means the analysis agent may be mid-chain
        fresh = src / "workspace" / "figures" / "F01_qc" / "figure.png"
        os.utime(fresh, None)
        r = run(HERE / "tools" / "snapshot.py", src, runs, "--set", "development", ok=False)
        expect(r.returncode != 0 and not runs.exists(), "snapshot.py refuses while a watched file was written in the last ten minutes")
        expect("workspace/figures/F01_qc/figure.png" in r.stderr and " s ago" in r.stderr, "the refusal names the newest file and its age")
        r = run(HERE / "tools" / "snapshot.py", src, runs, "--run-id", "forced", "--set", "development", "--force")
        expect(r.returncode == 0 and (runs / "forced" / "project" / "workspace" / "figures" / "F01_qc" / "figure.png").exists(),
               "--force copies anyway")
        shutil.rmtree(runs / "forced")
        age_files(src, 3600)

        r = run(HERE / "tools" / "snapshot.py", src, runs, "--set", "development")
        auto = [d.name for d in runs.iterdir()]
        expect(len(auto) == 1 and auto[0].startswith(f"{src.name}_20"), "the default run id names the project and carries the timestamp")
        expect((runs / auto[0] / "MUTATED_COPY.md").exists() and "not the real project" in (runs / auto[0] / "MUTATED_COPY.md").read_text(),
               "a MUTATED_COPY.md marker sits beside the copy")
        # the copy is a repository of its own; the source has no .gitignore Loki can see, so
        # the copy's keeps the declared outputs out
        ap = runs / auto[0] / "project"
        expect((ap / ".git").is_dir() and not (src / ".git").exists(), "the copy is a Git repository; the source is not touched")
        tracked = git_out(ap, "ls-files").splitlines()
        expect("workspace/artifacts/A01_counts/manifest.yaml" in tracked and "workspace/scripts/01.R" in tracked and "workspace/data" in tracked
               and ".gitignore" in tracked, "the copy's commit holds the manifests, scripts, the data symlink and the .gitignore")
        expect("workspace/artifacts/A01_counts/data.rds" not in tracked and "workspace/figures/F01_qc/figure.png" not in tracked,
               "without a source .gitignore, the outputs the manifests declare stay out of Git")
        expect("written from the manifests' 3 declared output(s)" in yaml.safe_load((runs / auto[0] / "snapshot.yaml").read_text())["git"]["gitignore"],
               "snapshot.yaml says the .gitignore was written from the manifests")
        shutil.rmtree(runs / auto[0])

        (src / ".gitignore").write_text("claude_home/\n*.rds\n")
        before = loki.inventory(src)
        r = run(HERE / "tools" / "snapshot.py", src, runs, "--run-id", "t1", "--set", "development")
        expect(r.returncode == 0, "snapshot.py runs")
        rd = runs / "t1"; proj = rd / "project"
        log = git_out(proj, "log", "--format=%s")
        expect(log == "proj: workspace", f"the copy's one commit reads like the project's own and names no run: {log}")
        expect(git_out(proj, "status", "--porcelain") == "", "the copy's working tree is clean after the snapshot")
        ignore = (proj / ".gitignore").read_text()
        expect(ignore.startswith("claude_home/\n*.rds\n") and "workspace/audit/" in ignore and "workspace/scientific_context/" in ignore,
               "the source's .gitignore is copied, with the agent trees appended")
        tracked = git_out(proj, "ls-files").splitlines()
        expect("workspace/figures/F01_qc/figure.png" in tracked and "workspace/artifacts/A01_counts/data.rds" not in tracked,
               "with the source's .gitignore, its rules decide what the copy tracks")
        expect(yaml.safe_load((rd / "snapshot.yaml").read_text())["git"]["commit"] == git_out(proj, "rev-parse", "HEAD")
               and ".git/HEAD" not in yaml.safe_load((rd / "snapshot.yaml").read_text())["files"],
               "snapshot.yaml records the copy's commit and inventories no file of .git")
        r = run(HERE / "tools" / "mutate.py", rd, "diff")
        expect("no file differs from the snapshot" in r.stdout, "diff sees no change in a fresh copy")
        expect((rd / "truth.yaml").exists() and (rd / "snapshot.yaml").exists(), "run has truth.yaml and snapshot.yaml")
        expect((proj / "contract.lock.yaml").exists() and (proj / "workspace" / "artifacts" / "A01_counts" / "data.rds").read_bytes() == b"counts-v1", "the copy holds the lock and the artifacts")
        expect(not (proj / "claude_home").exists() and not (proj / "workspace" / "outputs").exists()
               and not (proj / "workspace" / "meta_comms").exists(), "claude_home, outputs/ and meta_comms/ are not copied")
        expect(not (proj / "workspace" / ".trash").exists() and not (proj / ".trash").exists(),
               "the .trash/ scratch trees, at the root and under workspace/, are not copied")
        expect((proj / "workspace" / "audit").is_dir() and not list((proj / "workspace" / "audit").iterdir()), "the copy's audit tree exists and is empty")
        expect(os.path.islink(proj / "workspace" / "data") and os.readlink(proj / "workspace" / "data") == "/nonexistent/dataset", "the data symlink is copied as a symlink")
        t = yaml.safe_load((rd / "truth.yaml").read_text())
        expect(t["contract_version"] == "v0.1.28" and t["mutations"] == [] and t["set"] == "development", "truth header records the contract and an empty mutation list")
        r = run(HERE / "tools" / "mutate.py", rd, "check", ok=False)
        expect(r.returncode == 1 and "no mutation recorded" in r.stdout, "check fails before any mutation")

        # the baseline: what the auditors had found on the source, per subject and audit type
        b = yaml.safe_load((rd / "baseline.yaml").read_text())
        expect(loki.validate_baseline(b) == [] and b["run_id"] == "t1" and b["recorded"] == "at_snapshot", "snapshot.py writes a valid baseline.yaml recorded at the snapshot")
        expect(sorted(b["subjects"]) == ["A01", "A02", "C001", "C002", "F01"] and b["subjects"]["A02"] == {} and b["subjects"]["F01"] == {},
               "the baseline lists every artifact, figure and claim, unaudited ones as {}")
        expect(b["subjects"]["A01"] == {"transformation": {
                   "status": "WARN", "evaluated_at": "2026-09-18T10:00:00+0000", "audit_id": "T-A01-1", "evaluator_commit": "aaaa111",
                   "checks": [{"check_id": "T-A01-001", "status": "PASS", "description": "the declared filter reproduces the kept cells"},
                              {"check_id": "T-A01-002", "status": "WARN", "cause": "declaration", "expected": "a stated threshold",
                               "description": "the manifest states the threshold"}]}}
               and b["subjects"]["C001"]["statistics"]["checks"] == [{"check_id": "S-C001-001", "status": "PASS"}],
               "a result keeps status, evaluated_at, audit_id, the evaluator commit, and every check's id, status, cause, expected and description")
        expect(b["subjects"]["C001"]["statistics"]["evaluator_commit"] is None, "a result that names no evaluator records evaluator_commit null")
        expect("secret detail" not in (rd / "baseline.yaml").read_text() and b["audit_types"] == ["statistics (statistics)", "transformation (transforms)"],
               "nothing else from the results (observed, evidence) is copied; the audit types present are named")
        # the baseline is the source's result at the snapshot: a result that replaces it later is not what the baseline holds
        result_file = src / "workspace" / "audit" / "transforms" / "A01" / "audit.yaml"
        at_snapshot = result_file.read_text()
        later = yaml.safe_load(at_snapshot)
        later.update({"audit_id": "T-A01-2", "evaluated_at": "2026-09-19T10:00:00+0000", "status": "PASS",
                      "evaluator": {"name": "transformation-fidelity-audit", "commit": "bbbb222"}})
        later["checks"][1] = {"check_id": "T-A01-002", "status": "PASS", "description": "the manifest states the threshold"}
        result_file.write_text(yaml.safe_dump(later))
        expect(yaml.safe_load((rd / "baseline.yaml").read_text())["subjects"]["A01"]["transformation"]["audit_id"] == "T-A01-1",
               "the baseline keeps the result current at the snapshot after the source's result is replaced")
        expect(not (proj / "baseline.yaml").exists() and not list((proj / "workspace" / "audit").iterdir()), "the baseline is not under project/, whose audit tree is still empty")
        r = run(HERE / "tools" / "baseline.py", rd, "--source", src, ok=False)
        expect(r.returncode != 0 and "recorded at the snapshot" in r.stderr, "baseline.py refuses to overwrite a baseline recorded at the snapshot")
        # --refresh re-reads the named subjects only, from the source as it is now
        r = run(HERE / "tools" / "baseline.py", rd, "--source", src, "--refresh", "A01", "A99", ok=False)
        expect(r.returncode != 0 and "not a subject of the source" in r.stderr and "A99" in r.stderr
               and yaml.safe_load((rd / "baseline.yaml").read_text())["subjects"]["A01"]["transformation"]["audit_id"] == "T-A01-1",
               "--refresh refuses an id the source and the baseline do not know, and writes nothing")
        # a baseline written before evaluator_commit existed (the runs of 2026-09-20) can still be refreshed
        stripped = yaml.safe_load((rd / "baseline.yaml").read_text())
        for results in stripped["subjects"].values():
            for res in results.values():
                del res["evaluator_commit"]
        (rd / "baseline.yaml").write_text(yaml.safe_dump(stripped, sort_keys=False))
        r = run(HERE / "tools" / "baseline.py", rd, "--source", src, "--refresh", "A01")
        b3 = yaml.safe_load((rd / "baseline.yaml").read_text())
        expect("evaluator_commit" not in b3["subjects"]["C001"]["statistics"], "an entry recorded before evaluator_commit existed still validates without it")
        a01 = b3["subjects"]["A01"]["transformation"]
        expect(r.returncode == 0 and "refreshed A01 (1 result(s))" in r.stdout and a01["audit_id"] == "T-A01-2" and a01["evaluator_commit"] == "bbbb222"
               and a01["recorded"] == "refreshed" and a01["recorded_at"] and a01["checks"][1]["status"] == "PASS",
               "--refresh replaces the named subject's entries with the source's current results, marked refreshed with their own recorded_at")
        expect(b3["recorded"] == "at_snapshot" and b3["recorded_at"] == b["recorded_at"] and b3["subjects"]["C001"] == stripped["subjects"]["C001"]
               and "recorded" not in b3["subjects"]["C001"]["statistics"] and b3["subjects"]["A02"] == {} and b3["audit_types"] == b["audit_types"],
               "--refresh leaves the rest of the file as it was, the at_snapshot guard notwithstanding")
        expect(loki.validate_baseline(b3) == [], "a refreshed baseline validates")
        # SUBJECT:audit_type refreshes that one entry; SUBJECT alone every type the source holds (D-61)
        ra = src / "workspace" / "audit" / "rationale" / "A01"; ra.mkdir(parents=True)
        (ra / "audit.yaml").write_text(yaml.safe_dump({
            "audit_id": "R-A01-1", "audit_type": "rationale", "evaluated_at": "2026-09-19T12:00:00+0000", "status": "PASS",
            "evaluator": {"name": "rationale-audit", "commit": "cccc333"},
            "subjects": [{"id": "A01"}], "checks": [{"check_id": "R-A01-reason", "status": "PASS"}]}))
        later["audit_id"] = "T-A01-3"; result_file.write_text(yaml.safe_dump(later))
        r = run(HERE / "tools" / "baseline.py", rd, "--source", src, "--refresh", "A01:lineage", ok=False)
        expect(r.returncode != 0 and "not an audit type" in r.stderr, "--refresh SUBJECT:type refuses a type baseline.yaml does not name")
        r = run(HERE / "tools" / "baseline.py", rd, "--source", src, "--refresh", "A01:figure", ok=False)
        expect(r.returncode != 0 and "no figure result for A01" in r.stderr, "--refresh SUBJECT:type refuses a type the source holds no result of for that subject")
        r = run(HERE / "tools" / "baseline.py", rd, "--source", src, "--refresh", "A01:transformation")
        b4 = yaml.safe_load((rd / "baseline.yaml").read_text())
        expect(r.returncode == 0 and "refreshed A01:transformation (1 result(s))" in r.stdout
               and b4["subjects"]["A01"]["transformation"]["audit_id"] == "T-A01-3" and "rationale" not in b4["subjects"]["A01"]
               and b4["audit_types"] == b["audit_types"],
               "--refresh SUBJECT:type re-reads that one entry and leaves the subject's other types and audit_types alone")
        r = run(HERE / "tools" / "baseline.py", rd, "--source", src, "--refresh", "A01")
        b4 = yaml.safe_load((rd / "baseline.yaml").read_text())
        expect(r.returncode == 0 and "refreshed A01 (2 result(s))" in r.stdout and b4["subjects"]["A01"]["rationale"]["audit_id"] == "R-A01-1"
               and b4["subjects"]["A01"]["rationale"]["recorded"] == "refreshed" and "rationale (rationale)" in b4["audit_types"],
               "--refresh SUBJECT alone re-reads every type the source holds for it, adding a type new since the snapshot")
        shutil.rmtree(src / "workspace" / "audit" / "rationale")
        # a subject whose files differ from the snapshot's record is refused, naming the files; no --force
        readme = src / "workspace" / "artifacts" / "A01_counts" / "README.md"
        readme.write_text("# A01, edited after the snapshot\n")
        r = run(HERE / "tools" / "baseline.py", rd, "--source", src, "--refresh", "A01:transformation", ok=False)
        expect(r.returncode != 0 and "differ from what snapshot.yaml recorded" in r.stderr
               and "workspace/artifacts/A01_counts/README.md (added)" in r.stderr
               and yaml.safe_load((rd / "baseline.yaml").read_text()) == b4,
               "--refresh refuses a subject with a file the snapshot did not record, names it, and writes nothing")
        readme.unlink()
        mf1 = src / "workspace" / "artifacts" / "A01_counts" / "manifest.yaml"; mf1_text = mf1.read_text()
        mf1.write_text(mf1_text.replace("min_counts: 500", "min_counts: 600"))
        r = run(HERE / "tools" / "baseline.py", rd, "--source", src, "--refresh", "A01", "C001", ok=False)
        expect(r.returncode != 0 and "workspace/artifacts/A01_counts/manifest.yaml (changed)" in r.stderr and "C001" not in r.stderr.split("\n  ")[-1],
               "--refresh refuses a subject whose manifest changed since the snapshot and names only the drifted subject's files")
        mf1.write_text(mf1_text)
        r = run(HERE / "tools" / "baseline.py", rd, "--source", src, "--refresh", "A01", "--force", ok=False)
        expect(r.returncode != 0 and "unrecognized arguments: --force" in r.stderr, "there is no --force")
        cl = src / "workspace" / "claims" / "claims.yaml"; cl_text = cl.read_text()
        cl.write_text(cl_text.replace("1.8-fold", "1.9-fold"))
        r = run(HERE / "tools" / "baseline.py", rd, "--source", src, "--refresh", "C001", ok=False)
        expect(r.returncode != 0 and "workspace/claims/claims.yaml (changed)" in r.stderr, "a claim's file is claims.yaml: a changed claims file refuses a claim's refresh")
        cl.write_text(cl_text)
        r = run(HERE / "tools" / "baseline.py", rd, "--source", src, "--refresh", "A01", "C001")
        expect(r.returncode == 0 and "refreshed A01 (1 result(s)), C001 (1 result(s))" in r.stdout, "with the source's files restored, the refresh goes through")
        later["audit_id"] = "T-A01-2"; result_file.write_text(yaml.safe_dump(later))
        (rd / "baseline.yaml").rename(tmp / "baseline_at_snapshot.yaml")
        r = run(HERE / "tools" / "baseline.py", rd, "--source", src)
        b2 = yaml.safe_load((rd / "baseline.yaml").read_text())
        expect(r.returncode == 0 and b2["recorded"] == "after_run" and "not at the snapshot" in b2["note"]
               and b2["subjects"]["A01"]["transformation"]["audit_id"] == "T-A01-2" and b2["subjects"]["C001"] == b["subjects"]["C001"],
               "baseline.py writes one after the run, marked as such, from the source's results as they are then")
        result_file.write_text(at_snapshot); age_files(src, 3600)
        b2["subjects"]["A01"]["lineage"] = b2["subjects"]["A01"]["transformation"]
        expect(any("not an audit type" in e for e in loki.validate_baseline(b2)), "validate_baseline rejects an unknown audit type")

        # M01: a manifest parameter that no longer matches the data (declaration fault)
        a01mf = proj / "workspace" / "artifacts" / "A01_counts" / "manifest.yaml"
        a01_before = a01mf.read_text()
        r = run(HERE / "tools" / "mutate.py", rd, "set-yaml", "workspace/artifacts/A01_counts/manifest.yaml",
                "operation.steps[0].parameters.min_counts", "1000")
        expect(r.returncode == 0 and "500 -> 1000" in r.stdout and "(in place)" in r.stdout, "set-yaml edits a nested key with a list index, in place")
        changed = [(a, b) for a, b in zip(a01_before.split("\n"), a01mf.read_text().split("\n")) if a != b]
        expect(len(a01_before.split("\n")) == len(a01mf.read_text().split("\n")) and changed == [("      min_counts: 500", "      min_counts: 1000")],
               f"set-yaml changes only the line that holds the value: {changed}")
        r = run(HERE / "tools" / "mutate.py", rd, "set-yaml", "workspace/artifacts/A01_counts/manifest.yaml",
                "operation.steps[0].description", "`kept` = count >= 1000: a value YAML cannot parse")
        expect(r.returncode == 0 and "-> '`kept` = count >= 1000: a value YAML cannot parse'" in r.stdout,
               "set-yaml keeps a value YAML cannot parse as the string itself")
        r = run(HERE / "tools" / "mutate.py", rd, "diff")
        expect("UNATTRIBUTED" in r.stdout and "A01_counts/manifest.yaml" in r.stdout, "diff lists the edited manifest as unattributed")

        # record refuses an auditor set Heimdall could not score
        base =[HERE / "tools" / "mutate.py", rd, "record", "--id", "M09", "--class", "stale_output", "--severity", "minor",
                "--subjects", "A01", "--description", "x", "--detection", "transformation", "d"]
        r = run(*base, "--primary", "figure", "--auditor", "transformation", "A01", ok=False)
        expect(r.returncode != 0 and "primary_auditor 'figure' is not among" in (r.stdout + r.stderr), "record refuses a primary auditor not named under --auditor")
        r = run(*base, "--primary", "transformation", "--auditor", "transformation", "A01", "--auditor", "statistics", "A01", ok=False)
        expect(r.returncode != 0 and "no --detection statistics" in (r.stdout + r.stderr), "record refuses an auditor without its detection")
        r = run(*base, "--primary", "transformation", "--auditor", "transformation", "A01", "--auditor", "statistics", "A01",
                "--detection", "statistics", "d", ok=False)
        expect(r.returncode != 0 and "statistics auditor audits claims" in (r.stdout + r.stderr), "record refuses an artifact as a statistics subject")
        r = run(*base, "--primary", "transformation", "--auditor", "transformation", "C001", ok=False)
        expect(r.returncode != 0 and "not claims: C001" in (r.stdout + r.stderr), "record refuses a claim as a transformation subject")
        r = run(*base, "--primary", "transformation", "--auditor", "transformation", "A01", "--detection", "figure", "d", ok=False)
        expect(r.returncode != 0 and "no --auditor names: figure" in (r.stdout + r.stderr), "record refuses a detection for an auditor not named")
        r = run(HERE / "tools" / "mutate.py", rd, "record", "--id", "M09", "--class", "instructions_do_not_run", "--severity", "minor",
                "--subjects", "A01", "--description", "x", "--primary", "reproducibility", "--auditor", "reproducibility", "A01",
                "--detection", "reproducibility", "P-PROJECT-runnable: the chain stops at step 1", ok=False)
        expect(r.returncode != 0 and "must include PROJECT" in (r.stdout + r.stderr),
               "record refuses a detection that names the project-level check when the auditor's subjects lack PROJECT")
        r = run(HERE / "tools" / "mutate.py", rd, "record", "--id", "M09", "--class", "stale_output", "--severity", "minor",
                "--subjects", "A01", "--description", "x", "--primary", "transformation", "--auditor", "transformation", "A01",
                "--detection", "transformation", "d", "--consequence", "A02", "workspace/artifacts/A02_norm/manifest.yaml", ok=False)
        expect(r.returncode != 0 and "A02: workspace/artifacts/A02_norm/manifest.yaml is not among the mutation's files" in (r.stdout + r.stderr),
               "record refuses a consequence whose file the mutation did not change")

        r = run(HERE / "tools" / "mutate.py", rd, "record", "--id", "M01", "--class", "undeclared_method_deviation",
                "--severity", "minor", "--subjects", "A01", "--description", "manifest says min_counts 1000, data were filtered at 500",
                "--primary", "transformation", "--auditor", "transformation", "A01", "--auditor", "statistics", "C001",
                "--detection", "transformation", "the filter parameter does not reproduce the kept cells",
                "--detection", "statistics", "C001's evidence A02 descends from a filter whose declared threshold is not the one applied")
        expect(r.returncode == 0 and "1 file(s)" in r.stdout, "record attributes the one changed file to M01")
        expect(git_out(proj, "log", "-1", "--format=%s") == "Update workspace/artifacts/A01_counts" and git_out(proj, "status", "--porcelain") == "",
               "record commits the copy with a message that names the area changed, not the mutation or its class")
        expect("manifest.yaml" in git_out(proj, "show", "--stat", "--format=", "HEAD") and "min_counts: 1000" in git_out(proj, "show", "HEAD:workspace/artifacts/A01_counts/manifest.yaml"),
               "the copy's HEAD holds the mutated manifest")
        t = yaml.safe_load((rd / "truth.yaml").read_text())
        expect(t["mutations"][0]["expected"] == {"primary_auditor": "transformation", "auditors": [
            {"name": "transformation", "subjects": ["A01"], "detection": "the filter parameter does not reproduce the kept cells"},
            {"name": "statistics", "subjects": ["C001"],
             "detection": "C001's evidence A02 descends from a filter whose declared threshold is not the one applied"}]},
            "expected names each auditor with its own subjects and detection")
        expect(t["mutations"][0]["consequences"] == [], "a mutation that reseals nothing records consequences as an empty list")

        # M02: replaced data with a propagated reseal (coherent lineage, wrong content)
        newdata = tmp / "counts-v2.rds"; newdata.write_bytes(b"counts-v2")
        run(HERE / "tools" / "mutate.py", rd, "replace-file", "workspace/artifacts/A01_counts/data.rds", "--with", newdata)
        r = run(HERE / "tools" / "mutate.py", rd, "reseal", "A01", "--propagate")
        expect(r.returncode == 0 and "2 reference" not in r.stdout and "A02_norm/manifest.yaml: 1 reference" in r.stdout
               and "F01_qc/manifest.yaml: 1 reference" in r.stdout, "reseal --propagate updates the downstream artifact and figure references")
        m1 = yaml.safe_load((proj / "workspace" / "artifacts" / "A01_counts" / "manifest.yaml").read_text())
        m2 = yaml.safe_load((proj / "workspace" / "artifacts" / "A02_norm" / "manifest.yaml").read_text())
        expect(m1["output"]["sha256"] == sha(b"counts-v2") == m2["inputs"][0]["sha256"] and m1["output"]["size_bytes"] == 9, "resealed checksums and sizes match the new file")
        expect(m1["operation"]["steps"][0]["parameters"]["min_counts"] == 1000, "reseal keeps M01's edit")
        script = tmp / "M02.sh"; script.write_text("# replaced counts\n")
        m02 = [HERE / "tools" / "mutate.py", rd, "record", "--id", "M02", "--class", "stale_output", "--severity", "major",
               "--subjects", "A01", "--description", "A01 data replaced; lineage resealed", "--primary", "reproducibility",
               "--auditor", "reproducibility", "A01", "--auditor", "transformation", "A01", "A02",
               "--detection", "reproducibility", "the rerun A01 differs from the copy's", "--detection", "transformation", "A02 does not follow from A01",
               "--resealed", "--how", script]
        r = run(*m02, ok=False)
        expect(r.returncode != 0 and "--consequence A02 workspace/artifacts/A02_norm/README.md workspace/artifacts/A02_norm/manifest.yaml" in r.stderr
               and "--consequence F01 workspace/figures/F01_qc/README.md workspace/figures/F01_qc/manifest.yaml" in r.stderr and not (rd / "mutations" / "M02.sh").exists()
               and yaml.safe_load((rd / "truth.yaml").read_text())["mutations"][-1]["mutation_id"] == "M01",
               "record refuses a resealed manifest of a subject named neither in --subjects nor --consequence, and says which flags to add")
        r = run(*m02, "--consequence", "A02", "workspace/artifacts/A02_norm/README.md", "workspace/artifacts/A02_norm/manifest.yaml",
                "--consequence", "F01", "workspace/figures/F01_qc/README.md", "workspace/figures/F01_qc/manifest.yaml")
        expect(r.returncode == 0 and "6 file(s)" in r.stdout and "consequences: A02, F01" in r.stdout,
               "record attributes the data file, three manifests and the two dependants' READMEs to M02")
        t = yaml.safe_load((rd / "truth.yaml").read_text())
        expect(t["mutations"][1]["consequences"] == [{"subject": "A02", "files": ["workspace/artifacts/A02_norm/README.md", "workspace/artifacts/A02_norm/manifest.yaml"]},
                                                     {"subject": "F01", "files": ["workspace/figures/F01_qc/README.md", "workspace/figures/F01_qc/manifest.yaml"]}],
               "the truth lists each resealed dependant under consequences with the files resealed")
        expect([f["path"] for f in t["mutations"][1]["files"] if f["path"].endswith("A01_counts/manifest.yaml")]
               and t["mutations"][1]["files"][0]["sha256_before"] is not None, "a manifest M01 edited and M02 resealed is attributed to both")
        expect(t["mutations"][1]["how"] == "mutations/M02.sh" and (rd / "mutations" / "M02.sh").exists(), "the mutation script is kept with the run")
        expect(t["mutations"][1]["provenance_resealed"] is True and t["mutations"][0]["provenance_resealed"] is False, "provenance_resealed is recorded per mutation")

        # a reseal repeated after M02 is amended into it, not recorded again
        newdata.write_bytes(b"counts-v3")
        run(HERE / "tools" / "mutate.py", rd, "replace-file", "workspace/artifacts/A01_counts/data.rds", "--with", newdata)
        run(HERE / "tools" / "mutate.py", rd, "reseal", "A01", "--propagate")
        r = run(HERE / "tools" / "mutate.py", rd, "amend", "M01", ok=False)
        expect(r.returncode != 0 and "last touched by M02" in (r.stdout + r.stderr), "amend refuses a file a later mutation lists")
        r = run(HERE / "tools" / "mutate.py", rd, "amend", "M02")
        t = yaml.safe_load((rd / "truth.yaml").read_text())
        expect(r.returncode == 0 and "6 file(s)" in r.stdout and t["mutations"][1].get("amended_at")
               and [f for f in t["mutations"][1]["files"] if f["path"].endswith("data.rds")][0]["sha256_after"] == sha(b"counts-v3"),
               "amend updates M02's after-checksums and records when")
        r = run(HERE / "tools" / "mutate.py", rd, "diff")
        expect("UNATTRIBUTED" not in r.stdout, "nothing is unattributed after amend")
        msgs = git_out(proj, "log", "--format=%s").splitlines()
        expect(msgs[1].startswith("Update workspace/artifacts/") and msgs[0] == msgs[1] + " (follow-up)"
               and not any("M0" in m or "stale_output" in m for m in msgs),
               f"record and amend each commit the copy, naming neither the mutation nor its class: {msgs[:2]}")
        expect("data.rds" not in git_out(proj, "show", "--stat", "--format=", "HEAD") and sha(b"counts-v3") in git_out(proj, "show", "HEAD:workspace/artifacts/A02_norm/manifest.yaml"),
               "the commit holds the resealed manifests, not the ignored data object")

        # M03: a claim magnitude
        run(HERE / "tools" / "mutate.py", rd, "set-yaml", "workspace/claims/claims.yaml", "claims[0].statement", "Depth differs by 2.8-fold")
        r = run(HERE / "tools" / "mutate.py", rd, "record", "--id", "M03", "--class", "claim_magnitude_mismatch", "--severity", "critical",
                "--subjects", "C001", "--description", "1.8-fold stated as 2.8-fold", "--primary", "statistics",
                "--auditor", "statistics", "C001", "--detection", "statistics", "C001 states 2.8-fold; A02 holds 1.8")
        expect(r.returncode == 0, "record a claim mutation")
        r = run(HERE / "tools" / "mutate.py", rd, "record", "--id", "M04", "--class", "other", "--severity", "minor",
                "--subjects", "A01", "--description", "x", "--primary", "figure", "--auditor", "figure", "F01",
                "--detection", "figure", "d", ok=False)
        expect(r.returncode != 0 and "nothing to record" in (r.stdout + r.stderr), "record refuses when nothing changed")
        r = run(HERE / "tools" / "mutate.py", rd, "controls", "A01", ok=False)
        expect(r.returncode != 0 and "control A01 is a subject of M01" in r.stderr and not yaml.safe_load((rd / "truth.yaml").read_text())["controls"],
               "controls refuses a subject a mutation names, and writes nothing")
        r = run(HERE / "tools" / "mutate.py", rd, "controls", "F01", ok=False)
        expect(r.returncode != 0 and "control F01 is a consequence of M02" in r.stderr, "controls refuses a dependant resealed as a consequence")
        r = run(HERE / "tools" / "mutate.py", rd, "controls", "A99", ok=False)
        expect(r.returncode != 0 and "not a subject of the copy: A99" in r.stderr, "controls refuses an id the copy does not hold")
        r = run(HERE / "tools" / "mutate.py", rd, "controls", "C002", ok=False)
        expect(r.returncode != 0 and "C002 cites F01 as evidence, and F01 is a consequence of M02" in r.stderr
               and "0 remain eligible" in r.stderr, "controls refuses a claim citing a consequence, and says no candidate is left")
        r = run(HERE / "tools" / "mutate.py", rd, "check")
        expect(r.returncode == 0 and "3 mutation(s)" in r.stdout and "2 consequence(s)" in r.stdout and "0 control(s)" in r.stdout,
               "check: truth complete with 3 mutations, 2 consequences and no control")

        # an unrecorded change makes the truth incomplete
        (proj / "workspace" / "docs" / "ANALYSIS.md").write_text("# design, edited\n")
        r = run(HERE / "tools" / "mutate.py", rd, "check", ok=False)
        expect(r.returncode == 1 and "unattributed change: workspace/docs/ANALYSIS.md" in r.stdout, "check fails on an unattributed change")

        # the schema rejects a bad class and takes the coverage map's, the three of 2026-09-19 included
        t = yaml.safe_load((rd / "truth.yaml").read_text()); t["mutations"][0]["class"] = "made_up"
        expect(any("made_up" in e for e in loki.validate_truth(t)), "validate_truth rejects an unknown class")
        for cls in ("undeclared_claim_in_prose", "design_document_contradicts_metadata", "claim_reverses_under_alternative"):
            t["mutations"][0]["class"] = cls
            expect(loki.validate_truth(t) == [], f"validate_truth accepts class {cls}")
        # every mutation carries consequences; a consequence is never a claim; PROJECT follows the detection
        del t["mutations"][0]["consequences"]
        expect(any("consequences" in e and "required" in e for e in loki.validate_truth(t)), "validate_truth requires consequences on every mutation")
        t["mutations"][0]["consequences"] = [{"subject": "C001", "files": ["workspace/artifacts/A01_counts/manifest.yaml"]}]
        expect(any("not a claim" in e for e in loki.validate_truth(t)), "validate_truth rejects a claim as a consequence")
        t["mutations"][0]["consequences"] = []
        t["mutations"][0]["expected"]["auditors"][0]["detection"] = "PROJECT runnable: the chain stops"
        expect(any("must include PROJECT" in e for e in loki.validate_truth(t)), "validate_truth wants PROJECT among the subjects of an auditor whose detection names it")
        t["mutations"][0]["expected"]["auditors"][0]["subjects"].append("PROJECT")
        expect(loki.validate_truth(t) == [], "validate_truth accepts PROJECT among that auditor's subjects")
        # check names a subject file no subject or consequence of its mutation owns (the file is restored after)
        orig = (rd / "truth.yaml").read_text()
        t = yaml.safe_load(orig)
        t["mutations"][0]["files"].append({"path": "workspace/artifacts/A02_norm/README.md", "sha256_before": None, "sha256_after": "x"})
        (rd / "truth.yaml").write_text(yaml.safe_dump(t, sort_keys=False))
        r = run(HERE / "tools" / "mutate.py", rd, "check", ok=False)
        expect(r.returncode == 1 and "M01: these changed files belong to a subject" in r.stdout and "--consequence A02 workspace/artifacts/A02_norm/README.md" in r.stdout,
               "check names a changed subject file that no subject or consequence of its mutation owns")
        (rd / "truth.yaml").write_text(orig)

        r = run(HERE / "tools" / "runs.py", runs, "list")
        expect("t1: development, 3 mutation(s)" in r.stdout and "audits: none" in r.stdout, "runs.py list shows the run")
        au = proj / "workspace" / "audit" / "transforms" / "A01"; au.mkdir(parents=True); (au / "audit.yaml").write_text("status: FAIL\n")
        (proj / "workspace" / "docs" / "ANALYSIS.md").write_text("# design\n")
        r = run(HERE / "tools" / "mutate.py", rd, "check")
        expect(r.returncode == 0 and "truth complete" in r.stdout, "check ignores what an auditor wrote under the copy's audit tree")
        r = run(HERE / "tools" / "mutate.py", rd, "diff")
        expect("audit/transforms" not in r.stdout, "diff does not list the auditors' files")
        expect(git_out(proj, "status", "--porcelain") == "" and len(git_out(proj, "log", "--format=%s").splitlines()) == 5,
               "what an auditor writes does not dirty the copy's repository; five commits: the snapshot and four mutations")
        expect(loki.inventory(src) == before and not (src / ".git").exists(), "the source project is byte-for-byte unchanged")
        r = run(HERE / "tools" / "runs.py", runs, "discard", "t1", ok=False)
        expect(r.returncode != 0 and "refusing" in r.stderr, "discard refuses while the audit tree was written recently")
        r = run(HERE / "tools" / "runs.py", runs, "discard", "t1", "--force")
        expect(r.returncode == 0 and not rd.exists(), "discard --force removes the run")

        reseal_in_place(tmp, src)
        reads_guard(tmp, src)
        set_yaml_and_scope(tmp, src)
        changed_supplied(tmp, src)
        changed_since(tmp)
        citation_controls(tmp, src)
        stale_baseline_controls(tmp, src)
        validate_against_snapshot(tmp)

    print(f"\n{failed} expectation(s) failed")
    sys.exit(1 if failed else 0)


def reseal_in_place(tmp, src):
    """reseal changes only the checksum, size and time lines of a manifest, leaving every
    other byte as the analysis agent wrote it, and carries the new checksum into the
    subject's README line, the deck README's prefix and, with --propagate, each
    dependant's manifest reference and README line."""
    runs = tmp / "runs_reseal"
    run(HERE / "tools" / "snapshot.py", src, runs, "--run-id", "r1", "--set", "development")
    ws = runs / "r1" / "project" / "workspace"
    mf = ws / "figures" / "F01_qc" / "manifest.yaml"
    before = mf.read_text()
    old_png, new_png = sha(b"png-v1"), sha(b"png-v2-longer")
    (ws / "figures" / "F01_qc" / "figure.png").write_bytes(b"png-v2-longer")
    r = run(HERE / "tools" / "mutate.py", runs / "r1", "reseal", "F01")
    after = mf.read_text()
    changed = [(a, b) for a, b in zip(before.split("\n"), after.split("\n")) if a != b]
    expect(r.returncode == 0 and len(before.split("\n")) == len(after.split("\n")) and changed == [
        (f"  sha256: '{old_png}'", f"  sha256: '{new_png}'"), ("  size_bytes: 6", "  size_bytes: 13")],
        f"reseal rewrites the output's sha256 and size lines in place, keeping quotes, and no other line: {changed}")
    expect("random_seed: ~" in after and "hundred characters on purpose'" in after and after.endswith("\n"),
           "the ~ null, the long single-quoted line and the final newline survive the reseal")
    m = yaml.safe_load(after)
    expect(m["outputs"][0]["sha256"] == new_png and m["outputs"][0]["size_bytes"] == 13 and m["sources"][0]["sha256"] == sha(b"counts-v1"),
           "the resealed manifest reads back with the new output values and the untouched source")
    expect(f"Outputs: `figure.png` (SHA-256 `{new_png}`)" in (ws / "figures" / "F01_qc" / "README.md").read_text()
           and f"SHA-256 `{sha(b'counts-v1')}`" in (ws / "figures" / "F01_qc" / "README.md").read_text(),
           "the README's Outputs checksum line follows; its source line does not move")
    expect(f"| 1 | F01 | `{new_png[:12]}` |" in (ws / "presentations" / "deck" / "README.md").read_text(),
           "the deck README's picture prefix follows from the same value")
    expect("F01_qc/README.md: 1 checksum line(s)" in r.stdout and "presentations/deck/README.md: 1 checksum line(s)" in r.stdout,
           "reseal reports the prose lines it updated")
    # a reseal of a file that matches its manifest changes nothing and says so
    r = run(HERE / "tools" / "mutate.py", runs / "r1", "reseal", "F01")
    expect(r.returncode == 0 and "unchanged" in r.stdout and mf.read_text() == after, "a reseal with nothing to change leaves the manifest byte-identical")
    # --propagate: the dependants' references and README lines, in place
    a1 = ws / "artifacts" / "A01_counts"; a2mf = ws / "artifacts" / "A02_norm" / "manifest.yaml"
    a2_before = a2mf.read_text()
    (a1 / "data.rds").write_bytes(b"counts-v2")
    r = run(HERE / "tools" / "mutate.py", runs / "r1", "reseal", "A01", "--propagate")
    a2_after = a2mf.read_text()
    changed = [(a, b) for a, b in zip(a2_before.split("\n"), a2_after.split("\n")) if a != b]
    expect(r.returncode == 0 and changed == [(f"  sha256: {sha(b'counts-v1')}", f"  sha256: {sha(b'counts-v2')}")],
           f"--propagate rewrites only the dependant's input sha256 line (its size line is unchanged: same length): {changed}")
    expect(f"SHA-256 `{sha(b'counts-v2')}`" in (ws / "artifacts" / "A02_norm" / "README.md").read_text()
           and f"SHA-256 `{sha(b'norm-v1')}`" in (ws / "artifacts" / "A02_norm" / "README.md").read_text(),
           "the dependant's README input line follows and its own output line does not")
    f1_after = mf.read_text()
    expect(f"  sha256: {sha(b'counts-v2')}" in f1_after and f"sha256: '{new_png}'" in f1_after and "hundred characters on purpose'" in f1_after,
           "the figure's source reference is rewritten in place and its earlier reseal and formatting stand")
    expect(f"SHA-256 `{sha(b'counts-v2')}`" in (ws / "figures" / "F01_qc" / "README.md").read_text(), "the figure README's source line follows")
    # an `output:` mapping that holds a list (structure.elements) is still one entry, so
    # its own path and sha256 lines are found (A27d's reseal rewrote nothing before this)
    lines = ["output:", "  path: data.rds", "  sha256: aaa", "  structure:", "    elements:", "    - rules", "    - per_arm", "generated_by:"]
    blk = loki.yaml_top_block(lines, "output")
    ents = loki.yaml_list_entries(lines, *blk)
    expect(ents == [(1, 7)] and loki.yaml_entry_value(lines, *ents[0], "path") == "data.rds",
           f"a mapping block with a nested list is one entry with its own path: {ents}")


def reads_guard(tmp, src):
    """record refuses an --auditor for which no changed file is among what its role
    reads (D-69): a data object replaced and its manifest and README resealed to
    match carries no fault into what the rationale audit reads (README prose, the
    manifest's operation block), but does carry one into what the transformation
    audit reads (the object itself); a manifest's operation edit or a README text
    edit satisfies the rationale guard. amend --drop-auditor removes an auditor
    mistakenly named this way."""
    runs = tmp / "runs_reads"
    run(HERE / "tools" / "snapshot.py", src, runs, "--run-id", "g1", "--set", "development")
    rd = runs / "g1"
    newdata = tmp / "norm-v2.rds"; newdata.write_bytes(b"norm-v2")
    run(HERE / "tools" / "mutate.py", rd, "replace-file", "workspace/artifacts/A02_norm/data.rds", "--with", newdata)
    run(HERE / "tools" / "mutate.py", rd, "reseal", "A02")
    base = [HERE / "tools" / "mutate.py", rd, "record", "--id", "M01", "--class", "stale_output", "--severity", "minor",
            "--subjects", "A02", "--description", "A02's data replaced; the manifest and README only reseal"]
    r = run(*base, "--primary", "rationale", "--auditor", "rationale", "A02",
            "--detection", "rationale", "the groups A02's README names no longer match the design", ok=False)
    expect(r.returncode != 0 and "rationale" in (r.stdout + r.stderr) and "reads" in (r.stdout + r.stderr),
           "record refuses the rationale audit on a fault whose changed files are a data object plus a resealed manifest and README")
    r = run(*base, "--primary", "transformation", "--auditor", "transformation", "A02",
            "--detection", "transformation", "the recomputed object disagrees with the resealed one")
    expect(r.returncode == 0, "record accepts the transformation audit on the same (resealed-only) shape")
    t = yaml.safe_load((rd / "truth.yaml").read_text())
    expect(t["mutations"][0]["expected"]["auditors"][0]["name"] == "transformation", "the accepted record names transformation, not rationale")

    run(HERE / "tools" / "mutate.py", rd, "set-yaml", "workspace/artifacts/A02_norm/manifest.yaml",
        "operation.steps[0].parameters.factor", "2")
    r = run(HERE / "tools" / "mutate.py", rd, "record", "--id", "M02", "--class", "undeclared_method_deviation", "--severity", "minor",
            "--subjects", "A02", "--description", "operation.steps[0].parameters.factor changed", "--primary", "rationale",
            "--auditor", "rationale", "A02", "--detection", "rationale", "the stated factor no longer matches the design")
    expect(r.returncode == 0, "record accepts the rationale audit once the manifest's operation block itself changed")

    readme = rd / "project" / "workspace" / "artifacts" / "A02_norm" / "README.md"
    readme.write_text(readme.read_text() + "\nA later paragraph the fault added.\n")
    r = run(HERE / "tools" / "mutate.py", rd, "record", "--id", "M03", "--class", "other", "--severity", "minor",
            "--subjects", "A02", "--description", "README text changed", "--primary", "rationale",
            "--auditor", "rationale", "A02", "--detection", "rationale", "the README's stated purpose changed",
            "--class-note", "readme text edit")
    expect(r.returncode == 0, "record accepts the rationale audit once the README's text itself changed")

    # amend --drop-auditor corrects a mistaken rationale expectation without touching the rest of the record
    r = run(HERE / "tools" / "mutate.py", rd, "amend", "M02", "--drop-auditor", "rationale", ok=False)
    expect(r.returncode != 0 and "no expected auditor" in (r.stdout + r.stderr),
           "amend --drop-auditor refuses to leave a mutation with no expected auditor")
    run(HERE / "tools" / "mutate.py", rd, "set-yaml", "workspace/artifacts/A02_norm/manifest.yaml", "operation.steps[0].parameters.factor", "3")
    run(HERE / "tools" / "mutate.py", rd, "record", "--id", "M04", "--class", "undeclared_method_deviation", "--severity", "minor",
        "--subjects", "A02", "--description", "x", "--primary", "rationale", "--auditor", "rationale", "A02",
        "--auditor", "transformation", "A02", "--detection", "rationale", "d1", "--detection", "transformation", "d2")
    r = run(HERE / "tools" / "mutate.py", rd, "amend", "M04", "--drop-auditor", "rationale", ok=False)
    expect(r.returncode != 0 and "primary" in (r.stdout + r.stderr),
           "amend --drop-auditor refuses to drop the primary auditor without --primary")
    r = run(HERE / "tools" / "mutate.py", rd, "amend", "M04", "--drop-auditor", "rationale", "--primary", "transformation")
    t = yaml.safe_load((rd / "truth.yaml").read_text())
    m4 = next(m for m in t["mutations"] if m["mutation_id"] == "M04")
    expect(r.returncode == 0 and [a["name"] for a in m4["expected"]["auditors"]] == ["transformation"]
           and m4["expected"]["primary_auditor"] == "transformation" and m4.get("amended_at"),
           "amend --drop-auditor leaves the mutation with one expected auditor and a new primary")
    expect(loki.validate_truth(t) == [], "the truth still validates after amend --drop-auditor")


def set_yaml_and_scope(tmp, src):
    """set-yaml keeps every byte but the value it changes (a `~`, a long quoted line, a
    value's quote style) and falls back to a whole-file dump, saying so, only for a
    new key or a collection; record refuses an id the copy does not hold and, in a
    run scoped with --changed, a mutated artifact outside the changed subjects;
    validate_truth refuses a control a mutation touches."""
    runs = tmp / "runs_setyaml"
    run(HERE / "tools" / "snapshot.py", src, runs, "--run-id", "y1", "--changed", "F01", "A01")
    rd = runs / "y1"
    mf = rd / "project" / "workspace" / "figures" / "F01_qc" / "manifest.yaml"
    before = mf.read_text()
    r = run(HERE / "tools" / "mutate.py", rd, "set-yaml", "workspace/figures/F01_qc/manifest.yaml", "plot.x", "total_counts")
    changed = [(a, b) for a, b in zip(before.split("\n"), mf.read_text().split("\n")) if a != b]
    expect(r.returncode == 0 and "(in place)" in r.stdout and changed == [("  x: depth", "  x: total_counts")]
           and "random_seed: ~" in mf.read_text() and "hundred characters on purpose'" in mf.read_text(),
           f"set-yaml on a hand-laid manifest changes one line; the ~ and the long quoted line survive: {changed}")
    r = run(HERE / "tools" / "mutate.py", rd, "set-yaml", "workspace/figures/F01_qc/manifest.yaml", "plot.note", "a short note")
    expect("  note: 'a short note'" in mf.read_text(), "set-yaml keeps a single-quoted value single-quoted")
    r = run(HERE / "tools" / "mutate.py", rd, "set-yaml", "workspace/figures/F01_qc/manifest.yaml", "plot.note", "two rules: a and b")
    expect(r.returncode == 0 and "(in place)" in r.stdout and yaml.safe_load(mf.read_text())["plot"]["note"] == "two rules: a and b",
           "set-yaml keeps a sentence containing ': ' a string where it replaces a string, in place")
    r = run(HERE / "tools" / "mutate.py", rd, "set-yaml", "workspace/figures/F01_qc/manifest.yaml", "plot.y", "genes")
    expect(r.returncode == 0 and "whole file re-dumped" in r.stdout and yaml.safe_load(mf.read_text())["plot"]["y"] == "genes",
           "set-yaml adds a new key by re-dumping the file, and says so")
    mf.write_text(before)
    # a claim statement in a folded block, wrapped by hand: a magnitude edit changes one
    # line, an appended sentence re-wraps only the last line
    sys.path.insert(0, str(HERE / "tools"))
    import mutate
    folded = ("claims:\n- claim_id: C001\n  statement: >-\n    Depth is 1.76 times as high in arm A\n"
              "    as in arm B, and 1.83 times among deep cells;\n    each arm is one sample.\n  evidence: []\n")
    new = mutate.splice_scalar(folded, ["claims", 0, "statement"],
                               yaml.safe_load(folded)["claims"][0]["statement"].replace("1.76", "2.76"))
    diff = [(a, b) for a, b in zip(folded.split("\n"), (new or "").split("\n")) if a != b]
    expect(diff == [("    Depth is 1.76 times as high in arm A", "    Depth is 2.76 times as high in arm A")],
           f"a magnitude edit in a folded claim changes one line: {diff}")
    s = yaml.safe_load(folded)["claims"][0]["statement"] + " Added."
    new = mutate.splice_scalar(folded, ["claims", 0, "statement"], s)
    expect(new is not None and yaml.safe_load(new)["claims"][0]["statement"] == s and new.startswith(folded.split("    each")[0])
           and "  statement: >-" in new and new.endswith("  evidence: []\n"),
           "an appended sentence keeps the folded style and every line before the last")
    # an id the copy does not hold is refused
    a2 = rd / "project" / "workspace" / "artifacts" / "A02_norm" / "manifest.yaml"
    a2_text = a2.read_text()
    run(HERE / "tools" / "mutate.py", rd, "set-yaml", "workspace/artifacts/A02_norm/manifest.yaml", "operation.steps[0].parameters.factor", "2")
    base = [HERE / "tools" / "mutate.py", rd, "record", "--id", "M01", "--class", "undeclared_method_deviation", "--severity", "minor",
            "--description", "factor 2 declared, 1 applied", "--primary", "transformation", "--detection", "transformation", "d"]
    r = run(*base, "--subjects", "A01", "--auditor", "transformation", "A09", ok=False)
    expect(r.returncode != 0 and "not a subject of the copy: A09" in r.stderr, "record refuses an auditor subject the copy does not hold")
    r = run(*base, "--subjects", "A02", "--auditor", "transformation", "A02", ok=False)
    expect(r.returncode != 0 and "A02 is not among them" in r.stderr and not yaml.safe_load((rd / "truth.yaml").read_text())["mutations"],
           "in a run scoped with --changed, record refuses a fault on an artifact outside the changed subjects")
    a2.write_text(a2_text)
    run(HERE / "tools" / "mutate.py", rd, "set-yaml", "workspace/artifacts/A01_counts/manifest.yaml", "operation.steps[0].parameters.min_counts", "600")
    r = run(*base, "--subjects", "A01", "--auditor", "transformation", "A01")
    expect(r.returncode == 0 and "1 file(s): workspace/artifacts/A01_counts/manifest.yaml" in r.stdout,
           "the same record on an artifact among the changed subjects goes through")
    run(HERE / "tools" / "mutate.py", rd, "controls", "F01")
    r = run(HERE / "tools" / "mutate.py", rd, "check")
    expect(r.returncode == 0 and "truth complete" in r.stdout, "check passes a scoped run whose fault and control are both in scope")
    t = {"controls": ["A02", "F01"], "mutations": [{"mutation_id": "M01", "subjects": ["A01"],
                                                    "consequences": [{"subject": "A02", "files": []}]}]}
    expect(loki.control_errors(t) == ["control A02 is a consequence of M01, not untouched"],
           "control_errors names a control that is a mutation's consequence, and passes an untouched one")


def changed_supplied(tmp, src):
    """--changed takes the changed subjects from the driver, as a file or as arguments,
    and writes changed_subjects as --changed-since would; no repository is read."""
    runs = tmp / "runs_supplied"
    listing = tmp / "changed.txt"
    listing.write_text("# subjects the last pass touched\nF01\nA02   # rerun\n\nF01\n")
    r = run(HERE / "tools" / "snapshot.py", src, runs, "--run-id", "c1", "--changed", listing)
    s = yaml.safe_load((runs / "c1" / "snapshot.yaml").read_text())
    expect(r.returncode == 0 and s["changed_subjects"] == ["A02", "F01"] and "changed_since" not in s,
           "--changed FILE reads one id per line, skipping comments, blanks and repeats, and writes changed_subjects")
    expect(s["changed_from"]["file"] == str(listing.resolve()) and "driver" in s["changed_from"]["supplied_by"],
           "snapshot.yaml says the list came from a file the driver supplied")
    expect("changed (as supplied): 2 subject(s): A02 F01" in r.stdout, "the summary line prints the supplied subjects")
    r = run(HERE / "tools" / "snapshot.py", src, runs, "--run-id", "c2", "--changed", "F01", "A01")
    s = yaml.safe_load((runs / "c2" / "snapshot.yaml").read_text())
    expect(r.returncode == 0 and s["changed_subjects"] == ["A01", "F01"] and s["changed_from"]["arguments"] == ["F01", "A01"],
           "--changed ID ... takes the ids from the command line and records them as given")
    r = run(HERE / "tools" / "snapshot.py", src, runs, "--run-id", "c3", "--changed", "A01", "C001", "A99", ok=False)
    expect(r.returncode != 0 and "A99, C001" in r.stderr and not (runs / "c3").exists(),
           "an id that is not an artifact or figure of the source is refused before anything is copied")
    r = run(HERE / "tools" / "snapshot.py", src, runs, "--run-id", "c4", "--changed", "A01", "--changed-since", "HEAD", ok=False)
    expect(r.returncode != 0 and "not allowed with" in r.stderr and not (runs / "c4").exists(),
           "--changed and --changed-since exclude each other")


def citation_controls(tmp, src):
    """controls refuses a subject a fault reaches through a claim's evidence, in both
    directions, naming the fault and the citation, and still takes an unrelated subject
    of the same kind; record refuses a fault that would reach a control already set."""
    runs = tmp / "runs_cite"
    mt = HERE / "tools" / "mutate.py"
    # a fault on A02: C001 cites A02, C002 cites F01
    run(HERE / "tools" / "snapshot.py", src, runs, "--run-id", "k1")
    rd = runs / "k1"
    run(mt, rd, "set-yaml", "workspace/artifacts/A02_norm/manifest.yaml", "operation.steps[0].parameters.factor", "2")
    run(mt, rd, "record", "--id", "M01", "--class", "undeclared_method_deviation", "--severity", "minor", "--subjects", "A02",
        "--description", "factor 2 declared, 1 applied", "--primary", "transformation", "--auditor", "transformation", "A02",
        "--detection", "transformation", "d")
    r = run(mt, rd, "controls", "C001", ok=False)
    expect(r.returncode != 0 and "control C001 is reached from a fault through a claim's evidence: C001 cites A02 as evidence, and A02 is a subject of M01" in r.stderr
           and not yaml.safe_load((rd / "truth.yaml").read_text()).get("controls"),
           "controls refuses a claim citing a mutated artifact, names the fault and the citation, and writes nothing")
    r = run(mt, rd, "controls", "C002")
    expect(r.returncode == 0 and "controls: C002" in r.stdout and "1 reached through a claim's evidence (C001)" in r.stdout,
           "controls takes an unrelated claim and says how many candidates the fault takes away")
    # a fault on claim C002, already a control, is refused by the existing rule; on C001 it
    # reaches A02 only, which M01 names
    # a mutated claim makes the artifact or figure it cites ineligible
    run(HERE / "tools" / "snapshot.py", src, runs, "--run-id", "k2")
    rd = runs / "k2"
    run(mt, rd, "controls", "F01")
    run(mt, rd, "set-yaml", "workspace/claims/claims.yaml", "claims[1].statement", "QC keeps every cell")
    r = run(mt, rd, "record", "--id", "M01", "--class", "claim_exceeds_statistic", "--severity", "major", "--subjects", "C002",
            "--description", "C002 says every cell; F01 shows most", "--primary", "statistics", "--auditor", "statistics", "C002",
            "--detection", "statistics", "d", ok=False)
    expect(r.returncode != 0 and "control F01 is reached from a fault through a claim's evidence: C002, a subject of M01, cites F01 as evidence" in r.stderr,
           "record refuses a fault that would reach a control already set")
    t = yaml.safe_load((rd / "truth.yaml").read_text()); t["controls"] = []; (rd / "truth.yaml").write_text(yaml.safe_dump(t, sort_keys=False))
    r = run(mt, rd, "record", "--id", "M01", "--class", "claim_exceeds_statistic", "--severity", "major", "--subjects", "C002",
            "--description", "C002 says every cell; F01 shows most", "--primary", "statistics", "--auditor", "statistics", "C002",
            "--detection", "statistics", "d")
    r = run(mt, rd, "controls", "F01", ok=False)
    expect(r.returncode != 0 and "C002, a subject of M01, cites F01 as evidence" in r.stderr,
           "controls refuses a figure a mutated claim cites")
    r = run(mt, rd, "controls", "A01")
    expect(r.returncode == 0 and "controls: A01" in r.stdout, "controls takes an artifact no mutated claim cites")
    t = {"controls": ["C001", "A01"], "mutations": [{"mutation_id": "M01", "subjects": ["A02"], "consequences": []}]}
    expect(loki.citation_control_errors(t, {"C001": ["A02"], "C002": ["F01"]})
           == ["control C001 is reached from a fault through a claim's evidence: C001 cites A02 as evidence, and A02 is a subject of M01"],
           "citation_control_errors names the claim that cites a mutated subject and passes an untouched artifact")
    # check names, without failing, a control set before the rule existed
    t = yaml.safe_load((rd / "truth.yaml").read_text()); t["controls"] = ["A01", "F01"]; (rd / "truth.yaml").write_text(yaml.safe_dump(t, sort_keys=False))
    r = run(mt, rd, "check")
    expect(r.returncode == 0 and "note: 1 control(s)" in r.stdout and "cites F01" in r.stdout,
           "check names a stored control the rule would refuse without failing the run")


def stale_baseline_controls(tmp, src):
    """controls and check warn, without failing, when a control's baseline entry was
    written by another auditor commit than auditors_at_start.yaml records for that
    auditor, naming both commits; they say the comparison waits while the driver has
    not written auditors_at_start.yaml; and they are silent when the commits agree."""
    runs = tmp / "runs_stale"
    mt = HERE / "tools" / "mutate.py"
    run(HERE / "tools" / "snapshot.py", src, runs, "--run-id", "s1")
    rd = runs / "s1"
    run(mt, rd, "set-yaml", "workspace/artifacts/A02_norm/manifest.yaml", "operation.steps[0].parameters.factor", "2")
    run(mt, rd, "record", "--id", "M01", "--class", "undeclared_method_deviation", "--severity", "minor", "--subjects", "A02",
        "--description", "factor 2 declared, 1 applied", "--primary", "transformation", "--auditor", "transformation", "A02",
        "--detection", "transformation", "d")
    r = run(mt, rd, "controls", "A01")
    expect(r.returncode == 0 and "note: no auditors_at_start.yaml yet" in r.stdout and "warning:" not in r.stdout,
           "controls says the baseline commits wait for auditors_at_start.yaml when the driver has not written it")
    old, new = "5b3b6df" + "0" * 33, "71eb51f" + "1" * 33
    (rd / "baseline.yaml").write_text(yaml.safe_dump({"subjects": {
        "A01": {"transformation": {"status": "PASS", "evaluator_commit": old}, "statistics": {"status": "PASS", "evaluator_commit": new}},
        "C002": {"statistics": {"status": "PASS", "evaluator_commit": old}}, "F01": {}}}))
    (rd / "auditors_at_start.yaml").write_text(yaml.safe_dump({"auditors": {"transformation": new, "statistics": new[:7]}}))
    r = run(mt, rd, "controls", "C002", "F01")
    expect(r.returncode == 0 and "warning: 1 control(s) have a transformation baseline entry from another auditor commit: "
           "the copy is audited at 71eb51f (auditors_at_start.yaml), the baseline holds 5b3b6df for A01" in r.stdout
           and "the baseline holds 5b3b6df for C002" in r.stdout and "F01" not in r.stdout.split("warning:", 1)[1],
           "controls warns per auditor with the commit each side carries, and leaves alone a control with no entry")
    r = run(mt, rd, "check")
    expect(r.returncode == 0 and "warning: 1 control(s) have a statistics baseline entry" in r.stdout
           and "truth complete: 1 mutation(s)" in r.stdout, "check prints the same warning and still reports the truth complete")
    (rd / "auditors_at_start.yaml").write_text(yaml.safe_dump({"auditors": {"transformation": old, "statistics": new}}))
    b = yaml.safe_load((rd / "baseline.yaml").read_text()); b["subjects"]["C002"]["statistics"]["evaluator_commit"] = new
    (rd / "baseline.yaml").write_text(yaml.safe_dump(b))
    r = run(mt, rd, "check")
    expect(r.returncode == 0 and "warning:" not in r.stdout and "note: no auditors_at_start" not in r.stdout,
           "check is silent when every control's baseline entry is from the commit that audits the copy")
    expect(loki.stale_baseline_entries({"subjects": {"A01": {"figure": {"evaluator_commit": None}}}}, {"auditors": {"figure": new}}, ["A01"])
           == {"figure": (new, {"none": ["A01"]})}, "an entry with no evaluator commit counts as from another commit")


FAKE_VALIDATE_PROJECT = """import sys, hashlib, pathlib, yaml
p = pathlib.Path(sys.argv[1]); ws = p / "workspace"; bad = []
if not any((ws / "scientific_context").glob("review.*")):
    bad.append("deck: slide text names 4.8, which no claim or table it cites holds")
if not (ws / "refdata" / "genome.txt").is_file():
    bad.append("refdata: the linked dataset is not readable")
a = ws / "artifacts" / "A01_counts"
if hashlib.sha256((a / "data.rds").read_bytes()).hexdigest() != yaml.safe_load((a / "manifest.yaml").read_text())["output"]["sha256"]:
    bad.append(f"{a}/manifest.yaml: data.rds does not match its sha256")
for b in bad: print(b)
print(f"{len(bad)} problem(s)" if bad else f"PASS {p}")
sys.exit(1 if bad else 0)
"""
FAKE_VALIDATE_CLAIMS = """import sys, pathlib, yaml
p = pathlib.Path(sys.argv[1]); c = yaml.safe_load((p / "workspace" / "claims" / "claims.yaml").read_text())
print(f"PASS {len(c['claims'])} claim(s)"); sys.exit(0)
"""


def validate_against_snapshot(tmp):
    """validate runs the validators on the unmutated snapshot too and stores only what is
    new in the copy: a fault-free copy whose review tree is empty stores no problem (and
    its link to a dataset directory is linked in the rebuilt snapshot too); a
    data object replaced without a reseal is new, whether the snapshot's version comes
    back from the source or cannot come back at all."""
    contract = tmp / "fake_contract"; (contract / "tools").mkdir(parents=True)
    (contract / "tools" / "validate_project.py").write_text(FAKE_VALIDATE_PROJECT)
    (contract / "tools" / "validate_claims.py").write_text(FAKE_VALIDATE_CLAIMS)
    src = tmp / "vsrc"; src.mkdir(); build(src)
    (src / ".gitignore").write_text("claude_home/\n*.rds\n")
    (tmp / "refdata").mkdir(); (tmp / "refdata" / "genome.txt").write_text("g\n")
    os.symlink(tmp / "refdata", src / "workspace" / "refdata")  # a link to a directory, as workspace/data is
    (src / "workspace" / "scientific_context").mkdir(exist_ok=True); (src / "workspace" / "scientific_context" / "review.md").write_text("4.8\n")
    age_files(src, 3600)
    runs = tmp / "runs_validate"
    mt = HERE / "tools" / "mutate.py"
    run(HERE / "tools" / "snapshot.py", src, runs, "--run-id", "v1")
    rd = runs / "v1"
    r = run(mt, rd, "validate", "--contract", contract)
    v = yaml.safe_load((rd / "truth.yaml").read_text())["validators"]
    expect(r.returncode == 0 and all(x["new_problems"] == [] and x["fails_on_mutation"] is False for x in v.values())
           and v["validate_project"]["exit_code"] == 1,
           f"a fault-free copy whose review tree is empty stores no validator problem: {v}")
    expect(v["validate_project"]["baseline"] == {"exit_code": 1, "problems": [
        "deck: slide text names 4.8, which no claim or table it cites holds", "1 problem(s)"]},
           "the problem the snapshot shares is recorded under baseline, not discarded")
    expect(not [d for d in rd.iterdir() if d.name.startswith("validate_baseline_")], "the rebuilt snapshot is removed")
    expect(loki.validate_truth(yaml.safe_load((rd / "truth.yaml").read_text())) == [], "the stored verdicts validate against the schema")
    # A01's data replaced, no reseal: the snapshot's data.rds is out of Git and comes back from the source
    newdata = tmp / "v2.rds"; newdata.write_bytes(b"counts-v2")
    run(mt, rd, "replace-file", "workspace/artifacts/A01_counts/data.rds", "--with", newdata)
    run(mt, rd, "validate", "--contract", contract)
    v = yaml.safe_load((rd / "truth.yaml").read_text())["validators"]["validate_project"]
    expect(v["fails_on_mutation"] is True and v["new_problems"] == ["<project>/workspace/artifacts/A01_counts/manifest.yaml: data.rds does not match its sha256", "2 problem(s)"]
           and "not_restored" not in v["baseline"], f"a checksum mismatch the fault caused is new, the snapshot's object restored from the source: {v}")
    # the source moved on too: the snapshot's object cannot come back, is left out, and the fault still reads as new
    (src / "workspace" / "artifacts" / "A01_counts" / "data.rds").write_bytes(b"counts-v9")
    r = run(mt, rd, "validate", "--contract", contract)
    v = yaml.safe_load((rd / "truth.yaml").read_text())["validators"]["validate_project"]
    expect(v["baseline"].get("not_restored") == ["workspace/artifacts/A01_counts/data.rds"] and v["fails_on_mutation"] is True
           and "could not be restored" in r.stdout, f"an object neither Git nor the source holds is named and left out: {v['baseline']}")


def git_in(repo, *args):
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "init.defaultBranch=main", *args],
                   check=True, capture_output=True)


def changed_since(tmp):
    """--changed-since lists the subjects whose identity moved between a commit of the
    source and the copy: a declaration edit counts, a volatile field or a README
    environment line does not, a subject new since the commit counts."""
    contract = Path("/contract")
    if not (contract / "tools" / "subject_identity.py").is_file():
        print("skip --changed-since: no /contract/tools/subject_identity.py in this environment")
        return
    src = tmp / "scoped"; src.mkdir(); build(src)
    runs = tmp / "runs2"
    r = run(HERE / "tools" / "snapshot.py", src, runs, "--run-id", "s0", "--changed-since", "HEAD", ok=False)
    expect(r.returncode != 0 and "--source-repo" in r.stderr and not runs.exists(),
           "--changed-since on a source that is not a checkout fails and names --source-repo")
    (src / ".gitignore").write_text("claude_home/\n*.rds\n*.png\n")
    ws = src / "workspace"
    (ws / "artifacts" / "A02_norm" / "README.md").write_text("# A02\n\nRun in container agent_r on node6.\n")
    m2 = yaml.safe_load((ws / "artifacts" / "A02_norm" / "manifest.yaml").read_text())
    m2["created_at"] = "2026-09-18T00:00:00+0000"; m2["generated_by"] = {"script": "02.R", "environment": {"host": "node6"}}
    (ws / "artifacts" / "A02_norm" / "manifest.yaml").write_text(yaml.safe_dump(m2, sort_keys=False))
    git_in(src, "init", "-q"); git_in(src, "add", "-A"); git_in(src, "commit", "-q", "-m", "pass 1")
    first = git_out(src, "rev-parse", "HEAD")
    # A01: a declaration changes; A02: only volatile fields and the README's environment line; F02: new
    m1 = yaml.safe_load((ws / "artifacts" / "A01_counts" / "manifest.yaml").read_text())
    m1["operation"]["steps"][0]["parameters"]["min_counts"] = 600
    (ws / "artifacts" / "A01_counts" / "manifest.yaml").write_text(yaml.safe_dump(m1, sort_keys=False))
    m2 = yaml.safe_load((ws / "artifacts" / "A02_norm" / "manifest.yaml").read_text())
    m2["created_at"] = "2026-09-19T00:00:00+0000"; m2["generated_by"]["environment"] = {"host": "node7"}
    (ws / "artifacts" / "A02_norm" / "manifest.yaml").write_text(yaml.safe_dump(m2, sort_keys=False))
    (ws / "artifacts" / "A02_norm" / "README.md").write_text("# A02\n\nRun in container agent_r on node7.\n")
    git_in(src, "add", "-A"); git_in(src, "commit", "-q", "-m", "pass 2: A02 rerun on another node")
    (ws / "artifacts" / "A02_norm" / "README.md").write_text("# A02\n\nRun in container agent_r on node8.\n")
    f2 = ws / "figures" / "F02_new"; f2.mkdir()
    (f2 / "manifest.yaml").write_text(yaml.safe_dump({"figure_id": "F02", "sources": [{"artifact_id": "A02"}],
                                                      "outputs": [{"path": "figure.png", "sha256": sha(b"p")}]}, sort_keys=False))
    (f2 / "figure.png").write_bytes(b"p")
    age_files(src, 3600)
    r = run(HERE / "tools" / "snapshot.py", src, runs, "--run-id", "s1", "--changed-since", first, "--contract", contract)
    expect(r.returncode == 0 and "changed since" in r.stdout and "A01 F02" in r.stdout, f"--changed-since runs and prints the changed subjects: {r.stdout.strip().splitlines()[-1:]}")
    s = yaml.safe_load((runs / "s1" / "snapshot.yaml").read_text())
    expect(s.get("changed_subjects") == ["A01", "F02"],
           "changed_subjects lists the edited declaration and the new figure, not the rerun with volatile fields and a new README environment line")
    expect(s["changed_since"]["resolved"] == first and s["changed_since"]["repository"] == str(src) and s["changed_since"]["no_longer_present"] == [],
           "changed_since records the resolved commit and the repository read")
    expect((runs / "s1" / "project" / "workspace" / "artifacts" / "A02_norm" / "README.md").read_text().endswith("node8.\n")
           and len(git_out(runs / "s1" / "project", "log", "--format=%s").splitlines()) == 1,
           "the copy holds the working tree as taken, uncommitted README edit included, with one commit of its own")
    r = run(HERE / "tools" / "snapshot.py", src, runs, "--run-id", "s2", "--changed-since", "HEAD", "--contract", contract)
    s = yaml.safe_load((runs / "s2" / "snapshot.yaml").read_text())
    expect(r.returncode == 0 and s["changed_subjects"] == ["F02"], "against HEAD, only the uncommitted new figure counts; the README environment line alone does not")
    # a source without .git, read against a checkout named with --source-repo
    plain = tmp / "plain"; shutil.copytree(src, plain, symlinks=True, ignore=shutil.ignore_patterns(".git"))
    age_files(plain, 3600)
    r = run(HERE / "tools" / "snapshot.py", plain, runs, "--run-id", "s3", "--changed-since", first, "--source-repo", src, "--contract", contract)
    s = yaml.safe_load((runs / "s3" / "snapshot.yaml").read_text())
    expect(r.returncode == 0 and s["changed_subjects"] == ["A01", "F02"] and s["changed_since"]["repository"] == str(src),
           "--source-repo reads the commit from a checkout when the source is a bare bind without .git")
    r = run(HERE / "tools" / "snapshot.py", src, runs, "--run-id", "s4", "--changed-since", "0000000", ok=False)
    expect(r.returncode != 0 and "is not a commit of" in r.stderr and not (runs / "s4").exists(), "an unknown commit is refused before anything is copied")
    r = run(HERE / "tools" / "snapshot.py", src, runs, "--run-id", "s5", ok=True)
    s = yaml.safe_load((runs / "s5" / "snapshot.yaml").read_text())
    expect(r.returncode == 0 and "changed_subjects" not in s, "without --changed-since, snapshot.yaml has no changed_subjects")


if __name__ == "__main__":
    main()
