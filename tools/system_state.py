#!/usr/bin/env python3
"""Generate docs/system_state.yaml and docs/system_state.md from what exists.

The registry (docs/agent_registry.md) states design: what each component is
for and what it owns. This tool states operational state, read from the
sources that hold it, so no document has to be edited by hand when a version
is pinned, an image is built, or an auditor runs:

  docs/projects.yaml, docs/components.yaml   which projects and components exist by design
  <resources>/{contracts,skills,images,agent_analysis_{r,py,sh}}  repo/ HEAD, VERSION, versions/ worktrees, built .sif or installed library
  <project>/contract.lock.yaml               pins, compared with the worktrees and .sif
  <project>/agent_registry.yaml              which agents the project has, where each one
                                             runs and what the job system calls it
  <workspace>/{artifacts,figures}            manifests and the image each records
  <workspace>/claims/claims.yaml             how many claims, of which kind and status
  <audit results>/*/audit.yaml               every result: status, evaluator, contract
  <decks>/*/deck.yaml                        what each deck carries and when it was built
  <setup>/                                   files, skill links, inbox, outbox, hook, Git
  <setup>/claude_home/                       live sessions, guard warnings

Where the workspace, each audit's results and the decks are is resolved from the project
itself, through the contract it reads, which is the newest release (MQ95), so a project
that keeps one folder per agent and a
project that keeps one workspace are both read without naming either shape here
(tools/project_paths.py). A project of the first kind is a folder of agent setups: each
agent's folder is read as a setup of its own, and the project is read for what a project
holds.

Usage: system_state.py [--checksums] [--check] [--root /managed]
  --checksums  hash built .sif files and compare with the locks (minutes per image,
               cached by size and mtime under claude_home/.cache/)
  --check      exit 1 when the committed docs/system_state.yaml differs from a fresh
               generation, ignoring the timestamp and session activity

The document opens with what is finished, then what is wrong. A project is reportable
when every claim is PASS or ACCEPTED, no audit result is stale, and its decks were built
after the last change to claims, artifacts, figures or audit results; the tool prints
those as REPORTABLE. Before D-128 every line it produced was a defect, so a finished
analysis read exactly like an unfinished one.

Only a session that can see everything the committed state already describes may
write it. A session started with a subset of the projects bound would otherwise
replace what is known about the others with "not mounted", and an unmounted project
is unknown, not absent. Such a session is told what it cannot see and writes
nothing; --check says the committed state cannot be checked from here.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import yaml
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from work_area import mac_without_config, read_yaml as read_work_yaml  # noqa: E402  '{root}' filled from system/config.yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comms import inbox_dir, outbox_dir  # noqa: E402
from locks import LOKI_COPIES, VERSION_NUMBERS, loki_copy_locks  # noqa: E402
from project_files import project_file  # noqa: E402
import agent_registry  # noqa: E402
import project_paths  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import live_sessions  # noqa: E402

DOCS = HERE.parent / "docs"
CACHE = HERE.parent / "claude_home" / ".cache" / "sif_sha256.json"
# Each resource: the folder it is bound at under the resources root, and where the same
# folder sits in the tree. The second is what Git is asked about: a resource's source
# folder is one folder of a repository (ARC-LK08), and the bind at the resources root
# starts below that repository's root, so Git sees no repository there at all.
RESOURCES = {"contract": ("contracts", "analysis_agent_def/shared_resources/contracts"),
             "skills": ("skills", "meta/agent_def/shared_resources/skills"),
             "image": ("images", "meta/agent_def/shared_resources/images"),
             "jobs": ("jobs", "meta/agent_def/shared_resources/jobs"),
             "software/agent_analysis_r": ("agent_analysis_r", "analysis_agent_def/shared_resources/agent_analysis_r")}
# Resources with no versions/: one checkout every agent binds as it is, and a library the
# image installs, so the image's own pin is what pins it (ARC-SW12).
UNVERSIONED = {"skills": "not versioned; every agent binds repo/",
               "software/agent_analysis_r": "not versioned; the agent_r image installs it"}


def lock_entry(lock, key):
    """The lock's entry for a resource key; "software/<name>" is nested under software."""
    entry = lock
    for part in key.split("/"):
        entry = (entry or {}).get(part)
    return entry or {}
SETUP_FILES = [".allow_agent_work", "CLAUDE.md", "README.md", "DSB_README.md", ".gitignore"]
# A project in the one-folder-per-agent tree is not itself an agent setup: it holds one
# folder per agent, its own README and the registry that declares them, and the run
# command is the tree's one launcher rather than a script of its own.
LAYOUT_PROJECT_FILES = [".allow_agent_work", "README.md", ".gitignore", "agent_registry.yaml"]
# An agent's folder inside such a project: the rule file importing the four tiers, the
# file for rules the agent adds itself, and its project rules. Not the write sentinel the
# image's guard needs: the tree's launcher touches it in every writable bind at start, so
# a folder without one is an agent that has not run there yet, not work owed.
LAYOUT_AGENT_FILES = ["CLAUDE.md", "THIS_AGENTS_RULES.md", "rules/PROJECT_RULES.md"]
# An agent type's folder under the tree's shared_resources/: the code and rules every
# project's agent of that type binds, with no CLAUDE.md of its own, because the rule file
# that imports the tiers is in each project's agent folder.
LAYOUT_TYPE_FILES = ["README.md", "rules/AGENT_TYPE_RULES.md"]
# .trash/ is on this list because the image's deletion guard tells an agent to move
# files there; a setup that does not ignore it turns that instruction into a commit of
# whatever the agent was told not to delete (the Hess project, 2026-10-01).
GITIGNORE_ENTRIES = ["claude_home/", "DSB_README.md", "comms/", "meta_comms/", "image/", "*.sif",
                     ".trash/"]
# The same runtime state, ignored at the root of a project that holds one folder per
# agent: each agent's channels and trash are one level down, so the entries carry `*/`.
LAYOUT_PROJECT_GITIGNORE = ["claude_home/", "*/comms/", "image/", "*.sif", "*/.trash/", ".trash/"]


# ---------------------------------------------------------------- helpers

def git(path, *args):
    try:
        out = subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return out.stdout.strip() if out.returncode == 0 else None


def git_state(path):
    """What Git says about a folder: its own repository where it has one, and otherwise
    the repository that holds it, with every answer scoped to the folder. A shared
    resource's source folder is one folder of a larger repository (ARC-LK08), so the
    commit that matters for it is the last one that touched it, not that repository's
    HEAD, and `uncommitted_changes` counts only what is uncommitted inside it."""
    path = Path(path)
    top = git(path, "rev-parse", "--show-toplevel")
    if not top:
        return {"repository": False}
    own = Path(top).resolve() == path.resolve()
    rel = "." if own else (git(path, "rev-parse", "--show-prefix") or "").rstrip("/")
    scope = [] if own else ["--", rel]
    status = git(Path(top), "status", "--porcelain", *(["--"] + [rel] if not own else []))
    commit = git(Path(top), "log", "-1", "--format=%H", *scope)
    return {
        "repository": True,
        "own_repository": own,
        "holder": None if own else str(top),
        "folder": None if own else rel,
        "commit": commit,
        "describe": (git(Path(top), "describe", "--tags", "--always", commit)
                     if own and commit else None),
        "committed_at": git(Path(top), "log", "-1", "--format=%cI", *scope),
        "subject": git(Path(top), "log", "-1", "--format=%s", *scope),
        "uncommitted_changes": len(status.splitlines()) if status is not None else None,
    }


# What a released copy holds that its source folder does not, or holds differently by
# design: the commit the release was exported from, the built images, the location files
# the release installs from the working folder, and caches.
RELEASE_EXTRAS = {"RELEASE_COMMIT", "site.yaml", "mirror.yaml", "notify.yaml", "DSB_README.md"}
# Operational files beside the source: a backup a session wrote before editing, and the
# software record a build writes into the version folder.
RELEASE_IGNORE = (".bak.", ".before_", ".software.yaml")


def source_vs_release(source, released):
    """The files that differ between a resource's source folder and a released copy of
    it, which is what says whether a release carries the source as it now stands. The
    commit cannot answer it: a release exported before the fold of the nested
    repositories names a commit the holding repository does not have (ARC-LK38)."""
    source, released = Path(source), Path(released)

    def files(root):
        out = {}
        for f in root.rglob("*"):
            if not f.is_file() or f.is_symlink():
                continue
            rel = f.relative_to(root)
            if rel.name in RELEASE_EXTRAS or rel.suffix in (".sif", ".pyc", ".pyo") \
                    or any(s in rel.name for s in RELEASE_IGNORE) \
                    or "__pycache__" in rel.parts or ".pytest_cache" in rel.parts \
                    or rel.parts[0] in ("versions", "library"):
                continue
            out[str(rel)] = f
        return out

    a, b = files(source), files(released)
    changed = sorted(set(a) ^ set(b))
    for rel in sorted(set(a) & set(b)):
        try:
            if a[rel].read_bytes() != b[rel].read_bytes():
                changed.append(rel)
        except OSError:
            changed.append(rel)
    return sorted(changed)


def version_key(name):
    """A version folder's name as a sortable tuple, so v0.2.9 sorts below v0.2.90."""
    return tuple(int(x) if x.isdigit() else -1 for x in name.lstrip("v").split("."))


def version_state(v, repo, holder=None):
    """A released version folder: a linked worktree (older releases) or a plain copy of
    the tag with the commit in RELEASE_COMMIT (D-112). A copy's drift is its tracked
    files differing from that commit; untracked files such as a built .sif do not count.
    `holder` is where the repository that holds the source folder can be seen, which is
    the tree rather than the bind at the resources root."""
    v, repo = Path(v), Path(repo)
    if (v / ".git").exists():
        return git_state(v)
    ask = Path(holder) if holder else repo
    commit = read_text(v / "RELEASE_COMMIT") or git(ask, "rev-parse", f"{v.name}^{{commit}}")
    if not commit:
        return {"repository": False}
    diff = git(ask, f"--work-tree={v}", "diff", "--name-only", commit)
    return {
        "repository": True,
        "commit": commit,
        "describe": git(ask, "describe", "--tags", "--always", commit),
        "committed_at": git(ask, "log", "-1", "--format=%cI", commit),
        "subject": git(ask, "log", "-1", "--format=%s", commit),
        "uncommitted_changes": len(diff.splitlines()) if diff is not None else None,
    }


