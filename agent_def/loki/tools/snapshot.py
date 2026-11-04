#!/usr/bin/env python3
"""Copy a clean project into a new run directory and record what was copied.

    python3 tools/snapshot.py <project root> <runs dir> [--run-id ID] [--project-name NAME]
                              [--set development|held_out] [--force]
                              [--changed FILE | --changed ID ...
                               | --changed-since COMMIT [--source-repo PATH] [--contract /contract]]

Makes <runs dir>/<run_id>/project, where <run_id> defaults to
<project name>_<UTC timestamp>; the runs directory itself (mutated_data/) says
what the copies are. The name is the
project directory's own, or, when Loki sees it as a bare mount (/project), the
dataset directory workspace/data links to, or --project-name. A MUTATED_COPY.md
beside the copy says the same. The copy is a full copy of the project without .git,
claude_home, the legacy outputs/ tree, `meta_comms/` (the inbox and outbox), `.trash/` (scratch
the deny hook moved aside, not analysis content), and the audit and
scientific_context trees (these start empty, so the auditors write fresh results).
Symlinks are copied as symlinks: workspace/data keeps pointing at the dataset's
host path, which the auditors bind read-only exactly as in production.

The copy is then made a Git repository of its own (git init, one commit
"<project>: workspace at <source HEAD>", which names neither the run nor the
fact of a copy, since a clone's log goes to an auditor), because the
reproducibility auditor's launcher clones the project it audits. The source's
.gitignore is copied so data objects stay out of Git as in production; when the
bind hides it (only workspace/ and the lock are bound), snapshot.py writes one
that keeps every output the manifests declare out. Either way the copy's
repository ignores workspace/audit/ and workspace/scientific_context/, so what
the auditors write never dirties it. mutate.py commits after each mutation it
records, so a clone of the copy's HEAD holds the mutated files.

Refuses to copy while any file under the project's workspace/artifacts, figures,
claims or docs was written in the last ten minutes, because the analysis agent
is probably mid-chain and the copy would hold an inconsistent lineage; prints
the newest file and its age. --force copies anyway.

Writes snapshot.yaml (sha256 of every copied file), truth.yaml with no
mutations yet, and baseline.yaml: what the auditors had already found on the
source at the moment of the snapshot (per subject and audit type, the result
current in the source's audit subtree by status, evaluated_at and audit_id,
and every check of it by check_id, status, cause, expected and description;
nothing else), so Heimdall can tell a finding on a control from one the
auditor also made on the source. The source project is only read. Prints the
run directory.

A run can be scoped to what the last analysis pass touched: snapshot.yaml then
lists under `changed_subjects` the artifacts and figures the auditors will
re-audit anyway, so faults planted on them cost little beside a pass. The copy
is still the whole project. Two ways give the list:

--changed FILE, or --changed ID ...: the list as the trust loop's driver
computed it on the host (one subject id per line in FILE, blank lines and
`#` comments skipped). Loki's binds show no repository, and production's
committed audit results stay out of its sight (D-23), so the driver, which
runs with the repository as loop.py does, supplies the list. An id that is not
an artifact or figure of the source is refused before anything is copied.
snapshot.yaml records the file or arguments under `changed_from`.

--changed-since COMMIT, for a host that has the repository: lists the
artifacts and figures whose identity (the contract's tools/subject_identity.py:
the manifest without its volatile fields, plus the README without its
environment sentence) differs between that commit of the project and the copy
as taken (the source's HEAD plus any uncommitted change), or that did not exist
at that commit, and records the commit under `changed_since`. The commit is
read from the project's own repository when the source is a checkout;
--source-repo names a checkout of the project's repository to read instead.
"""
import argparse
import os
import shutil
import sys
import time
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import loki  # noqa: E402


MARKER = """# MUTATED COPY: not the real project

`project/` in this directory is a disposable copy of `{name}` ({src}) into which
Loki has planted hidden faults for run `{run_id}`. Its data objects, tables,
figures, manifests and claims may be wrong on purpose. Do not analyse, cite, copy
or archive anything from it; the real project is at the source path above. The
faults are listed in `truth.yaml` beside this file.
"""


def project_name(src, given=None):
    """The project's own name: --project-name, else the directory name unless it is a
    bare mount name (Loki sees the project as /project), else the dataset directory
    workspace/data links to (the analysis and its dataset share a name), else the
    `project` field of claims.yaml."""
    if given:
        return given
    if src.name not in {"project", "workspace", "analysis"}:
        return src.name
    data = loki.ws(src) / "data"
    if data.is_symlink():
        return Path(os.readlink(data)).name
    claims = loki.ws(src) / "claims" / "claims.yaml"
    if claims.exists():
        name = (yaml.safe_load(claims.read_text()) or {}).get("project")
        if name:
            return str(name)
    return src.name


QUIET_SECONDS = 600
WATCHED = ("artifacts", "figures", "claims", "docs")


