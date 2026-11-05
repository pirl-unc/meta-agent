#!/usr/bin/env python3
"""Commit each auditor's results in the project's repository once the auditor is quiet.

    python3 tools/commit_audits.py [--skip AGENT ...] [--dry-run] [--root DIR]

An auditor writes under <project>/workspace/audit/<subtree>/ but binds only that
subtree, not the project's repository, so it cannot commit what it wrote; the
analysis agent binds workspace/ whole and cannot see the repository's .git either.
This tool commits for both: an auditor's subtree, or the analysis agent's
workspace/ minus the evaluators' subtrees, with the message the analysis agent left
in workspace/comms/commit_message.md when it left one (the file is consumed). For
every agent in the registry (agents.yaml and site.yaml, registry.py) it takes the one
read-write bind under its production project's workspace/ (an auditor's audit/<subtree>,
the review's scientific_context, the presenter's presentations) and the project; a Loki copy is
not a repository and is never a default context. When the
subtree has uncommitted changes and the agent is not in --skip, it runs
`git add -A` on the subtree and commits with a message naming the agent and the
number of files. The host program (broker.py) calls it every audit_commit_seconds
(policy.yaml) with --skip for every agent that has a Slurm job or a session file
younger than session_fresh_seconds, so a subtree is never committed under a
session that is still writing it. Run by hand with no --skip to commit now.
"""
import argparse
import re
import subprocess
import sys
import time
from pathlib import Path

import yaml

# Kept for the readers that import it. The commit uses `other_subtrees`, because a fixed
# pair cannot know about an agent that writes here and was added later (D-202).
EVALUATOR_SUBTREES = ("workspace/audit", "workspace/scientific_context")
# The channel folder is `comms/`, and was `meta_comms/` until 2026-10-17; the
# agents move one at a time, so both are read, newest name first (D-272).
MESSAGE_FILES = ("workspace/comms/commit_message.md",
                 "workspace/meta_comms/commit_message.md")
MESSAGE_FILE = MESSAGE_FILES[0]      # kept for the readers that import it


def audit_binds(reg):
    """[(agent, project path, subtree)] for every agent in the registry that writes into its
    production project; the analysis agent's subtree is "workspace" (the whole workspace
    minus the evaluators')."""
    out = []
    for agent in reg.agents:
        try:
            plan = reg.plan(agent, session=True)
        except Exception:
            continue   # not plannable on this host now (registry.py check says why)
        if not plan.project:
            continue
        project = Path(plan.project)
        if (reg.agents.get(agent) or {}).get("registry"):
            # An agent of a project's agent_registry.yaml writes its own folder in the
            # project, the one it works in, and nothing it writes lies under workspace/.
            own = [s for s, d, m in plan.binds if d == plan.workdir and m == "rw"]
            if own:
                try:
                    out.append((agent, project, OWN_FOLDER + str(Path(own[0]).relative_to(project))))
                except ValueError:
                    pass
            continue
        for src, dst, mode in plan.binds:
            if mode != "rw" or src.startswith("${"):
                continue
            try:
                rel = Path(src).relative_to(project)   # not is_relative_to: the host's Python may predate 3.9
            except ValueError:
                continue
            if str(rel) == "workspace":
                out.append((agent, project, "workspace"))
                break
            if str(rel).startswith("workspace/"):
                # an auditor's audit/<subtree>, the review's scientific_context, the
                # presenter's presentations: whatever the registry lets it write there
                out.append((agent, project, str(rel)[len("workspace/"):]))
                break
    return out


# Marks an agent's own folder at the top of a project in the one-folder-per-agent layout,
# as opposed to a subtree of workspace/; no two of those folders nest, so none excludes
# another.
OWN_FOLDER = "/"


def other_subtrees(binds, project, subtree):
    """The paths to exclude from this row's commit: every other agent's own bind here.

    Only the analysis agent's row covers `workspace` whole, and every other agent writes a
    subtree inside it. Excluding a fixed pair left `workspace/presentations` inside the
    analysis agent's context, so while the Presenter was writing a deck the analysis row
    committed it in pieces under a message naming neither the agent nor the work: six such
    commits on 2026-10-11, one of which carried a finished collaborators PDF while the other
    deck's slides were still being written. The per-agent skip could not prevent it, because
    the commit was never attributed to the Presenter at all. Taking the list from the
    registry's own discovery covers every agent that writes here, including one added after
    this was written.
    """
    if subtree != "workspace":
        return []
    out = {f"workspace/{s}" for a, p, s in binds if p == project and s != "workspace"}
    return sorted(out | set(EVALUATOR_SUBTREES))