def read_yaml(path):
    try:
        return read_work_yaml(path)
    except (OSError, yaml.YAMLError) as e:
        return {"error": f"{type(e).__name__}: {e}"}


def read_text(path, default=None):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return default


def iso(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000") if ts else None


def sha256_cached(path):
    st = path.stat()
    key = f"{path}|{st.st_size}|{st.st_mtime_ns}"
    cache = {}
    if CACHE.exists():
        try:
            cache = json.loads(CACHE.read_text())
        except ValueError:
            cache = {}
    if key in cache:
        return cache[key]
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 24), b""):
            h.update(chunk)
    cache[key] = h.hexdigest()
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(cache, indent=1))
    return cache[key]


def link_state(path, resolve_root=None):
    """A symlink's target and whether it resolves, here or under resolve_root."""
    path = Path(path)
    if not path.is_symlink():
        return {"present": path.exists(), "link": False}
    target = os.readlink(path)
    resolves = path.exists()
    if not resolves and resolve_root and target.startswith("/skills/"):
        resolves = (Path(resolve_root) / target[len("/skills/"):]).exists()
    return {"present": True, "link": True, "target": target, "resolves": resolves}


IMPORT_RE = re.compile(r"^@\.claude/skills/([A-Za-z0-9_-]+)/SKILL\.md\s*$", re.M)
# An agent with no setup of its own may import a skill by the path its own container
# binds it at, rather than through its `.claude/skills/` link. Both forms reach the
# skill; a check that knew only the link form reported this agent as importing no
# writing skill while it was importing it by path.
PATH_IMPORT_RE = re.compile(r"^@(?:/skills|/managed/agent_resources/skills/repo)"
                            r"/[A-Za-z0-9_-]+/([A-Za-z0-9_-]+)/SKILL\.md\s*$", re.M)
STYLE_SKILL = "communication-style"
# The rule tiers an agent in the one-folder-per-agent tree imports, the first of which
# requires the shared writing skill of every agent in the tree.
TIER_IMPORT_RE = re.compile(r"^@(/general_rules/\S+|/agent_rules/\S+|rules/\S+|THIS_AGENTS_RULES\.md)",
                            re.M)


def skill_imports_state(ws, skills_repo):
    """Every `@.claude/skills/<name>/SKILL.md` line in CLAUDE.md must resolve. The
    links point into the container's /skills, so follow them by hand. A removed or
    renamed skill leaves the import pointing at nothing and no session reports it,
    which is how the collection's rename went unnoticed for a day (D-72).

    How an agent is held to the shared writing skill differs between the two layouts,
    so both are read. An agent with a setup of its own imports the skill in its rule
    file. An agent in the one-folder-per-agent tree imports the rule tiers instead, and
    the first of them requires the skill of every agent (`GEN-W02`), which is reached as
    long as the skill is linked in the agent's `.claude/skills/`.
    """
    text = read_text(ws / "CLAUDE.md", "") or ""
    names = IMPORT_RE.findall(text)
    broken = []
    for name in names:
        skill = link_state(ws / ".claude" / "skills" / name, skills_repo)
        target = skill.get("target") or ""
        if skill.get("resolves") and target.startswith("/skills/"):
            ok = (Path(skills_repo) / target[len("/skills/"):] / "SKILL.md").exists()
        elif skill.get("resolves"):
            ok = (ws / ".claude" / "skills" / name / "SKILL.md").exists()
        else:
            ok = False
        if not ok:
            broken.append(name)
    by_path = PATH_IMPORT_RE.findall(text)
    tiers = sorted(set(TIER_IMPORT_RE.findall(text)))
    style_link = link_state(ws / ".claude" / "skills" / STYLE_SKILL, skills_repo)
    linked = bool(style_link.get("resolves"))
    named = STYLE_SKILL in names or STYLE_SKILL in by_path
    return {"imports": names, "imports_by_path": by_path, "broken": broken,
            "style_skill": named, "rule_tiers": tiers, "style_skill_linked": linked,
            "style_skill_reached": named or (bool(tiers) and linked)}


# ---------------------------------------------------------------- resources


def source_folder(base):
    """Where a shared resource's source sits: the folder itself, or its repo/ level.

    The repo/ level is being removed, one resource at a time, so both shapes are
    live at once and a resource that has lost it keeps its source at the folder
    the released copies sit beside.
    """
    inner = Path(base) / "repo"
    return inner if inner.is_dir() else Path(base)

def resource_state(resources_root, do_checksums, tree_root=None):
    out = {}
    for key, (folder, in_tree) in RESOURCES.items():
        base = Path(resources_root) / folder
        repo = source_folder(base)
        # Git is asked at the tree path, where the repository that holds the source folder
        # is visible; everything else is read at the bind, which is what the agents use.
        tree_repo = source_folder(Path(tree_root) / in_tree) if tree_root else None
        ask = tree_repo if tree_repo and tree_repo.is_dir() else repo
        entry = {
            "path": str(base),
            "mounted": base.is_dir(),
            "repo": {**git_state(ask), "VERSION": read_text(repo / "VERSION")} if repo.is_dir() else None,
            "versions": {},
        }
        # What a repo/ holds for a release it has not cut yet. The contract's changelog
        # is where an item held against the freeze is recorded (D-149), and a held item
        # is invisible in Git state: repo/ shows the commit, never what it is waiting
        # for. Counted here so the state says it rather than a reader remembering to
        # open the file.
        changelog = repo / "CHANGELOG.md"
        if changelog.is_file():
            after = changelog.read_text(errors="replace").split("## Unreleased", 1)
            held = []
            if len(after) == 2:
                for line in after[1].splitlines():
                    if line.startswith("## "):
                        break
                    if line.startswith("- **"):
                        held.append(line[4:].split("**", 1)[0])
            entry["unreleased"] = held

        vdir = base / "versions"
        newest = None
        if vdir.is_dir():
            for v in sorted(p for p in vdir.iterdir() if p.is_dir() and not p.is_symlink()):
                ver = {**version_state(v, repo, holder=ask), "VERSION": read_text(v / "VERSION"), "pinned_by": []}
                if key.startswith("software/"):
                    ver["installed"] = (v / "library").is_dir() if key.endswith("_r") else (v / "COMMIT").exists()
                if key == "image":
                    ver["built"] = {}
                    for sif in sorted(v.glob("*.sif")):
                        st = sif.stat()
                        built = {"size_bytes": st.st_size, "built_at": iso(st.st_mtime)}
                        if do_checksums:
                            built["sha256"] = sha256_cached(sif)
                        ver["built"][sif.name] = built
                entry["versions"][v.name] = ver
            newest = max(entry["versions"], key=version_key, default=None)
        if newest and repo.is_dir():
            entry["source_differs"] = source_vs_release(repo, vdir / newest)
        out[key] = entry
    return out


# ---------------------------------------------------------------- setups

def setup_state(root, skills_repo, no_inbox=False, files=None, gitignore=None, spool_name=None):
    """What an agent setup directory holds: files, links, inbox, hook, Git, sessions.

    `files` and `gitignore` are what this kind of directory must hold and must ignore,
    which differs between an agent with a setup of its own, a project that holds one
    folder per agent, that project's agent folders, and an agent type's folder in the
    tree (the four lists above). `spool_name` is the agent's name in the job system,
    which is the project's and the agent's short names joined for an agent in the tree
    and the directory's own name everywhere else.
    """
    root = Path(root)
    files = SETUP_FILES if files is None else files
    gitignore = GITIGNORE_ENTRIES if gitignore is None else gitignore
    if not root.is_dir():
        return {"path": str(root), "exists": False}
    entries = [p.name for p in root.iterdir()]
    s = {"path": str(root), "exists": True, "empty": not entries, "git": git_state(root)}
    if not entries:
        return s
    # A project's agent workspace is workspace/; every other setup is its own workspace.
    ws = root / "workspace" if (root / "workspace").is_dir() and (root / "workspace" / "CLAUDE.md").exists() else root
    s["workspace"] = str(ws)
    s["files"] = {f: (root / f).exists() or (ws / f).exists() or (root / "meta_data" / f).exists()
                  for f in files}
    ignore = (read_text(root / ".gitignore", "") or "").split()
    # An ignore file that ignores every path and then names what the repository tracks
    # needs none of the entries asked for below: anything it does not name is already
    # ignored. That is the shape a project's own ignore file has (MQ79).
    if "/**" in ignore or "*" in ignore:
        s["gitignore_missing"] = []
    else:
        s["gitignore_missing"] = [e for e in gitignore
                                  if e not in ignore and f"{ws.relative_to(root)}/{e}" not in ignore]
    # Whether this directory holds the rule file an agent starts from. A project in the
    # one-folder-per-agent tree does not: each of its agents has one, and so does each
    # agent type's folder for what it adds. The checks that read a rule file or a session
    # hook are asked only where one belongs.
    s["rule_file"] = (ws / "CLAUDE.md").exists()
    s["skill_imports"] = skill_imports_state(ws, skills_repo)
    s["skills"] = {p.name: link_state(p, skills_repo) for p in sorted((ws / ".claude" / "skills").glob("*"))}
    settings = read_yaml(ws / ".claude" / "settings.json")
    hooks = settings.get("hooks", {}).get("SessionStart", []) if isinstance(settings, dict) else []
    commands = [h.get("command", "") for g in hooks for h in g.get("hooks", [])]
    s["session_start_hook"] = {
        "present": bool(commands),
        "reads_inbox": any("inbox" in c or "session_start.sh" in c for c in commands),
        "lists_outboxes": any("outbox.py" in c for c in commands),
    }
    s["inbox_open"] = sorted(p.name for p in inbox_dir(ws).glob("*.md"))
    s["outbox_open"] = sorted(p.name for p in outbox_dir(ws).glob("*.md"))
    s["inbox_present"] = (inbox_dir(ws) / "done").is_dir()
    s["outbox_present"] = (outbox_dir(ws) / "resolved").is_dir()
    # The greyed-out prompt suggestions, off in every Claude home the setup holds,
    # including the homes Loki's copies of an auditor run from (the user, D-340).
    # A home with no settings file shows them, so a missing file reads as on.
    s["prompt_suggestions_on"] = [
        str(h.relative_to(root)) for h in sorted(root.glob("claude_home*")) if h.is_dir()
        and (read_yaml(h / ".claude" / "settings.json") or {}).get("promptSuggestionEnabled") is not False]
    gw = root / "claude_home" / "agent_guard_warnings.txt"
    s["guard_warnings"] = (read_text(gw) or "").splitlines()
    s["guard_warnings_at"] = iso(gw.stat().st_mtime) if gw.exists() else None
    s["jobs"] = jobs_state(root, ws, spool_name or root.name)
    if no_inbox:
        s["gitignore_missing"] = [e for e in s["gitignore_missing"]
                                  if e not in ("comms/", "meta_comms/")]
        s["inbox_present"] = s["outbox_present"] = None
    return s