def newest_write(src, trees=WATCHED):
    """The most recently written file under the watched workspace trees and its
    modification time, or (None, 0.0) when the trees hold no file."""
    newest, latest = None, 0.0
    for tree in trees:
        d = loki.ws(src) / tree
        if not d.is_dir():
            continue
        for f in d.rglob("*"):
            if f.is_file() and not f.is_symlink():
                m = f.stat().st_mtime
                if m > latest:
                    newest, latest = f, m
    return newest, latest


def copy_project(src, dst):
    dst.mkdir(parents=True)
    if loki.per_agent(src):
        return copy_per_agent(src, dst)
    for item in sorted(src.iterdir()):
        if item.name in loki.EXCLUDE_TOP:
            continue
        if item.name == "workspace":
            (dst / "workspace").mkdir()
            for w in sorted(item.iterdir()):
                if w.name in loki.EXCLUDE_WS:
                    continue
                copy_any(w, dst / "workspace" / w.name)
            # the reserved trees exist and are empty; the auditors' run commands add their subtrees
            (dst / "workspace" / "audit").mkdir()
            (dst / "workspace" / "scientific_context").mkdir()
        else:
            copy_any(item, dst / item.name)


def project_file(project, name):
    """A project's own file: in its meta_data/ once its manager has moved it there (MQ52),
    at the project root before. The same rule as the Meta-Agent's tools/project_files.py."""
    moved = Path(project) / "meta_data" / name
    return moved if moved.exists() else Path(project) / name


def copy_per_agent(src, dst):
    """A project with one folder per agent: every folder is copied without its channels
    (comms/) and its .trash/, and the auditors', the review's, the manager's and the
    presenter's output/ start empty (loki.STRIP_OUTPUT), so the auditors write fresh
    results and nothing in the copy quotes production's. Their own project code (lib/)
    comes with the copy and goes with the run."""
    skip = shutil.ignore_patterns("__pycache__", "comms", ".trash", ".allow_agent_work", ".style_draft.md", ".git")
    for item in sorted(src.iterdir()):
        if item.name in loki.EXCLUDE_TOP:
            continue
        if item.is_dir() and not item.is_symlink():
            shutil.copytree(item, dst / item.name, symlinks=True, ignore=lambda d, names, top=item: (
                set(skip(d, names)) | ({"output"} if Path(d) == top and top.name in loki.STRIP_OUTPUT else set())))
            if item.name in loki.STRIP_OUTPUT:
                (dst / item.name / "output").mkdir(exist_ok=True)
        else:
            copy_any(item, dst / item.name)


def copy_any(src, dst):
    if src.is_symlink():
        dst.symlink_to(Path(src.readlink()))
    elif src.is_dir():
        shutil.copytree(src, dst, symlinks=True, ignore=shutil.ignore_patterns("__pycache__"))
    else:
        shutil.copy2(src, dst)