def analysis_message(project, agent, n):
    """The commit message for the analysis agent's changes: the one it left in
    workspace/comms/commit_message.md (consumed), else a plain one."""
    f = next((project / m for m in MESSAGE_FILES if (project / m).exists()),
             project / MESSAGE_FILE)
    if f.exists() and f.read_text().strip():
        text = f.read_text().strip()
        f.rename(f.with_name(".last_commit_message.md"))
        return text + f"\n\nWritten by the {agent} agent; committed by the job system once its session ended."
    # No author is named here. This sweep commits whatever is uncommitted in the
    # workspace, and that is not always the agent's work: the Meta-Agent edits a
    # project's rule file, lock and .gitignore, and on 2026-10-02 two such edits were
    # committed as "written by the Brudno_InVivoCART_2026 agent", which was false.
    # The agent is named as whose session ended, which is what this program knows.
    return (f"Workspace: {n} file(s) committed by the job system\n\n"
            f"Swept after the {agent} agent's session ended, "
            f"{time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}. No commit_message.md "
            "was left, so this commit names no author: the agent, another agent with a "
            "bind here, or the user may have written these files.")


def git(project, *args):
    return subprocess.run(["git", "-C", str(project), *args], capture_output=True, text=True)


LOOP_MARKER = ".loop_no_autocommit"
LOOP_MARKER_STALE = 24 * 3600  # a marker older than this is ignored (a loop that died without cleanup)


def loop_holds(project):
    """True while an analysis loop owns this project's commits: a fresh marker it
    writes at start and removes at end (loop.py). The host program leaves such a
    project alone so the loop can batch its commits (D-53)."""
    m = project / LOOP_MARKER
    try:
        return m.is_file() and (time.time() - m.stat().st_mtime) < LOOP_MARKER_STALE
    except OSError:
        return False


def untrack_ignored(project, rel, log=print):
    """Drop from the index the files under `rel` that the ignore rules now cover.

    `git add -A` leaves a tracked file tracked however many ignore rules now match it, so
    an agent that adds `__pycache__/` to its ignore file still has the compiled files in
    Git and has to ask a person to run `git rm --cached` for it. This does that, inside
    the one folder being committed and nowhere else, and returns the paths it dropped.
    """
    r = git(project, "ls-files", "-i", "-c", "--exclude-standard", "--", rel)
    paths = [p for p in r.stdout.splitlines() if p.strip()] if r.returncode == 0 else []
    if not paths:
        return []
    out = git(project, "rm", "--cached", "-q", "--", *paths)
    if out.returncode != 0:
        log(f"audits: could not untrack {len(paths)} ignored file(s) under {rel} in "
            f"{project}: {(out.stderr or out.stdout).strip()[:200]}")
        return []
    return paths


def prune_holds(folder, reg=None, log=None, queue_file=None):
    """Drop the holds of a session that has gone, before the holds are read.

    A hold is ended by its holder's Slurm job leaving the queue, and every command of the
    check-out tool prunes before it answers. The host runs no such command, so a hold left
    by a session that has ended would keep its path out of this commit for as long as the
    file sits there, which is for ever. The tool's own `prune` is what decides, so the
    rule lives in one place; a run that fails leaves the holds as they are, which only
    delays a commit (ARC-CM25, ARC-CM26).
    """
    named = getattr(reg, "paths", {}).get("meta_agent") if reg else None
    if not named:
        return                      # no registry to say where the tool is: nothing to run
    tool = Path(named) / "tools" / "checkouts.py"
    if not (tool.is_file() and (Path(folder) / "comms" / "checkouts").is_dir()):
        return
    try:
        cmd = [sys.executable, str(tool), "prune", "--root", str(folder)]
        if queue_file:
            cmd += ["--queue", str(queue_file)]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as e:
        if log:
            log(f"audits: the check-outs of {folder} could not be pruned: {type(e).__name__}")
        return
    said = (r.stdout or "").strip()
    if log and said and "gone" in said:
        log(f"audits: {said}")


def held_paths(project, rel):
    """What the sessions of the agent whose folder is `rel` have checked out, as paths in
    the project. Each session writes one file in the folder's `comms/checkouts/`, and a
    path in one is in another session's hands, so it waits for a later pass. `prune_holds`
    runs first, so a hold left by a session that has gone is not read here."""
    out = []
    for f in sorted((Path(project) / rel / "comms" / "checkouts").glob("*.yaml")):
        try:
            doc = yaml.safe_load(f.read_text()) or {}
        except (OSError, ValueError, yaml.YAMLError):
            continue
        out += [f"{rel}/{h['path']}" for h in doc.get("holds") or [] if h.get("path")]
    return out