JOBS_AGENTS = None  # set by build(): every agent name the running release resolves, or None
JOB_FINAL = {"COMPLETED", "FAILED", "CANCELLED", "TIMEOUT", "OUT_OF_MEMORY", "NODE_FAIL"}


JOBS_REPO = None  # set by build(): <resources>/jobs


def first_error(jobdir):
    """The last line of stderr.log that names an error (R's "Error in", Python's Traceback tail,
    Slurm's oom or cancel notice), shortened; a wave of jobs sharing one cause shares this line."""
    text = read_text(jobdir / "stderr.log", "") or ""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    for l in reversed(lines):
        if any(k in l for k in ("Error", "error:", "Traceback", "oom_kill", "CANCELLED", "Killed")):
            return re.sub(r"\s+", " ", l)[:80]
    return lines[-1][:80] if lines else None


def released_agent_names(current):
    """Every agent name the running job release resolves, from its own registry.

    Not `site.yaml`'s `agents` map: an agent of a project in the one-folder-per-agent
    tree is declared in that project's `agent_registry.yaml` and the release reads it
    from there, so a name absent from the map is still a name the broker starts. The
    release's own module is asked, in a subprocess so that nothing of it is loaded here,
    and None comes back when it cannot be read, which leaves the check unanswered rather
    than answered wrongly.
    """
    if not current or not (Path(current) / "registry.py").exists():
        return None
    code = ("import sys; sys.path.insert(0, '.'); import registry; "
            "print(chr(10).join(sorted(registry.Registry().agents)))")
    try:
        out = subprocess.run([sys.executable, "-c", code], cwd=str(current),
                             capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if out.returncode != 0:
        return None
    return {line.strip() for line in out.stdout.splitlines() if line.strip()} or None


def jobs_state(root, ws, agent_name):
    """The agent's request folder in the job system: <jobs repo>/spool/<agent name>/.

    The name is the one the job system knows the agent by: for an agent in the
    one-folder-per-agent tree that is its project's short name and its own joined
    (`brudno-rationale`), which is not the name of the folder it runs in.
    """
    if not JOBS_REPO or not JOBS_REPO.is_dir():
        return {"present": False}
    spool = JOBS_REPO / "spool" / agent_name
    if not spool.is_dir():
        return {"present": False}
    # Whether the released registry knows this agent: until it does, the broker holds its
    # requests (D-103). None when no release is mounted.
    j = {"present": True, "path": str(spool),
         "registered": None if JOBS_AGENTS is None else agent_name in JOBS_AGENTS}
    hb = read_text(spool / ".broker_heartbeat")
    try:
        j["heartbeat_age_s"] = round(time.time() - float(hb.split()[0])) if hb else None
    except (ValueError, IndexError):
        j["heartbeat_age_s"] = None
    counts, recent_failed = {}, []
    for d in sorted(p for p in spool.iterdir() if p.is_dir() and (p / "job.yaml").exists()):
        st = read_yaml(d / "status.yaml") or {}
        state = st.get("state") or "QUEUED"
        counts[state] = counts.get(state, 0) + 1
        if state in JOB_FINAL and state != "COMPLETED" and time.time() - (d / "status.yaml").stat().st_mtime < 86400:
            recent_failed.append((d.name, state, first_error(d)))
    j["by_state"] = counts
    j["failed_last_day"] = [f"{n} {s}" for n, s, _ in recent_failed]
    causes = {}
    for n, s, err in recent_failed:
        key = f"{s}: {err}" if err else s
        causes.setdefault(key, []).append(n)
    j["failed_by_cause"] = {k: {"count": len(v), "first": v[0], "last": v[-1]} for k, v in causes.items()}
    j["settings"] = (JOBS_REPO / "settings" / f"{agent_name}.yaml").exists()
    return j


def session_state(setup, minutes):
    """Newest session under a setup's claude_home/, using live_sessions' reading."""
    setup = Path(setup)
    if not (setup / "claude_home" / ".claude" / "sessions").is_dir():
        return None
    now = time.time()
    newest = None
    for sess in live_sessions.sessions(setup):
        last = max(filter(None, [sess["updated"], sess["transcript_mtime"]]), default=0)
        if newest is None or last > newest["last"]:
            newest = {"last": last, "status": sess["status"], "pid": sess["pid"], "session": sess["session"]}
    if newest is None:
        transcripts = list((setup / "claude_home" / ".claude" / "projects").glob("*/*.jsonl"))
        if not transcripts:
            return None
        t = max(transcripts, key=lambda p: p.stat().st_mtime)
        newest = {"last": t.stat().st_mtime, "status": "ended", "pid": None, "session": t.stem[:8]}
    age_min = (now - newest["last"]) / 60
    return {
        "last_activity": iso(newest["last"]),
        "minutes_ago": round(age_min, 1),
        "live": age_min <= minutes,
        "status": newest["status"],
        "session": newest["session"],
    }


# ---------------------------------------------------------------- projects

def reviewed_statements_moved(ws, assessments):
    """The claims whose statement has changed since the review assessed it, and the gone ones.

    The review is the one evaluator the audit view holds no column for, so
    `stale_audits.py` cannot see it and nothing reported its staleness. Its own
    `claims_file.sha256` is the wrong test: it moves whenever any claim changes, so it
    would call the review stale after an edit to a claim it assessed identically, which is
    the D-188 failure. Each assessment carries the statement it read, so the exact test is
    per claim: a literature relation belongs to the wording it was judged against.
    """
    f = Path(ws) / "claims" / "claims.yaml"
    if not f.exists():
        return None, None
    c = read_yaml(f)
    if not c or ("error" in c and len(c) == 1):
        return None, None
    current = {x.get("claim_id"): (x.get("statement") or "").strip()
               for x in (c.get("claims") or []) if isinstance(x, dict)}
    moved, gone = [], []
    for a in assessments:
        cid, stored = a.get("claim_id"), (a.get("claim") or "").strip()
        if cid is None:
            continue
        if cid not in current:
            gone.append(cid)
        elif stored and stored != current[cid]:
            moved.append(cid)
    return sorted(moved), sorted(gone)


def review_state(d, ws):
    """The Scientific Context Review's report: review.yaml with one assessment per claim.

    `d` is where the review writes, which the project's shape decides, and `ws` is the
    analysis workspace its assessments are checked against.
    """
    d = Path(d)
    r = read_yaml(d / "review.yaml") if (d / "review.yaml").exists() else {}
    if not r or ("error" in r and len(r) == 1):
        # A review.yaml that cannot be read says so. Without the field it read as a
        # review nobody has written yet, which is the one reading that asks for nothing.
        return {"present": d.is_dir(), "subjects": 0, "status_counts": {}, "last_evaluated": None,
                "unreadable": r.get("error") if isinstance(r, dict) else None,
                "evaluator_commits": [], "contract_versions": [], "wrong_audit_type": [], "results": []}
    assessments = r.get("assessments") or []
    counts = {}
    for a in assessments:
        k = a.get("relation") or "unstated"
        counts[k] = counts.get(k, 0) + 1
    moved, gone = reviewed_statements_moved(ws, assessments)
    return {"present": True, "index": (d / "review.md").exists(), "subjects": len(assessments), "status_counts": counts,
            "statements_moved": moved, "claims_gone": gone,
            "last_evaluated": r.get("reviewed_at"),
            "evaluator_commits": [c for c in [((r.get("evaluator") or r.get("reviewer") or {}).get("commit"))] if c],
            "contract_versions": [v for v in [(r.get("contract") or {}).get("version")] if v],
            "wrong_audit_type": [], "results": [{"subject": a.get("claim_id"), "status": a.get("relation")} for a in assessments]}


def presentations_state(d):
    """The decks the Presenter built: what each one carries and when it was built.
    build_deck.py writes deck.yaml at every build, and the audit view snapshot it
    used carries the moment of that build. `d` is the folder the decks are in, which
    the project's shape decides: the presenter's own output, or workspace/presentations.
    """
    d = Path(d)
    if not d.is_dir():
        return {"present": False}
    decks = []
    for f in sorted(d.glob("*/deck.yaml")):
        y = read_yaml(f)
        inputs = y.get("inputs") or {}
        snap = inputs.get("audit_view_snapshot") or {}
        decks.append({"name": f.parent.name, "audience": y.get("audience"),
                      "claims": y.get("claims") or [], "figures": y.get("figures") or [],
                      "reworded": y.get("reworded") or [],
                      "omitted": y.get("omitted") or [],
                      "built_at": snap.get("taken_at"),
                      "shown": shown_statuses(f.parent / str(snap.get("path") or "audit_view_snapshot.yaml")),
                      "claims_sha256": (inputs.get("claims_file") or {}).get("sha256"),
                      "figure_sha256": {x.get("id"): x.get("sha256")
                                        for x in inputs.get("figures") or [] if isinstance(x, dict)},
                      "rendered": sorted(x.name for x in f.parent.iterdir()
                                         if x.suffix in (".pptx", ".pdf"))})
    return {"present": True, "decks": decks}


def shown_statuses(snapshot):
    """What a deck's own audit view snapshot says about each claim it showed: the per-audit
    statuses and the overall. A deck that recorded none is {} and falls back to its build
    time (D-188)."""
    if not Path(snapshot).exists():
        return {}
    doc = read_yaml(snapshot)
    return {r["claim_id"]: {"overall": r.get("overall"), "audits": r.get("audits") or {}}
            for r in doc.get("claims") or [] if r.get("claim_id")}


def status_counts_line(a):
    """The subjects' statuses, saying which non-PASS ones their evaluator closed."""
    closed = a.get("status_counts_closed") or {}
    parts = []
    for k, v in sorted((a.get("status_counts") or {}).items()):
        n = closed.get(k, 0)
        parts.append(f"{k} {v}" + (f" ({n} closed)" if n else ""))
    return ", ".join(parts)


def audit_subtree_state(d, subtree, audit_type, ws):
    """What one evaluator's results hold. `d` is where they are, which the project's
    shape decides (tools/project_paths.py), and `ws` the workspace they judge."""
    if subtree == "scientific_context":
        return review_state(d, ws)
    d = Path(d)
    if not d.is_dir():
        return {"present": False}
    results = []
    for f in sorted(d.glob("*/audit.yaml")):
        r = read_yaml(f)
        if "error" in r and len(r) == 1:
            results.append({"subject": f.parent.name, "error": r["error"]})
            continue
        checks = [c for c in (r.get("checks") or []) if isinstance(c, dict)]
        # A finding is a WARN or a FAIL. NOT_RUN with cause `unmeasurable` is the contract's
        # outcome for a mark the picture does not draw and does not declare, so it asks for
        # nothing and is not counted here.
        findings = [c for c in checks if c.get("status") in ("WARN", "FAIL")]
        open_checks = [c for c in findings if not c.get("closed")]
        results.append({
            "subject": f.parent.name,
            "status": r.get("status"),
            # An evaluator closes its own finding where its rules let it (the Figure
            # Fidelity precision warning on an illustrative panel, FIG-S07 and FIG-S10).
            # The WARN stands so a reader sees the shortfall, but nothing is owed, so the
            # report says which non-PASS subjects are closed. Without this the counts read
            # the same as an open finding and a reader commissions work no agent may do.
            "closed": bool(r.get("status") not in (None, "PASS") and findings and not open_checks),
            "evaluated_at": r.get("evaluated_at"),
            "audit_type": r.get("audit_type"),
            "evaluator": (r.get("evaluator") or {}).get("name"),
            "evaluator_commit": (r.get("evaluator") or {}).get("commit"),
            "contract_version": (r.get("contract") or {}).get("version"),
        })
    counts, closed_counts = {}, {}
    for r in results:
        # A result the parser could not read and a result it read that records no status
        # are two different things, and one bucket for both sent an agent to look for a
        # fault in a file that was exactly as its rules asked: an empty `audit.yaml` is
        # valid YAML, so it parses to nothing and carries no status. The first is a
        # broken file and the second is a result still being written.
        k = "unreadable" if "error" in r else (r.get("status") or "no status recorded")
        counts[k] = counts.get(k, 0) + 1
        if r.get("closed"):
            closed_counts[k] = closed_counts.get(k, 0) + 1
    wrong_type = [r["subject"] for r in results if audit_type and r.get("audit_type") not in (None, audit_type)]
    return {
        "present": True,
        "index": (d / "index.md").exists(),
        "subjects": len(results),
        "status_counts": counts,
        "status_counts_closed": closed_counts,
        "last_evaluated": max((r.get("evaluated_at") or "" for r in results), default=None) or None,
        "evaluator_commits": sorted({r["evaluator_commit"] for r in results if r.get("evaluator_commit")}),
        "contract_versions": sorted({r["contract_version"] for r in results if r.get("contract_version")}),
        "wrong_audit_type": wrong_type,
        "results": results,
    }


def manifest_state(ws):
    out = {}
    for kind in ("artifacts", "figures"):
        images, records, shas = {}, {}, {}
        n = 0
        for m in sorted((Path(ws) / kind).glob("*/manifest.yaml")):
            n += 1
            img = ((read_yaml(m).get("generated_by") or {}).get("image") or {})
            label = f"{img.get('name', '?')} {img.get('version', '?')}"
            images[label] = images.get(label, 0) + 1
            # The software record, not the version, is what decides a result
            # (D-38), so keep what each manifest recorded as well as the version
            # it names: a version that differs with an equal record is not a
            # difference to report.
            records.setdefault(label, set()).add(img.get("software_sha256"))
            if kind == "figures":
                # A deck records the figures it drew by their manifest checksums, and the
                # state compares them rather than build times (D-188).
                shas[m.parent.name.split("_")[0]] = sha256_cached(m)
        out[kind] = {"manifests": n, "generated_in": images,
                     "software_records": {label: sorted(r or "" for r in rs)
                                          for label, rs in records.items()}}
        if kind == "figures":
            out[kind]["manifest_sha256"] = shas
    return out


def audit_view_state(mount, contract_version, resources):
    """The per-claim overall statuses from the contract's audit view (audit_contract.md,
    "The audit view"), taken from the pinned contract's tool, else repo/'s."""
    for base in (resources / "contracts" / "versions" / str(contract_version or ""), source_folder(resources / "contracts")):
        tool = base / "tools" / "audit_view.py"
        if tool.exists():
            break
    else:
        return {"available": False}
    try:
        out = subprocess.run([sys.executable, str(tool), str(mount), "--yaml"], capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired):
        return {"available": False}
    if out.returncode != 0:
        return {"available": False, "error": out.stderr.strip()[-200:]}
    view = yaml.safe_load(out.stdout) or {}
    counts = {}
    for row in view.get("claims") or []:
        counts[row["overall"]] = counts.get(row["overall"], 0) + 1
    stale = sorted({f"{r['subject']} ({t})" for r in view.get("subjects") or []
                    for t, st in (r.get("audits") or {}).items() if st == "STALE"})
    return {"available": True, "tool": str(tool), "claims_by_overall": counts, "stale_results": stale,
            "claims": [{"claim_id": r["claim_id"], "importance": r["importance"], "overall": r["overall"],
                        "audits": r.get("audits") or {}}
                       for r in view.get("claims") or []]}


def claims_state(ws):
    """workspace/claims/claims.yaml: how many claims, of which kind and status."""
    path = Path(ws) / "claims" / "claims.yaml"
    if not path.exists():
        return {"present": False}
    doc = read_yaml(path)
    claims = doc.get("claims") or []
    count = lambda key: {v: sum(1 for c in claims if c.get(key) == v) for v in sorted({c.get(key) for c in claims} - {None})}
    return {"present": True, "claims": len(claims), "sha256": sha256_cached(path),
            "by_kind": count("kind"),
            "by_status": count("status"), "by_importance": count("importance"),
            "ids": [c.get("claim_id") for c in claims],
            "stated_ids": [c.get("claim_id") for c in claims if c.get("status") == "stated"]}


def loki_copy_state(name, lock_path, resources):
    """What a Loki copy's lock pins; its auditors bind those versions (tools/locks.py)."""
    lock = read_yaml(lock_path)
    check_pin.project = name
    pins = {key: check_pin(key, lock_entry(lock, key), resources, False)
            for key in RESOURCES if key not in UNVERSIONED}
    return {"name": name, "lock": str(lock_path), "pins": pins}


def newest_version(versions):
    """The highest-numbered version among a resource's worktrees, or None.

    Nothing pins the contract (MQ95), so what a project is read by is whichever release
    is newest. Ordered by the numbers in each name, as tools/locks.py orders them.
    """
    named = [v for v in versions if v.startswith("v")]
    return max(named, key=lambda v: [int(n) for n in VERSION_NUMBERS.findall(v)], default=None)


def check_pin(key, pin, resources, do_checksums):
    """Compare one lock entry with the worktree (and .sif) it names."""
    if not pin:
        return {"pinned": False}
    version = str(pin.get("version", ""))
    versions = resources[key]["versions"]
    wt = versions.get(version)
    r = {"pinned": True, "version": version, "commit": pin.get("commit"), "worktree_present": wt is not None}
    if wt is not None:
        wt["pinned_by"].append(check_pin.project)
        r["commit_matches_worktree"] = (pin.get("commit") == wt.get("commit")) if pin.get("commit") else None
        if key == "image":
            built = wt.get("built", {}).get(pin.get("file", "agent_r.sif"))
            r["name"] = pin.get("name")
            r["file"] = pin.get("file")
            r["software_sha256"] = pin.get("software_sha256")
            r["built"] = built is not None
            if built and do_checksums:
                r["sha256_matches_built"] = built.get("sha256") == pin.get("sha256")
    return r


def subtree_dir(where, subtree):
    """Where the folder a component owns is, in this project's shape.

    A component names the folder it writes as the contract names it: an audit subtree
    (`audit/rationale`), the review's (`scientific_context`), or one an agent owns
    (`presentations`, `schedule`). The resolver answers for each.
    """
    name = subtree.split("/")[-1]
    if name in where["audits"]:
        return where["audits"][name]
    if name == "scientific_context":
        return where["review"]
    if name in where["owned"]:
        return where["owned"][name]
    return where["workspace"] / subtree


def project_state(project, components, resources, skills_repo, do_checksums, minutes, args_resources="/managed/agent_resources"):
    mount = Path(project["mount"])
    p = {"name": project["name"], "host": project.get("host"), "status": project.get("status"),
         "mount": str(mount), "mounted": mount.is_dir()}
    # A decision of the user's, not state: the audit rounds of this project are held
    # until the work they read is final (D-275). It is recorded in the project's own
    # registry, which is the one copy its manager's session can read, so it is read
    # from there and is unknown for a project this session does not mount.
    p["audits_held"] = (str((agent_registry.read(mount) or {}).get("audits", "")).strip()
                        == "when_final") if p["mounted"] else None
    if not p["mounted"]:
        return p
    lock = read_yaml(project_file(mount, "contract.lock.yaml"))
    check_pin.project = project["name"]
    p["lock"] = {key: check_pin(key, lock_entry(lock, key), resources, do_checksums)
                 for key in RESOURCES if key not in UNVERSIONED}
    p["lock"]["skills"] = {"selected": (lock.get("skills") or {}).get("selected", [])}
    # Nothing pins the contract (MQ95): the project reads whichever release is newest, so
    # the state records which one that is and that no lock holds the project to it.
    if not p["lock"]["contract"].get("pinned"):
        p["lock"]["contract"] = {"pinned": False, "reads_newest_release": True,
                                 "version": newest_version(resources["contract"]["versions"])}
    # Where this project keeps each thing, read from the project through the contract it
    # pins: a project with one folder per agent and one with a single workspace are both
    # resolved here, and nothing below names a path of either shape (tools/project_paths.py).
    where = project_paths.for_project(mount, args_resources)
    p["shape"] = where["shape"]
    ws = where["workspace"]
    agents = agent_registry.agents(mount)
    if agents:
        # The project is a folder of agent setups, so what every setup must hold is
        # asked of each agent's folder, and of the project only what a project holds:
        # its README, its ignore rules for every agent's runtime state, and the registry
        # that declares them. Each agent's sessions are in the tree's Claude homes, which
        # reach the state through the sessions list, not through the project.
        p["setup"] = setup_state(mount, skills_repo, no_inbox=True,
                                 files=LAYOUT_PROJECT_FILES,
                                 gitignore=LAYOUT_PROJECT_GITIGNORE)
        p["agents"] = {name: setup_state(mount / name, skills_repo,
                                         files=LAYOUT_AGENT_FILES, gitignore=[],
                                         spool_name=agent_registry.job_name(mount, name))
                       for name in sorted(agents)}
        p["session"] = None
    else:
        p["setup"] = setup_state(mount, skills_repo)
        p["agents"] = {}
        p["session"] = session_state(mount, minutes)
    p["workspace"] = manifest_state(ws)
    p["claims"] = claims_state(ws)
    p["audit_view"] = audit_view_state(mount, p["lock"]["contract"].get("version"), Path(args_resources))
    p["presentations"] = presentations_state(where["owned"]["presentations"])
    # audit/ is left out: the job system commits audit results minutes after the
    # evaluation, so a deck built in between looked stale. Each result's own
    # evaluated_at reaches reportable() through p["audits"] instead.
    inside = project_paths.inside(mount, ws) or "."
    p["results_changed_at"] = git(mount, "log", "-1", "--format=%cI", "--",
                                  f"{inside}/claims", f"{inside}/artifacts",
                                  f"{inside}/figures") or None
    # The lock's skill selection is the analysis agent's, so its links are the ones
    # compared with it: in the tree they are in that agent's folder, not the project's.
    links_from = (p["agents"].get(project_paths.ANALYSIS_AGENT) or {}) if agents else p["setup"]
    linked = set(links_from.get("skills", {}))
    selected = set(p["lock"]["skills"]["selected"])
    p["skills_linked_not_selected"] = sorted(linked - selected)
    p["skills_selected_not_linked"] = sorted(selected - linked)
    p["audits"] = {c["name"]: audit_subtree_state(subtree_dir(where, c["subtree"]),
                                                  c["subtree"], c.get("audit_type"), ws)
                   for c in components if c.get("subtree")}
    return p


# ---------------------------------------------------------------- components

def component_state(c, root, projects, skills_repo, minutes, layout_root=None):
    """What one component is and where it stands, from wherever its code lives now.

    A component that has moved into the one-folder-per-agent tree names its folder
    there (`tree:` in components.yaml), and that folder is what this reads: the code and
    type rules every project's agent of that type binds, in the tree's own repository,
    whose HEAD is the commit a result written in the tree records. The folder it had
    before is frozen, not gone, so its open channels and uncommitted work are reported
    beside it under `frozen` until the three-way merge brings them over (MQ26).

    A component that is one agent per project (`agent:` in components.yaml) has no setup
    of its own: its instances are the folders of that name inside the projects.
    """
    out = {"name": c["name"], "kind": c["kind"]}
    agent = c.get("agent")
    if agent:
        out["agent"] = agent
        out["instances"] = [
            {"project": pr["name"], "mounted": pr["mounted"],
             "exists": bool(((pr.get("agents") or {}).get(agent)
                             or (pr.get("setup") if not pr.get("agents") else {})
                             or {}).get("exists"))}
            for pr in projects]
    older = None
    if c.get("setup") and c["setup"] not in ("projects", "project_managers"):
        older = Path(c["setup"]) if c["setup"].startswith("/") else Path(root) / c["setup"]
    tree = Path(layout_root) / c["tree"] if layout_root and c.get("tree") else None
    code = tree if tree is not None and tree.is_dir() else older
    if code is not None:
        in_tree = code == tree
        out["in_tree"] = in_tree
        # A type folder in the tree holds channels only for an agent that serves no
        # project (Loki and Heimdall): every other agent's inbox and outbox are in its
        # own folder in the project it serves (the generic tier's GEN-C01), and are
        # reported there.
        no_inbox = c.get("no_inbox", False) or (in_tree and bool(c.get("agent")))
        # A type folder in the tree is expected to hold its README and its type rules; a
        # component whose tree folder is an agent's own working folder names what it holds
        # instead (`type_files` in components.yaml).
        s = setup_state(code, skills_repo, no_inbox,
                        files=(c.get("type_files") or LAYOUT_TYPE_FILES) if in_tree else None,
                        gitignore=[] if in_tree else None)
        out["setup"] = s
        out["exists"] = s["exists"] and not s.get("empty", True)
        # A component in the tree runs from a Claude home in the tree's machine folder,
        # which reaches the state through the sessions list, not through this folder.
        out["session"] = None if in_tree else (session_state(code, minutes) if out["exists"] else None)
        if in_tree and older is not None and older.is_dir():
            frozen = setup_state(older, skills_repo, c.get("no_inbox", False))
            out["frozen"] = {k: frozen.get(k) for k in
                             ("path", "exists", "git", "inbox_open", "outbox_open")}
    else:
        out["exists"] = any(i["exists"] for i in out.get("instances") or [])
    if c.get("subtree"):
        runs = {}
        for pr in projects:
            a = pr.get("audits", {}).get(c["name"])
            if not (a and a.get("present")):
                continue
            runs[pr["name"]] = {k: a.get(k) for k in ("subjects", "status_counts", "status_counts_closed",
                                                     "last_evaluated", "evaluator_commits",
                                                     "contract_versions")}
            head = (out.get("setup") or {}).get("git", {}).get("commit")
            # Results are current when HEAD is the commit they record, or when nothing
            # the results depend on (lib/, tools/) changed since: a rule-file or
            # settings commit does not make a result old.
            current = None
            if head and a["evaluator_commits"] and code is not None:
                current = a["evaluator_commits"] == [head] or all(
                    subprocess.run(["git", "-C", str(code), "diff", "--quiet", commit, "HEAD",
                                    "--", "lib", "tools"], capture_output=True).returncode == 0
                    for commit in a["evaluator_commits"] if len(commit) >= 7)
            runs[pr["name"]]["at_current_commit"] = current
        out["runs"] = runs
    return out


# ---------------------------------------------------------------- reportable

def instant(s):
    """One timestamp from a deck, an audit result or a commit, as a comparable moment.
    The writers differ: 'Z', '+0000' and '+00:00' all occur."""
    if not s:
        return None
    t = str(s).strip().replace("Z", "+00:00")
    if re.search(r"[+-]\d{4}$", t):
        t = t[:-2] + ":" + t[-2:]
    try:
        return dt.datetime.fromisoformat(t)
    except ValueError:
        return None


def deck_stale(deck, p, view, changed):
    """Why a reader's copy of this deck no longer says what the result says, or None.

    A deck records what it read: the audit view snapshot it took, `claims.yaml` by
    checksum, and each figure it drew by its manifest's checksum (the contract's
    presentation_provenance.md, "When a deck is current"). Those three are the test, not
    the build time: a re-audit that confirms every status a deck showed leaves the deck
    saying exactly what the audit system says, and comparing times instead rebuilt the CAR
    project's full deck 34 times in nine days, most of them after re-evaluations that
    changed nothing a reader sees (D-188). A deck that recorded none of the three is an
    older build, and falls back to the time rule that caught D-128."""
    shown = deck.get("shown") or {}
    recorded = deck.get("claims_sha256") or deck.get("figure_sha256") or shown
    if not recorded:
        built = instant(deck.get("built_at"))
        if changed and built and built < changed:
            return f"it was built before the analysis or its audits last changed ({changed.isoformat()}), and it records none of the inputs that would say otherwise"
        return None
    now = {r["claim_id"]: r for r in view.get("claims") or []}
    for cid in deck.get("claims") or []:
        was, is_ = shown.get(cid), now.get(cid)
        if not was or not is_:
            continue
        if was.get("overall") != is_.get("overall"):
            return f"{cid} read {was.get('overall')} on the slide and reads {is_.get('overall')} now"
        for audit, st in (was.get("audits") or {}).items():
            if (is_.get("audits") or {}).get(audit, st) != st:
                return f"{cid}'s {audit} status read {st} on the slide and reads {(is_.get('audits') or {}).get(audit)} now"
    claims_now = (p.get("claims") or {}).get("sha256")
    if deck.get("claims_sha256") and claims_now and deck["claims_sha256"] != claims_now:
        return "claims.yaml has changed since it was built"
    figs_now = (((p.get("workspace") or {}).get("figures") or {}).get("manifest_sha256")) or {}
    for fid, sha in (deck.get("figure_sha256") or {}).items():
        if fid in figs_now and figs_now[fid] != sha:
            return f"figure {fid} has been regenerated since it was built"
    return None


def reportable(p):
    """Whether the decks a reader opens say what the audited claims now say.

    Returns what is finished and what is not. The findings beside this report defects
    only, so an analysis that had brought every claim to PASS looked exactly like one
    still mid-pass, and its decks stood four days older than the result with nothing
    saying so (D-128)."""
    ready, f = [], []
    name = f"project {p['name']}"
    claims = p.get("claims") or {}
    view = p.get("audit_view") or {}
    pres = p.get("presentations") or {}
    if not (claims.get("present") and view.get("available") and pres.get("present")):
        return ready, f
    decks = pres.get("decks") or []
    overall = view.get("claims_by_overall") or {}
    unsettled = {k: n for k, n in overall.items() if k not in ("PASS", "ACCEPTED")}
    changed = instant(p.get("results_changed_at")) or instant((p.get("setup") or {}).get("git", {}).get("committed_at"))
    changed = max([x for x in [changed] + [instant(a.get("last_evaluated"))
                                           for a in (p.get("audits") or {}).values()
                                           if isinstance(a, dict)] if x], default=None)
    stale = [d for d in decks if deck_stale(d, p, view, changed)]
    carried = {c for d in decks for c in (d.get("claims") or []) + (d.get("reworded") or [])}
    # a claim the user has ruled out of every deck is accounted for: the reason is in
    # decks.json and the IDs reach deck.yaml, so it is not a claim awaiting a ruling.
    ruled = carried | {c for d in decks for c in d.get("omitted") or []}
    unlisted = [c for c in claims.get("stated_ids") or [] if c not in ruled]
    for d in stale:
        f.append(f"{name}: deck {d['name']}, built {d['built_at']}, no longer says what the result says: "
                 + deck_stale(d, p, view, changed))
    if unlisted and decks:
        # the claim lists are the user's (decks.json), so an unlisted claim may be one
        # they left out on purpose. It is theirs to rule on, not a defect, and it does
        # not stop the decks being current with the claims they do carry.
        f.append(f"{name}: {len(unlisted)} stated claim(s) no deck's claim list accounts for, "
                 f"for the user to rule on: {', '.join(unlisted)}")
    if unsettled or not decks or stale or (view.get("stale_results") or []):
        return ready, f
    ready.append(f"{name}: {claims['claims']} claim(s) "
                 + ", ".join(f"{k} {n}" for k, n in sorted(overall.items()))
                 + f"; {len(decks)} deck(s) built after the last change, carrying {len(carried)} of them"
                 + (f" ({len(unlisted)} for the user to rule on)" if unlisted else "")
                 + ". The analysis is reportable.")
    return ready, f


# ---------------------------------------------------------------- findings

def same_software(manifests, label, lock_image):
    """Whether every manifest generated in `label` recorded the software layer the
    lock now pins. A rebuilt image with the same packages has the same record and
    the same checksum, and D-38 makes that record, not the version, the
    reproducibility identity: an equal record is recorded, not a finding. A
    manifest that recorded no checksum cannot be shown equal, so it stays one."""
    pinned = lock_image.get("software_sha256")
    recorded = (manifests.get("software_records") or {}).get(label) or []
    return bool(pinned) and bool(recorded) and all(r == pinned for r in recorded)


def findings(state, archived_layout=None):
    """Inconsistencies a reader would otherwise have to find by comparing sections.

    `archived_layout` is where the layout that ran before the tree now sits, from
    docs/projects.yaml; given one, nothing inside it is reported as work owed."""
    f = []
    res = state["resources"]
    for key, r in res.items():
        if not r["mounted"]:
            f.append(f"{key}: {r['path']} is not mounted")
            continue
        if r.get("unreleased"):
            f.append(f"{key}: {len(r['unreleased'])} item(s) held for the next release, "
                     f"in repo/CHANGELOG.md under Unreleased: {'; '.join(r['unreleased'])}")
        if key in UNVERSIONED:
            if r["versions"]:
                f.append(f"{key}: is not versioned, but versions/ still holds {', '.join(r['versions'])}")
            continue
        newest = max(r["versions"], key=version_key, default=None)
        if newest and r.get("source_differs"):
            d = r["source_differs"]
            f.append(f"{key}: {len(d)} file(s) in the source folder that release {newest} does not carry: "
                     + ", ".join(d[:5]) + (f", and {len(d) - 5} more" if len(d) > 5 else ""))
        for v, wt in r["versions"].items():
            if wt.get("VERSION") and f"v{wt['VERSION']}" != v:
                f.append(f"{key} {v}: VERSION file says {wt['VERSION']}")
            if wt.get("uncommitted_changes"):
                f.append(f"{key} {v}: {wt['uncommitted_changes']} uncommitted change(s) in a versioned worktree")
            if key == "image" and not wt.get("built"):
                f.append(f"image {v}: no .sif built")
    for c in state.get("loki_copies", []):
        for key, pin in c["pins"].items():
            if pin.get("pinned") and not pin.get("worktree_present"):
                f.append(f"{c['name']}: pins {key} {pin['version']} but no such worktree; its auditors cannot start")
    for p in state["projects"]:
        if not p["mounted"]:
            f.append(f"project {p['name']}: not mounted; nothing under versions/ is removable")
            continue
        for key, pin in p["lock"].items():
            if key in UNVERSIONED:
                continue
            if not pin.get("pinned"):
                # A project pins only the shared software it calls, and no project pins a
                # contract: every one reads the newest release (MQ95), which is reported
                # beside the project rather than as something missing.
                if not key.startswith("software/") and not pin.get("reads_newest_release"):
                    f.append(f"project {p['name']}: lock pins no {key}")
            elif not pin.get("worktree_present"):
                f.append(f"project {p['name']}: pins {key} {pin['version']} but no such worktree")
            elif pin.get("commit_matches_worktree") is False:
                f.append(f"project {p['name']}: {key} {pin['version']} commit in the lock differs from the worktree")
            elif key == "image" and pin.get("built") is False:
                f.append(f"project {p['name']}: pinned image {pin['version']}/{pin.get('file')} is not built")
            elif pin.get("sha256_matches_built") is False:
                f.append(f"project {p['name']}: pinned image sha256 differs from the built file")
        for k in ("skills_linked_not_selected", "skills_selected_not_linked"):
            if p.get(k):
                f.append(f"project {p['name']}: {k.replace('_', ' ')}: {', '.join(p[k])}")
        img = p["lock"]["image"]
        want = f"{img.get('name')} {str(img.get('version', '')).lstrip('v')}" if img.get("pinned") else None
        for kind, m in p["workspace"].items():
            for label, n in m["generated_in"].items():
                if not want or label == want or same_software(m, label, img):
                    continue
                f.append(f"project {p['name']}: {n} {kind} manifest(s) record image '{label}', lock pins '{want}'")
        for name, a in p["audits"].items():
            if a.get("present") and a["subjects"]:
                # A result evaluated at an older contract version is not reported here.
                # Nothing pins a contract (MQ95), and such a result is by itself no reason
                # to rerun the audit (META-V09): a rerun needs a change in the analysis, or
                # a contract change that alters whether a claim is right, which the audit
                # view decides. Each audit's own versions stay in the table below.
                if a["wrong_audit_type"]:
                    f.append(f"project {p['name']}: {name} results with the wrong audit_type: {', '.join(a['wrong_audit_type'])}")
                # The review's assessments, which no audit column holds and stale_audits.py
                # therefore cannot see.
                if a.get("statements_moved"):
                    f.append(f"project {p['name']}: {name} assessed {len(a['statements_moved'])} claim(s) "
                             f"whose statement has changed since: {', '.join(a['statements_moved'])}")
                if a.get("claims_gone"):
                    f.append(f"project {p['name']}: {name} assessed {len(a['claims_gone'])} claim(s) "
                             f"the claims file no longer states: {', '.join(a['claims_gone'])}")
        stale_results = (p.get("audit_view") or {}).get("stale_results") or []
        if stale_results and p.get("audits_held"):
            # Naming every row would read as work owed, and this round is held
            # on purpose until the analysis is final (D-275).
            f.append(f"project {p['name']}: {len(stale_results)} audit result(s) would be STALE; "
                     "the audit round is held until the analysis is final, by the user's "
                     "decision of 2026-10-17 (D-275), so none of it is work owed now")
        elif stale_results:
            f.append(f"project {p['name']}: {len(stale_results)} audit result(s) STALE, subject regenerated after the audit: "
                     + ", ".join(stale_results))
        f.extend(reportable(p)[1])
        f.extend(setup_findings(f"project {p['name']}", p["setup"]))
        for agent, s in sorted((p.get("agents") or {}).items()):
            f.extend(setup_findings(f"project {p['name']}, its {agent} agent", s))
    for c in state["components"]:
        if "setup" in c and c["exists"]:
            f.extend(setup_findings(c["name"], c["setup"]))
            fr = c.get("frozen") or {}
            # Once that layout is archived (docs/projects.yaml names where), a pre-move
            # folder is a frozen copy nothing writes: an item left open in it was
            # answered in the tree, and its uncommitted files were last written before
            # the move. Reporting either reads as work owed, twenty times over.
            if not archived_layout:
                for kind in ("inbox", "outbox"):
                    if fr.get(f"{kind}_open"):
                        f.append(f"{c['name']}: {len(fr[f'{kind}_open'])} open {kind} item(s) in "
                                 f"{fr['path']}, the folder it had before it moved into the tree")
                if (fr.get("git") or {}).get("uncommitted_changes"):
                    f.append(f"{c['name']}: {fr['git']['uncommitted_changes']} uncommitted change(s) in "
                             f"{fr['path']}, the folder it had before it moved into the tree")
            for pr, run in c.get("runs", {}).items():
                if run["at_current_commit"] is False:
                    f.append(f"{c['name']}: results in {pr} come from commit(s) {', '.join(x[:7] for x in run['evaluator_commits'])}, not HEAD")
    for s in state["sessions"]:
        if s["live"]:
            f.append(f"LIVE session in {s['setup']} ({s['minutes_ago']} min ago): do not remove or replace what it binds")
    return f


def setup_findings(label, s):
    f = []
    if not s.get("exists") or s.get("empty"):
        return f
    for name, present in s.get("files", {}).items():
        if not present:
            f.append(f"{label}: missing {name}")
    if s.get("gitignore_missing"):
        f.append(f"{label}: .gitignore lacks {', '.join(s['gitignore_missing'])}")
    for name in s.get("skill_imports", {}).get("broken", []):
        f.append(f"{label}: CLAUDE.md imports @.claude/skills/{name}/SKILL.md, which does not resolve")
    imports = s.get("skill_imports", {})
    if s.get("rule_file") and not imports.get("style_skill_reached"):
        if imports.get("rule_tiers"):
            f.append(f"{label}: its rule tiers require the {STYLE_SKILL} skill and it is "
                     f"not linked in .claude/skills/")
        else:
            f.append(f"{label}: CLAUDE.md does not import the {STYLE_SKILL} skill")
    for name, link in s.get("skills", {}).items():
        if link.get("link") and not link.get("resolves"):
            f.append(f"{label}: skill link {name} -> {link['target']} does not resolve")
    if s.get("prompt_suggestions_on"):
        f.append(f"{label}: prompt suggestions not turned off in "
                 f"{', '.join(s['prompt_suggestions_on'])}")
    if s.get("rule_file") and not s.get("session_start_hook", {}).get("present"):
        f.append(f"{label}: no SessionStart hook")
    if s.get("inbox_present") is False or s.get("outbox_present") is False:
        f.append(f"{label}: inbox/done/ or outbox/resolved/ missing")
    if s.get("git", {}).get("uncommitted_changes"):
        f.append(f"{label}: {s['git']['uncommitted_changes']} uncommitted change(s)")
    if s.get("inbox_open"):
        f.append(f"{label}: {len(s['inbox_open'])} open inbox item(s)")
    if s.get("outbox_open"):
        f.append(f"{label}: {len(s['outbox_open'])} open outbox item(s)")
    if s.get("guard_warnings"):
        f.append(f"{label}: guard warnings at its start of {s.get('guard_warnings_at') or '?'}: {'; '.join(s['guard_warnings'])}")
    j = s.get("jobs") or {}
    if j.get("present"):
        if j.get("registered") is False:
            f.append(f"{label}: has a request folder but is not in the job system's released site.yaml; its requests wait until it is added and released")
        queued = sum(n for k, n in j.get("by_state", {}).items() if k in ("QUEUED", "PENDING", "RUNNING"))
        if queued and (j.get("heartbeat_age_s") is None or j["heartbeat_age_s"] > 300):
            f.append(f"{label}: {queued} job(s) waiting and broker.py last looked "
                     + ("never" if j.get("heartbeat_age_s") is None else f"{j['heartbeat_age_s'] // 60} min ago"))
        if j.get("failed_last_day"):
            causes = sorted(j.get("failed_by_cause", {}).items(), key=lambda kv: -kv[1]["count"])
            described = "; ".join(f"{c['count']} ({c['first']}..{c['last']}) {k}" if c["count"] > 1 else f"{c['first']} {k}"
                                  for k, c in causes[:4])
            f.append(f"{label}: {len(j['failed_last_day'])} job(s) failed in the last day, {len(causes)} cause(s): {described}")
    return f


# ---------------------------------------------------------------- rendering

def short(c):
    return (c or "")[:7]


def render_md(state):
    L = []
    w = L.append
    w("# System state")
    w("")
    w(f"Generated {state['generated_at']} by `tools/system_state.py`"
      f"{' with checksums' if state['checksums'] else ' without checksums'}. Do not edit; regenerate.")
    w("`docs/agent_registry.md` describes what each component is for; this file says what exists.")
    w("")
    w("## Reportable")
    w("")
    if state.get("ready"):
        for x in state["ready"]:
            w(f"- {x}")
    else:
        w("- no project has every claim settled with its decks built after the last change")
    w("")
    w("## Findings")
    w("")
    if state["findings"]:
        for x in state["findings"]:
            w(f"- {x}")
    else:
        w("- none")
    w("")
    w("## Shared resources")
    w("")
    w("| Resource | source commit | versions/ | pinned by | built |")
    w("|---|---|---|---|---|")
    for key, r in state["resources"].items():
        if not r["mounted"]:
            w(f"| {key} | not mounted | | | |")
            continue
        rp = r["repo"] or {}
        head = (f"{rp['describe']} ({short(rp.get('commit'))})" if rp.get("describe")
                else short(rp.get("commit")) if rp.get("repository") else "no repo/")
        if key in UNVERSIONED and not r["versions"]:
            w(f"| {key} | {head} | {UNVERSIONED[key]} | | |")
            continue
        for v, wt in r["versions"].items() or {"(none)": {}}.items():
            pinned = ", ".join(wt.get("pinned_by", [])) or "no project"
            built = ", ".join(f"{n} ({b['size_bytes'] / 1e9:.2f} GB, {b['built_at'][:10]})"
                              for n, b in wt.get("built", {}).items()) or ("none" if key == "image" else "")
            w(f"| {key} | {head} | {v} ({short(wt.get('commit'))}) | {pinned} | {built} |")
    w("")
    w("## Projects")
    w("")
    for p in state["projects"]:
        w(f"### {p['name']} ({p['status']})")
        w("")
        if not p["mounted"]:
            w(f"Not mounted at `{p['mount']}`. Its pins are unknown; nothing under `versions/` is removable.")
            w("")
            continue
        lk = p["lock"]
        contract = (f"contract {lk['contract'].get('version')}"
                    + (" (the newest release; no lock pins one)"
                       if lk["contract"].get("reads_newest_release") else ""))
        w(f"- Lock: {contract}, skills "
          f"({', '.join(lk['skills']['selected'])}), image {lk['image'].get('name')} {lk['image'].get('version')}"
          f"{' built' if lk['image'].get('built') else ' NOT built'}"
          + (", checksum matches" if lk['image'].get('sha256_matches_built') else "") + ".")
        g = p["setup"]["git"]
        w(f"- Repository: {short(g.get('commit'))} \"{g.get('subject')}\" ({g.get('committed_at', '')[:10]}), "
          f"{g.get('uncommitted_changes')} uncommitted change(s).")
        for kind, m in p["workspace"].items():
            gen = ", ".join(f"{n} in {label}"
                            + (" (the software layer the lock pins)"
                               if label != f"{lk['image'].get('name')} "
                                           f"{str(lk['image'].get('version', '')).lstrip('v')}"
                               and same_software(m, label, lk["image"]) else "")
                            for label, n in m["generated_in"].items()) or "none"
            w(f"- {kind}: {m['manifests']} manifest(s); generated in: {gen}.")
        c = p["claims"]
        w("- Claims: none declared." if not c["present"] else
          f"- Claims: {c['claims']} ({', '.join(f'{k} {v}' for k, v in c['by_kind'].items())}; "
          f"{', '.join(f'{k} {v}' for k, v in c['by_status'].items())}).")
        v = p.get("audit_view") or {}
        if v.get("available"):
            w("- Audit view, claims by overall status: " + ", ".join(f"{k} {n}" for k, n in sorted(v["claims_by_overall"].items())) + ".")
        w(f"- Session: {session_line(p['session'])}")
        w(f"- Inbox open: {len(p['setup']['inbox_open'])}; outbox open: {len(p['setup']['outbox_open'])}.")
        w("")
        w("| Audit subtree | Subjects | Statuses | Last evaluated | Evaluator commit | Contract |")
        w("|---|---|---|---|---|---|")
        for name, a in p["audits"].items():
            if not a.get("present"):
                w(f"| {name} | not present | | | | |")
            elif a.get("unreadable"):
                w(f"| {name} | unreadable | {a['unreadable']} | | | |")
            elif not a["subjects"]:
                w(f"| {name} | 0 | | | | |")
            else:
                counts = status_counts_line(a)
                w(f"| {name} | {a['subjects']} | {counts} | {a['last_evaluated']} | "
                  f"{', '.join(short(x) for x in a['evaluator_commits'])} | {', '.join(a['contract_versions'])} |")
        w("")
    w("## Components")
    w("")
    w("| Component | Kind | Exists | Setup | Repository | Session | Runs |")
    w("|---|---|---|---|---|---|---|")
    for c in state["components"]:
        if "instances" in c:
            inst = ", ".join(f"{i['project']} ({'exists' if i['exists'] else 'missing'})" for i in c["instances"])
            w(f"| {c['name']} | {c['kind']} | {'yes' if c['exists'] else 'no'} | one per project: {inst} | see project | see project | |")
            continue
        s = c["setup"]
        if not c["exists"]:
            where = "not mounted" if not s["exists"] else "empty mount"
            w(f"| {c['name']} | {c['kind']} | no | {where}: `{s['path']}` | | | |")
            continue
        g = s["git"]
        repo = f"{short(g.get('commit'))} ({g.get('committed_at', '')[:10]}), {g.get('uncommitted_changes')} uncommitted" if g.get("repository") else "no Git"
        runs = "; ".join(
            f"{pr}: {r['subjects']} subjects, " + status_counts_line(r)
            + f", contract {', '.join(r['contract_versions'])}"
            + ("" if r["at_current_commit"] else f", at commit {', '.join(short(x) for x in r['evaluator_commits'])} not HEAD")
            for pr, r in c.get("runs", {}).items()) or ("none" if c.get("runs") is not None else "")
        w(f"| {c['name']} | {c['kind']} | yes | `{s['path']}` | {repo} | {session_line(c['session'])} | {runs} |")
    w("")
    w("## Setup checklist")
    w("")
    w("| Setup | files | .gitignore | skill imports | skills | hook | inbox/outbox | guard warnings |")
    w("|---|---|---|---|---|---|---|---|")
    rows = [(p["name"], p["setup"]) for p in state["projects"] if p["mounted"]]
    # Each agent's folder in a project that holds one per agent: it is a setup of its
    # own, with its own rule file, channels, skill links and request folder.
    rows += [(f"{p['name']}, its {agent} agent", s)
             for p in state["projects"] if p["mounted"]
             for agent, s in sorted((p.get("agents") or {}).items()) if s.get("exists")]
    rows += [(c["name"], c["setup"]) for c in state["components"] if c.get("exists") and "setup" in c]
    for name, s in rows:
        files = ", ".join(k for k, v in s["files"].items() if not v) or "all present"
        ign = ", ".join(s["gitignore_missing"]) or "complete"
        si = s["skill_imports"]
        ws = ", ".join(si.get("imports") or ["none"]) + ("" if not si.get("broken") else " (BROKEN: " + ", ".join(si["broken"]) + ")")
        skills = ", ".join(f"{k}{'' if v.get('resolves', v.get('present')) else ' (BROKEN)'}" for k, v in s["skills"].items()) or "none"
        h = s["session_start_hook"]
        hook = "inbox" if h["reads_inbox"] else ("outbox list" if h["lists_outboxes"] else ("other" if h["present"] else "NONE"))
        io = ("none by design" if s["inbox_present"] is None else
              f"{'yes' if s['inbox_present'] and s['outbox_present'] else 'NO'} ({len(s['inbox_open'])}/{len(s['outbox_open'])} open)")
        gw = "; ".join(s["guard_warnings"]) or "none recorded"
        w(f"| {name} | {files} | {ign} | {ws} | {skills} | {hook} | {io} | {gw} |")
    w("")
    w("## Batch jobs")
    w("")
    jb = state.get("jobs_broker") or {}
    if jb.get("mounted"):
        w(f"Job system at `{jb['path']}`: source {jb['git'].get('describe') or short(jb['git'].get('commit'))}, "
          f"{jb['git'].get('uncommitted_changes', 0)} uncommitted; running release {jb.get('released') or 'none (not yet split into repo/ and versions/)'}; "
          f"request folders: {', '.join(jb.get('spools') or []) or 'none'}.")
    else:
        w(f"Job system not mounted at `{jb.get('path', '?')}`.")
    w("")
    w("| Setup | request folder | in the released registry | host program last looked | settings file | jobs by state |")
    w("|---|---|---|---|---|---|")
    for name, s in rows:
        j = s.get("jobs") or {}
        if not j.get("present"):
            w(f"| {name} | none | | | | |")
            continue
        launch = {True: "yes", False: "NO", None: "no release mounted"}[j.get("registered")]
        hb = "none" if j.get("heartbeat_age_s") is None else f"{j['heartbeat_age_s']} s ago"
        by = ", ".join(f"{k} {n}" for k, n in sorted(j["by_state"].items())) or "no jobs"
        w(f"| {name} | `{j['path']}` | {launch} | {hb} | {'yes' if j.get('settings') else 'no'} | {by} |")
    w("")
    return "\n".join(L) + "\n"


def session_line(s):
    if not s:
        return "no session recorded"
    return f"{'LIVE' if s['live'] else 'ended'}, last activity {s['last_activity']} ({s['minutes_ago']} min ago)"


# ---------------------------------------------------------------- main

def build(args):
    projects_cfg = read_yaml(DOCS / "projects.yaml")["projects"]
    components_cfg = read_yaml(DOCS / "components.yaml")["components"]
    tree_root = (read_yaml(DOCS / "components.yaml").get("layout_roots") or [None])[0]
    resources = resource_state(args.resources, args.checksums, tree_root)
    global JOBS_AGENTS, JOBS_REPO
    JOBS_REPO = jobs_repo = Path(args.resources) / "jobs"
    # The source is repo/ and the running code a release under versions/ (D-103); before
    # that split the folder itself was the repository.
    source = jobs_repo / "repo" if (jobs_repo / "repo").is_dir() else jobs_repo
    current = jobs_repo / "versions" / "current"
    site = read_yaml(current / "site.yaml") if current.exists() else None
    JOBS_AGENTS = released_agent_names(current)
    if JOBS_AGENTS is None:
        JOBS_AGENTS = set((site or {}).get("agents") or {}) if site is not None else None
    spools = sorted(d.name for d in (jobs_repo / "spool").glob("*/") if d.is_dir()) if jobs_repo.is_dir() else []
    jobs_broker = {"path": str(jobs_repo), "mounted": jobs_repo.is_dir(),
                   "git": git_state(source) if source.is_dir() else {},
                   "released": current.resolve().name if current.exists() else None,
                   "spools": spools}
    skills_repo = Path(args.resources) / "skills" / "repo"
    projects = [project_state(p, components_cfg, resources, skills_repo, args.checksums, args.minutes, args.resources) for p in projects_cfg]
    runs = [Path(r) / "adversarial_runs" for r in
            (read_yaml(DOCS / "components.yaml").get("layout_roots") or [])]
    loki_copies = [loki_copy_state(name, lock, resources)
                   for name, lock in loki_copy_locks(LOKI_COPIES, *runs)]
    layout_root = (read_yaml(DOCS / "components.yaml").get("layout_roots") or [None])[0]
    components = [component_state(c, args.root, projects, skills_repo, args.minutes, layout_root)
                  for c in components_cfg]
    sessions = []
    for setup in live_sessions.find_setups(Path(args.root)) + [HERE.parent]:
        s = session_state(setup, args.minutes)
        if s:
            sessions.append({"setup": str(setup), **s})
    # The newest contract release is what every project reads, so it is never removable
    # even though no lock names it (MQ95, META-V01).
    newest_contract = newest_version(resources["contract"]["versions"])
    if newest_contract and any(p.get("mounted") for p in projects):
        resources["contract"]["versions"][newest_contract]["pinned_by"].append(
            "every project (the newest release, which no lock pins)")
    state = {
        "generated_at": iso(time.time()),
        "checksums": args.checksums,
        "resources": resources,
        "projects": projects,
        "loki_copies": loki_copies,
        "components": components,
        "sessions": sessions,
        "jobs_broker": jobs_broker,
    }
    state["findings"] = findings(
        state, read_yaml(DOCS / "projects.yaml").get("frozen_layout_archive"))
    state["ready"] = [line for p in state["projects"] if p.get("mounted")
                      for line in reportable(p)[0]]
    return state


def blind_to(old, new):
    """Names the committed state knows more about than this session can see: a project
    that was mounted when the file was written and is not bound now, a component whose
    setup was there and is not. A project nothing ever saw stays absent in both and does
    not count, so a component that genuinely does not exist yet blocks nothing."""
    lost = []
    for key, flag in (("projects", "mounted"), ("components", "exists")):
        was = {e["name"]: e for e in (old.get(key) or [])}
        for e in new.get(key) or []:
            if was.get(e["name"], {}).get(flag) and not e.get(flag):
                lost.append(e["name"])
    return lost


def folder_key(path):
    """(device, inode) for a folder, or None when there is no reading it. Two names for
    one folder, such as a bind mount and the host path under it, give the same key, and
    two different folders never do."""
    try:
        s = Path(path).stat()
    except (OSError, TypeError):
        return None
    return (s.st_dev, s.st_ino)


PROJECT_COMMIT_FIELDS = ("commit", "describe", "committed_at", "subject")


def without_job_states(value):
    """A copy of the state with every job count taken out, at whatever depth a request
    folder's row sits: `by_state` and the failures counted over the last day."""
    if isinstance(value, dict):
        return {k: without_job_states(v) for k, v in value.items()
                if k not in ("by_state", "failed_last_day", "failed_by_cause")}
    if isinstance(value, list):
        return [without_job_states(v) for v in value]
    return value


def stable(state):
    """The state without what changes on its own while agents work: the timestamp,
    session activity, uncommitted-change counts, a project's own commit, job counts,
    and the findings derived from them."""
    st = dict(state)
    st.pop("generated_at", None)
    st.pop("sessions", None)
    st["projects"] = [{k: v for k, v in p.items() if k != "session"} for p in st.get("projects", [])]
    st["components"] = [{k: v for k, v in c.items() if k != "session"} for c in st.get("components", [])]
    # This file is committed in the Meta-Agent's own repository, so that repository's
    # own commit changes with every commit that records the state, and comparing it made
    # --check report the state out of date a second after it was written. The state names
    # a component by its host path, which is this session's /workspace under another
    # name, so the match is on the folder itself rather than on the spelling of its path
    # (2026-10-31).
    own = folder_key(HERE.parent)
    for c in st["components"]:
        if own and folder_key(c.get("setup", {}).get("path")) == own:
            c["setup"] = {k: v for k, v in c["setup"].items() if k != "git"}
    st["findings"] = [f for f in st.get("findings", [])
                      if not f.startswith("LIVE session") and "uncommitted change" not in f
                      and "job(s) waiting" not in f and "job(s) failed" not in f]
    # A project's own commit moves whenever one of its agents is at work, and what a
    # commit there can change that this state reads (its lock, its agents, its claims)
    # is compared in its own field, so the commit itself made --check report the state
    # out of date within minutes of writing it. A job's state changes with the queue in
    # the same way. A component's commit stays compared: it is a change to a definition.
    for p in st["projects"]:
        git_row = (p.get("setup") or {}).get("git")
        if git_row:
            p["setup"] = {**p["setup"], "git": {k: v for k, v in git_row.items()
                                                if k not in PROJECT_COMMIT_FIELDS}}
    text = yaml.safe_dump(without_job_states(st), sort_keys=True)
    # An agent at work changes its own uncommitted count with every edit, and a
    # live session's age changes with the clock: `minutes_ago` made --check
    # report the committed state stale every time any session was live, which is
    # most of the day, so the one signal that says "regenerate" said it always
    # (2026-10-16).
    churn = ("uncommitted_changes:", "heartbeat_age_s:", "minutes_ago:")
    return "\n".join(l for l in text.splitlines()
                     if not any(k in l for k in churn))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default="/managed")
    ap.add_argument("--resources", default="/managed/agent_resources")
    ap.add_argument("--minutes", type=float, default=30, help="a session active within this window is live")
    ap.add_argument("--checksums", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out", default=str(DOCS / "system_state"))
    args = ap.parse_args()
    if args.check and mac_without_config():
        print("Generated state could not be checked. This Mac session cannot read system/config.yaml.")
        return 0
    out_yaml = Path(args.out + ".yaml")
    out_md = Path(args.out + ".md")
    old = read_yaml(out_yaml)
    if args.check:
        args.checksums = args.checksums or bool(old.get("checksums"))  # compare like with like
    state = build(args)
    text = yaml.safe_dump(state, sort_keys=False, allow_unicode=True, width=120)
    lost = blind_to(old, state)
    names = ", ".join(lost)
    it = "it" if len(lost) == 1 else "them"
    if args.check:
        if lost:
            print(f"{out_yaml} cannot be checked from this session: it describes "
                  f"{names}, which this session does not have bound")
            return 0
        if stable(old) != stable(state):
            print(f"{out_yaml} is out of date; run tools/system_state.py")
            return 1
        print(f"{out_yaml} matches the current state")
        return 0
    if lost:
        print(f"nothing written: {out_yaml} describes {names}, which this session does "
              f"not have bound, and writing would replace what is known about {it} with "
              "'not mounted'. Regenerate from a session that binds every project and "
              "component (the 'all' variant of the run command).")
        return 1
    out_yaml.write_text(text)
    out_md.write_text(render_md(state))
    print(f"wrote {out_yaml} and {out_md}; {len(state['findings'])} finding(s):")
    for x in state["findings"]:
        print(f"  - {x}")
    for x in state.get("ready", []):
        print(f"  REPORTABLE: {x}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