def read_changed(given, src):
    """The subject ids --changed names: from the one file it names (one id per line,
    blank lines and `#` comments skipped) or from its arguments. Each must be an
    artifact or figure of the source. Returns (sorted unique ids, where they came from)."""
    if len(given) == 1 and Path(given[0]).is_file():
        path = Path(given[0]).resolve()
        lines = [ln.split("#", 1)[0].strip() for ln in path.read_text().splitlines()]
        ids = [ln for ln in lines if ln]
        origin = {"file": str(path)}
    else:
        ids = [g.strip() for g in given if g.strip()]
        origin = {"arguments": ids}
    subjects = {s for s in loki.project_subjects(src) if not loki.CLAIM_ID.match(s)}
    unknown = sorted(set(ids) - subjects)
    if unknown:
        raise SystemExit(f"--changed names {', '.join(unknown)}, not an artifact or figure of {src} "
                         f"(its subjects: {', '.join(sorted(subjects)) or 'none'})")
    return sorted(set(ids)), origin


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("project", type=Path)
    ap.add_argument("runs", type=Path)
    ap.add_argument("--run-id", default=None)
    ap.add_argument("--project-name", default=None, help="the project's name for the run id and the truth (default: derived)")
    ap.add_argument("--set", dest="mutation_set", choices=["development", "held_out"], default="development")
    ap.add_argument("--force", action="store_true",
                    help=f"copy even if a watched file was written in the last {QUIET_SECONDS // 60} minutes")
    scope = ap.add_mutually_exclusive_group()
    scope.add_argument("--changed", nargs="+", metavar="FILE|ID", default=None,
                       help="the changed subjects as the driver computed them: one file with one id per line, or the ids")
    scope.add_argument("--changed-since", metavar="COMMIT", default=None,
                       help="list in snapshot.yaml the artifacts and figures whose identity differs from this commit of the project")
    ap.add_argument("--source-repo", type=Path, default=None,
                    help="a checkout of the project's repository to read COMMIT from, when the source itself is not one")
    ap.add_argument("--contract", default="/contract", help="the contract whose tools/subject_identity.py defines identity")
    args = ap.parse_args()
    src = args.project.resolve()
    if not project_file(src, "contract.lock.yaml").exists():
        sys.exit(f"{src} has no contract.lock.yaml; it is not a project root")
    repo = None
    if args.changed is not None:
        given, origin = read_changed(args.changed, src)
    if args.changed_since:
        repo = (args.source_repo or src).resolve()
        if loki.git_commit(repo)[0] is None:
            sys.exit(f"{repo} is not a Git checkout, so --changed-since cannot read {args.changed_since}; "
                     f"pass --source-repo with a checkout of the project's repository (the production bind shows "
                     f"only workspace/ and the lock, not .git/)")
        if not loki.ws(repo).is_dir():
            sys.exit(f"{repo} has no workspace/ or analysis/output/; --source-repo must be a checkout of the project itself")
        si = loki.load_subject_identity(args.contract)
        loki.resolve_commit(repo, args.changed_since)
    newest, latest = newest_write(src)
    age = time.time() - latest
    if newest is not None and age < QUIET_SECONDS and not args.force:
        sys.exit(f"{newest.relative_to(src)} was written {age:.0f} s ago; the analysis agent is probably "
                 f"still running and a copy taken now would hold an inconsistent lineage. Wait until no "
                 f"file under {loki.ws_rel(src)}/{', '.join(WATCHED)} has changed for {QUIET_SECONDS // 60} minutes, "
                 f"or pass --force.")
    name = project_name(src, args.project_name)
    run_id = args.run_id or f"{name}_{time.strftime('%Y-%m-%d_%H%M%S', time.gmtime())}"
    run_dir = args.runs.resolve() / run_id
    if run_dir.exists():
        sys.exit(f"{run_dir} exists; choose another --run-id")
    (run_dir / "mutations").mkdir(parents=True)
    copy_project(src, run_dir / "project")
    commit, dirty = loki.git_commit(src)
    gitignore = loki.write_copy_gitignore(src, run_dir / "project")
    files = loki.inventory(run_dir / "project")
    head = loki.init_copy_repository(run_dir / "project", loki.snapshot_message(name, commit, run_id))
    snapshot = {"source": str(src), "copied_at": loki.now(), "files": files,
                "git": {"commit": head, "gitignore": gitignore}}
    scoped = ""
    if args.changed is not None:
        snapshot["changed_from"] = dict(origin, supplied_by="the driver, which computed the list on the host with the repository")
        snapshot["changed_subjects"] = given
        scoped = f"\nchanged (as supplied): {len(given)} subject(s){': ' + ' '.join(given) if given else ''}"
    if args.changed_since:
        resolved, changed, gone = loki.changed_subjects(run_dir / "project", repo, args.changed_since, si)
        snapshot["changed_since"] = {"commit": args.changed_since, "resolved": resolved, "repository": str(repo),
                                     "compared_with": "the copy as taken", "no_longer_present": gone}
        snapshot["changed_subjects"] = changed
        scoped = (f"\nchanged since {resolved[:7]}: {len(changed)} subject(s)"
                  f"{': ' + ' '.join(changed) if changed else ''}"
                  f"{f'; {len(gone)} present then but not now: ' + ' '.join(gone) if gone else ''}")
    (run_dir / "snapshot.yaml").write_text(yaml.safe_dump(snapshot, sort_keys=True))
    lock = yaml.safe_load(project_file(src, "contract.lock.yaml").read_text()) or {}
    lcommit, ldirty = loki.git_commit(loki.HERE)
    truth = {
        "run_id": run_id,
        "created_at": loki.now(),
        "set": args.mutation_set,
        "loki": {"commit": lcommit or "unknown", "dirty": bool(ldirty)},
        "source_project": {"path": str(src), "name": name,
                           "git_commit": commit or "none", "uncommitted_changes": dirty or 0,
                           "snapshot_files": len(files)},
        "contract_version": str((lock.get("contract") or {}).get("version", "unknown")),
        "controls": [],
        "validators": {},
        "mutations": [],
    }
    (run_dir / "truth.yaml").write_text(yaml.safe_dump(truth, sort_keys=False))
    baseline = loki.write_baseline(run_dir, loki.audit_baseline(src, run_id))
    (run_dir / "MUTATED_COPY.md").write_text(MARKER.format(run_id=run_id, name=name, src=src))
    print(f"{run_dir}\n{len(files)} file(s) copied from {name} at {commit[:7] if commit else 'no commit'}"
          f"{f' ({dirty} uncommitted)' if dirty else ''}; contract {truth['contract_version']}; set {args.mutation_set}\n"
          f"{baseline}\ncopy committed as {head[:7]} with {gitignore}{scoped}")


if __name__ == "__main__":
    main()