def commit_row(reg, binds, agent, declared, subtree, message=None, dry_run=False, log=print):
    """Commit one agent's own path in its project; True when a commit was made.

    `message` replaces the one this program would write, for an agent that asked for the
    commit and said what it is.
    """
    project = reg.local(declared)
    if not (project / ".git").is_dir() or loop_holds(project):
        return False
    rel = (subtree[len(OWN_FOLDER):] if subtree.startswith(OWN_FOLDER)
           else "workspace" if subtree == "workspace" else f"workspace/{subtree}")
    excludes = [f":(exclude){e}" for e in other_subtrees(binds, declared, subtree)]
    prune_holds(Path(project) / rel, reg, log)
    excludes += [f":(exclude){e}" for e in held_paths(project, rel)]
    st = git(project, "status", "--porcelain", "--", rel, *excludes)
    if st.returncode != 0:
        log(f"audits: {agent}: git status failed in {project}: {st.stderr.strip()[:200]}")
        return False
    files = [line for line in st.stdout.splitlines() if line.strip()]
    if dry_run:
        if files:
            log(f"audits: {agent}: {len(files)} change(s) under {rel} would be committed")
        return False
    if files:
        add = git(project, "add", "-A", "--", rel, *excludes)
        if add.returncode != 0:
            log(f"audits: {agent}: git add failed in {project}: "
                f"{(add.stderr or add.stdout).strip()[:200]}")
            return False
    gone = untrack_ignored(project, rel, log)
    if not files and not gone:
        return False
    n = len(files) + len(gone)
    if message:
        msg = (f"{message.strip()}\n\nAsked for by the {agent} agent and committed by the "
               f"job system, {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}; "
               f"{n} file(s) under {rel}.")
    elif subtree == "workspace":
        msg = analysis_message(project, agent, n)
    elif subtree.startswith(OWN_FOLDER):
        msg = (f"{agent}: {n} file(s) under {rel}\n\n"
               f"Written by the {agent} agent in its own folder; committed by the job system "
               f"once its session ended, {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}.")
    else:
        msg = (f"Audit results: {agent}, {n} file(s) under {rel}\n\n"
               f"Written by the {agent} agent; committed by the job system once its session ended, "
               f"{time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}.")
    if gone:
        msg += ("\n\nUntracked here, because this folder's ignore rules now cover them: "
                + ", ".join(gone[:20]) + (" ..." if len(gone) > 20 else ""))
    # `-i` only where something was untracked: a commit limited to a pathspec takes the
    # working tree for those paths and so re-adds a file whose index entry has just been
    # dropped, which left the compiled files tracked and the message claiming otherwise.
    # With `-i` the staged removal is recorded as well. It is not the default because it
    # also commits whatever else is staged, and nothing else stages in these trees.
    form = ["commit", "-q", "-m", msg] + (["-i"] if gone else []) + ["--", rel] + excludes
    c = git(project, *form)
    if c.returncode == 0:
        log(f"audits: {agent}: committed {n} file(s) under {rel} in {project}"
            + (f", untracking {len(gone)}" if gone else ""))
        return True
    log(f"audits: {agent}: commit failed in {project}: {(c.stderr or c.stdout).strip()[:200]}")
    return False


# An agent asks for its own folder to be committed now by writing this file into its own
# request folder, with the commit message as its content; an empty file is fine. It is
# its own writer, so no second writer enters the tree: the agent has chosen the moment,
# which the quiet sweep cannot do for it while its session runs. The file is renamed
# rather than removed once the commit is made, so the agent can see it was taken up.
REQUEST_FILE = "commit_now.md"
REQUEST_DONE = "commit_now.done.md"


def commit_requests(reg, root, dry_run=False, log=print):
    """Commit the folder of each agent that asked, even while its session runs."""
    made = 0
    binds = audit_binds(reg)
    rows = {a: (p, s) for a, p, s in binds}
    for req in sorted((Path(root) / "spool").glob(f"*/{REQUEST_FILE}")):
        agent = req.parent.name
        try:
            message = req.read_text().strip()
        except OSError:
            continue
        if dry_run:
            log(f"audits: {agent} has asked for its own folder to be committed")
            continue
        row = rows.get(agent)
        if not row:
            log(f"audits: {agent} asked for a commit and has no folder of its own in a "
                f"project here; nothing was committed")
        else:
            declared, subtree = row
            if commit_row(reg, binds, agent, declared, subtree, message=message or None, log=log):
                made += 1
            else:
                log(f"audits: {agent} asked for a commit and nothing under its folder had changed")
        req.rename(req.with_name(REQUEST_DONE))
    return made


def commit_quiet(reg, skip=(), dry_run=False, log=print):
    """Commit each quiet auditor's subtree; return the number of commits made."""
    made = 0
    binds = audit_binds(reg)
    for agent, declared, subtree in binds:
        if agent in skip:
            continue
        if commit_row(reg, binds, agent, declared, subtree, dry_run=dry_run, log=log):
            made += 1
    return made


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--skip", nargs="*", default=[], metavar="AGENT")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import registry
    n = commit_quiet(registry.Registry(), set(a.skip), a.dry_run)
    print(f"{n} commit(s) made")


if __name__ == "__main__":
    main()
