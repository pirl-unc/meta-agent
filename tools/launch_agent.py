#!/usr/bin/env python3
"""Start one agent of one project in agent_work, from that project's agent_registry.yaml.

    python3 launch_agent.py <project> <agent> --print-binds      # list the folders, start nothing
    python3 launch_agent.py <project> <agent> --print-binds --primary   # the primary's, whatever slot is free
    python3 launch_agent.py <project> <agent> --dry-run          # print the full start command, start nothing
    python3 launch_agent.py <project> <agent> [claude arguments...]   # start the session
    python3 launch_agent.py <project> <agent> --run <run id> ...     # the same, against an adversarial run
    python3 launch_agent.py <agent> [...]                        # an agent with no project: meta, resource_audit

The project's agent_registry.yaml is the one place an agent's folders are written
(MQ15 in meta/QUESTIONS.yaml). This reads the agent's entry and fills in the names
the registry uses for host paths ({root}, {project}, {data} and the rest) from this
machine's system/config.yaml and the project's contract.lock.yaml. A bind marked
`jobs: true` is left out while the registry says `job_system: false`.

Two agents work on the whole system rather than on an analysis: this agent, which
maintains the system, and the Resource Audit, which measures what every agent's work
costs. Each is named on its own, with no project, and its entry in
meta/agent_registry.yaml says `needs_project: false` and names the image and version to
run, since there is no project lock to pin one. A bind of theirs that used a project's
names would stop the start, because nothing fills them.

Loki and Heimdall belong to no project either: their entries are in meta/agent_registry.yaml,
and each is started for a project whose registry says auditors_tested: true, with that
project's names filled in. `--run <run id>` points an agent at a run in
adversarial_runs/ instead of the project: {project} becomes the run's copy, {homes} the
run's homes/ (a fresh Claude home per agent, given this machine's login and handing a
refreshed login back when the session ends), the request-folder binds are left out, and
the reproducibility clone is the run's rerun/. Heimdall needs a run; an auditor started
with one writes only into the run.

It serves only the tree it sits in (agent_work/analyses/<project>). The old layout's
launchers are separate and this never reads or writes them.

A start does what shared_resources/analysis/run.sh does for the analysis agent, for any
agent: it refuses an image whose guard predates the per-agent working tree (images
0.1.16), refuses a start while another Slurm job of the same name is running, refuses to run outside a
Slurm allocation, refuses a project whose kept image recipe does not match the release
its lock names (check_image_recipe.py), makes the writable folders and the sentinel the
image's guard needs in each, copies the lock so a repin mid-session changes nothing, and
runs the image under Apptainer with exactly the registry's binds. Docker, which the user's Mac will use
(MQ8), is not built.

Nothing pins the contract (MQ95), so {contract} is filled with the newest release in
the domain's shared resources rather than with the version a lock names.

Exit codes: 0 printed or started; 2 not inside an allocation; 64 usage; 66 a file or
entry is missing, or a project's image recipe and its locked image disagree; 69 the
image cannot run this layout; 70 a session of this agent is already running (a running
job of the allocation's name).
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time
import tempfile

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_image_recipe  # noqa: E402
import clone_setup  # noqa: E402
import clones  # noqa: E402
import locks  # noqa: E402
from project_files import project_file, project_files_version, _git  # noqa: E402

# agent_work/, from meta/tools/. AGENT_WORK_TREE points the test at a fixture.
TREE = pathlib.Path(os.environ.get("AGENT_WORK_TREE") or pathlib.Path(__file__).resolve().parents[2])
SENTINEL = ".allow_agent_work"


def fail(code, msg):
    sys.stderr.write(f"launch_agent: {msg}\n")
    sys.exit(code)


def dotted(node, key):
    for k in key.split("."):
        node = node.get(k) if isinstance(node, dict) else None
        if node is None:
            return None
    return node


def names_for(config, project_key, lock, lock_copy, run=None, domain=None):
    """The values of the names the registry writes host paths with.

    With no project, which is how the Meta-Agent and the Resource Audit are started,
    every name that needs one is left out: a bind of theirs that used {project}, {data}
    or {lock_copy} would stop the start with "nothing on this machine fills" it, which is
    the check that keeps such an agent's binds free of a project it does not have.
    """
    root = config.get("root") or fail(66, "system/config.yaml names no root")
    project = f"{root}/analyses/{project_key}" if project_key else None
    runs = f"{root}/adversarial_runs"
    if run:
        project = f"{runs}/{run}/project"
    names = {
        "runs": runs,
        "run": f"{runs}/{run}" if run else None,
        "run_id": run,
        "root": root,
        "project": project,
        # The two definition repositories a bind may name: meta/agent_def, which holds the
        # agent types every domain uses, and the domain's own, which refines them and holds
        # the domain's workers and auditors (MQ76, MQ77). A whole-system agent has no
        # domain, so a bind of its own that used {domain} stops the start.
        "general": f"{root}/meta/agent_def",
        "domain": f"{root}/{domain}_agent_def" if domain else None,
        "homes": f"{runs}/{run}/homes" if run else f"{root}/system/homes",
        # The job system's request folders, where its broker reads them.
        "spool": dotted(config, "jobs.spool") or f"{root}/system/jobs/spool",
        # Nothing pins the contract (MQ95): a project reads the newest release, resolved
        # here so that every agent of every project binds the same one. A lock that still
        # names a contract path keeps it, which is what a copy Loki made of a project has:
        # that lock is the record of what an adversarial run was audited against.
        "contract": dotted(lock, "contract.path") or newest_contract(root, domain),
        "lock_copy": lock_copy or (str(project_file(project, "contract.lock.yaml")) if project else None),
        "data": dotted(config, f"projects.{project_key}.data") if project_key else None,
        "references": dotted(config, "outside.references"),
        # A folder kept empty, laid read-only over a path an agent must not see.
        "empty": f"{root}/system/scratch/empty",
    }
    # A project may read further folders that are not its delivered data and not under
    # root: an earlier project's data, a model the user built before this project
    # existed. system/config.yaml names each one under the project, and the name is what
    # a registry row writes its bind with, so the registry still shows every path an
    # agent of the project can reach (MQ15) and travels to a machine that fills the name
    # differently. The job system reads the same block and binds every one of them
    # read-only to each agent of the project (its agents.yaml, `each: project.inputs`).
    for key, value in (dotted(config, f"projects.{project_key}.inputs") or {}).items() if project_key else []:
        if key in names:
            fail(66, f"system/config.yaml: {project_key} names an input {key}, which is "
                     f"already the name of {names[key]}; give it another name")
        names[key] = value
    return names


def newest_contract(root, domain):
    """The newest contract release in the domain's shared resources, as a host path.

    A whole-system agent has no domain and so no contract: nothing it writes is a
    result, and its registry entry names no bind that needs one.
    """
    if not domain:
        return None
    release = locks.newest_release(
        f"{root}/{domain}_agent_def/shared_resources/contracts/versions")
    return str(release) if release else None


def fill(text, names, where):
    def one(m):
        value = names.get(m.group(1))
        if not value:
            fail(66, f"{where}: nothing on this machine fills {{{m.group(1)}}}")
        return str(value)
    for _ in range(5):          # a name's value can be written with another name
        new = re.sub(r"\{([a-z][a-z0-9_]*)\}", one, text)
        if new == text:
            break
        text = new
    # A folder beside agent_work is written {root}/../name, so it binds at its own path.
    return os.path.normpath(text) if text.startswith("/") and "/.." in text else text


def whole_system_agents():
    """{name: entry} for the agents of the tree's own list that are started with no
    project: this agent, which maintains the system, and the Resource Audit, which
    measures what every agent's work costs. Loki and Heimdall are in the same list and
    are not among these: each is started for the project whose auditors it tests."""
    meta_file = TREE / "meta" / "agent_registry.yaml"
    if not meta_file.exists():
        return {}
    listed = (yaml.safe_load(meta_file.read_text()) or {}).get("agents", [])
    return {a["name"]: a for a in listed if a.get("needs_project") is False}


def load(project_key, agent_name, lock_copy=None, run=None):
    config_file = TREE / "system" / "config.yaml"
    if not config_file.exists():
        fail(66, f"no machine config at {config_file}")
    config = yaml.safe_load(config_file.read_text()) or {}
    if project_key is None:
        return load_whole_system(config, agent_name)
    project_dir = TREE / "analyses" / project_key
    registry_file = project_file(project_dir, "agent_registry.yaml")
    if not registry_file.exists():
        fail(66, f"{project_key} has no agent_registry.yaml at {registry_file}")
    lock_file = project_file(project_dir, "contract.lock.yaml")
    if not lock_file.exists():
        fail(66, f"{project_key} has no contract.lock.yaml")
    registry = yaml.safe_load(registry_file.read_text()) or {}
    agents = {a["name"]: a for a in registry.get("agents", [])}
    meta_file = TREE / "meta" / "agent_registry.yaml"
    unattached = {a["name"]: a for a in (yaml.safe_load(meta_file.read_text()) or {}).get("agents", [])} \
        if meta_file.exists() else {}
    if agent_name in agents:
        agent = agents[agent_name]
    elif agent_name in unattached:
        agent = unattached[agent_name]
        if agent.get("needs_project") is False:
            fail(64, f"{agent_name} works on the whole system and is started with no project: "
                     f"`launch_agent.py {agent_name}`, not `launch_agent.py {project_key} {agent_name}`")
        if not registry.get("auditors_tested"):
            fail(66, f"{registry_file} says auditors_tested is not true, so Loki and Heimdall do not "
                     f"test this project's auditors (MQ13)")
    else:
        fail(66, f"{registry_file} has no agent {agent_name}; it has {', '.join(agents)}"
                 + (f", and {meta_file} has {', '.join(unattached)}" if unattached else ""))
    if agent.get("needs_run") and not run:
        fail(64, f"{agent_name} works on one adversarial run: give --run <run id>")
    if run:
        run_dir = TREE / "adversarial_runs" / run
        if not (run_dir / "truth.yaml").exists():
            fail(66, f"no adversarial run {run} at {run_dir}")
        # Heimdall can rescore a run whose copy is gone; an agent that reads the copy cannot.
        if not (run_dir / "project").is_dir() and any("{project}" in b["from"] for b in agent["binds"]):
            fail(66, f"the adversarial run {run} has no copy at {run_dir}/project, which {agent_name} reads")
        # The copy keeps the lock it was made at, so a repin of the project since does
        # not change what the run is audited against.
        if project_file(run_dir / "project", "contract.lock.yaml").exists():
            lock_file = project_file(run_dir / "project", "contract.lock.yaml")
    lock = yaml.safe_load(lock_file.read_text()) or {}
    domain = registry.get("domain") or config.get("domain")
    names = names_for(config, project_key, lock, lock_copy or (str(lock_file) if run else None), run,
                      domain=domain)
    with_jobs = bool(registry.get("job_system")) and not run
    binds = []
    for b in agent["binds"]:
        if b.get("jobs") and not with_jobs:
            continue
        where = f"{agent_name}'s bind at {b['at']}"
        host = fill(b["from"], names, where)
        if run and b["at"] == "/rerun":
            host = f"{names['run']}/rerun"      # the run's own clone, never production's
        # A row marked optional is left out when its source is not there, rather than
        # stopping the start. It is for a folder outside this tree that the project reads
        # and does not own: a scratch filesystem is purged, a machine the project moves to
        # has no copy of it, and an agent that cannot read it still has every step that
        # does not. Apptainer refuses a missing source with its own message and no row
        # name, so the line below is what says which folder went and why.
        if b.get("optional") and not pathlib.Path(host).exists():
            print(f"launch_agent: {where} is left out: {host} is not there", file=sys.stderr)
            continue
        binds.append((host, fill(b["at"], names, where), b["mode"]))
    # The image by the version the lock pins, in this machine's image store, so a lock
    # needs no path that a move would leave stale; a lock's own path is the fallback.
    image = dotted(lock, "image.path")
    version = dotted(lock, "image.version")
    if version:
        by_version = (f"{names['root']}/meta/agent_def/shared_resources/images/versions/"
                      f"{version}/{agent.get('image') or dotted(lock, 'image.name') or 'agent_r'}.sif")
        if pathlib.Path(by_version).exists() or not image:
            image = by_version
    if agent.get("image") and image:
        image = str(pathlib.Path(image).with_name(f"{agent['image']}.sif"))
    return dict(config=config, lock=lock, lock_file=lock_file, agent=agent, names=names, image=image,
                binds=binds, registry=registry,
                interact=dotted(config, "jobs.slurm.interactive_partition") or "interact")


def load_whole_system(config, agent_name):
    """What to start for an agent of the tree's own list that has no project.

    No project folder, no project registry and no lock, so the image is the one its own
    entry names, at the version that entry names: there is no lock to pin it and nothing
    it writes is a result a rerun has to reproduce.
    """
    agent = whole_system_agents().get(agent_name)
    if agent is None:
        fail(66, f"{agent_name} is not an agent of {TREE}/meta/agent_registry.yaml that is "
                 f"started without a project; those are "
                 f"{', '.join(whole_system_agents()) or 'none'}")
    # An agent with no project may still belong to one domain, as the binfotron maintainer
    # belongs to the analysis domain: its row names the domain, or the machine's config
    # names the one its projects belong to, and {domain} in its binds resolves to that
    # definition repository. An agent of no domain leaves both out and a bind of its own
    # that used {domain} stops the start, as it does for one with no project.
    names = names_for(config, None, {}, None,
                      domain=agent.get("domain") or config.get("domain"))
    binds = []
    for b in agent["binds"]:
        where = f"{agent_name}'s bind at {b['at']}"
        host = fill(b["from"], names, where)
        # An optional row is left out when its source is not there, as it is for an agent
        # started with a project: these two agents read folders that belong to one machine
        # (a user's home, a scratch filesystem), and a row kept here stops the start with
        # Apptainer's own message about a missing source instead (the user, 2026-11-12,
        # MQ144).
        if b.get("optional") and not pathlib.Path(host).exists():
            print(f"launch_agent: {where} is left out: {host} is not there", file=sys.stderr)
            continue
        binds.append((host, fill(b["at"], names, where), b["mode"]))
    version = str(agent.get("image_version") or "")
    if not version:
        fail(66, f"{agent_name} names no image_version, and with no project there is no lock "
                 f"to take one from")
    image = (f"{names['root']}/meta/agent_def/shared_resources/images/versions/{version}/"
             f"{agent.get('image', 'agent_base')}.sif")
    if not pathlib.Path(image).exists():
        fail(66, f"{agent_name} names image {version}, and {image} is not built")
    return dict(config=config, lock={}, lock_file=None, agent=agent, names=names, image=image,
                binds=binds, registry={},
                interact=dotted(config, "jobs.slurm.interactive_partition") or "interact")


def code_version(agent, names=None):
    """(commit, state) of the agent type's shared code: the last commit that changed its
    lib/ and tools/, and whether either has uncommitted changes. A folder may still be a
    link into an older setup's own repository, so Git is asked where the folder really
    is. (None, reason) where there is no shared code (lib/, tools/, tests/) or no repository to ask.

    The last commit of that code, not of the whole repository: the auditors refuse a
    changed verdict on an unchanged subject at the same commit, and a commit that moved
    with every unrelated change would let verdicts drift unremarked."""
    kind = agent.get("type", agent["name"])
    roots = [pathlib.Path(names[k]) / kind for k in ("domain", "general")
             if names and names.get(k)] or [TREE / "meta" / "agent_def" / kind]
    # A type defined in both repositories has code in both: the generic type's in
    # meta/agent_def and the domain's refinement beside it (MQ77). Each repository is
    # asked about its own folders, and the latest of the commits that come back is the
    # one recorded, so the value moves whenever either repository's code for this type
    # changes and two repositories' commits are never taken for one another.
    found = []
    for root in roots:
        dirs = [root / d for d in ("lib", "tools", "tests") if (root / d).exists()]
        if not dirs:
            continue
        real = [d.resolve() for d in dirs]
        def git(*a, _at=real[0]):
            r = subprocess.run(["git", "-C", str(_at), *a], capture_output=True, text=True)
            return r.stdout.strip() if r.returncode == 0 else None
        if not git("rev-parse", "--show-toplevel"):
            return None, "its shared code is in no Git repository"
        paths = [str(d) for d in real]
        line = git("log", "-1", "--format=%ct %H", "--", *paths)
        if not line:
            continue
        when, commit = line.split()
        found.append((int(when), commit, bool(git("status", "--porcelain", "--", *paths))))
    if not found:
        return None, "no shared code" if not any(
            (r / d).exists() for r in roots for d in ("lib", "tools", "tests")
        ) else "its shared code has never been committed"
    found.sort()
    return found[-1][1], ("dirty" if any(f[2] for f in found) else "clean")


def image_knows_workdir(version):
    try:
        return tuple(int(x) for x in str(version).lstrip("v").split(".")[:3]) >= (0, 1, 16)
    except ValueError:
        return False


def _squeue(*args):
    """The lines squeue prints for these arguments, or None where it cannot answer."""
    if not shutil.which("squeue"):
        return None
    r = subprocess.run(["squeue", "-h", *args], capture_output=True, text=True)
    return r.stdout.split("\n") if r.returncode == 0 else None


def open_session():
    """Another running Slurm job with this allocation's name, or None. start_agent.sh
    names the allocation after the session, so a job of that name that is running now is
    a session that is open now, and a session that was killed leaves no job behind. The
    allocation this start runs in has that name too and is left out."""
    own = os.environ.get("SLURM_JOB_ID")
    if not own:
        return None
    named = _squeue("-j", own, "-o", "%j")
    name = named[0].strip() if named else ""
    if not name:
        return None
    jobs = _squeue("-u", os.environ.get("USER", ""), "-n", name, "-t", "R", "-o", "%i")
    others = [j.strip() for j in jobs or [] if j.strip() and j.strip() != own]
    return f"job {others[0]} named {name} is running" if others else None


def commit_project_files(project_dir, agent_name):
    """Commit what is uncommitted in the project's meta_data/ before an agent starts, so
    the files a result is made under can always be got back from Git (MQ53). Only that
    folder, in the project's own repository, only adding a commit, under a lock so two starts
    do not meet in Git's index, and never the reason a start fails: a commit that cannot be
    made is said and the start goes on. The message says it was made at launch and names the
    files, because only the diff is known."""
    import fcntl
    project_dir = pathlib.Path(project_dir)
    if project_files_version(project_dir)[1] != "dirty":
        return
    git_dir = _git(project_dir, "rev-parse", "--absolute-git-dir")
    try:
        with open(pathlib.Path(git_dir) / "launch_commit.lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if not _git(project_dir, "status", "--porcelain", "--", "meta_data"):
                return          # another start committed it while this one waited
            if _git(project_dir, "add", "-A", "--", "meta_data") is None:
                raise OSError("git add failed")
            names = (_git(project_dir, "diff", "--cached", "--name-only", "--", "meta_data") or "").split("\n")
            head = f"Uncommitted at the launch of {agent_name}: " + ", ".join(n for n in names if n)
            stat = _git(project_dir, "diff", "--cached", "--stat", "--", "meta_data") or ""
            r = subprocess.run(["git", "-C", str(project_dir), "commit", "-q", "-m", head, "-m", stat,
                                "--", "meta_data"], capture_output=True, text=True)
            if r.returncode:
                raise OSError(r.stderr.strip() or "git commit failed")
            print(f"launch_agent: committed {len(names)} uncommitted file(s) in {project_dir}/meta_data", file=sys.stderr)
    except OSError as exc:
        print(f"launch_agent: could not commit meta_data/ ({exc}); the start goes on", file=sys.stderr)


# Where a reader session's own workspace is bound, and the working tree the guard is
# told about for it. The agent's own folder keeps the destination the registry gives it,
# read-only, so every path the agent's rule file and tools name still resolves; only what
# may be written changes (ARC-CM19).
READER_AT = "/reader"
# The agent types whose later sessions write the agent's own folder too, each taking the
# paths it changes from tools/checkouts.py (ARC-CM23). Every other type's later session
# stays a reader.
WRITING_TYPES = ("meta", "project_manager", "analysis")


def clone_writes(s):
    """Whether a later session of this agent writes its folder rather than only reading."""
    return s["agent"].get("type") in WRITING_TYPES


def bound_at(s, container):
    """The host path the primary binds at this destination, or None."""
    return next((h for h, c, m in s["binds"] if c == container), None)


def short_name(s, project_key, agent_name):
    """What the queue and the phone call this agent's sessions: the project's short name
    and the agent's, as the job system names them (`dotti-pm`), or the agent's own where
    it belongs to no project (`meta`)."""
    mine = s["agent"].get("short") or agent_name
    project = (s.get("registry") or {}).get("short") if project_key else None
    return f"{project}-{mine}" if project else mine


def session_slot(s, project_key, agent_name, claim=True):
    """Which slot this start takes, and what it may write.

    The first session open is the primary and writes as the registry says; every later
    one is a reader (ARC-CM18). Which it is cannot be decided inside the container,
    because write access is a bind, so it is decided here and the bind list is built
    from the answer. `claim=False` asks without taking the slot, for --dry-run and
    --print-binds.
    """
    setup = bound_at(s, s["agent"]["workdir"])
    home = bound_at(s, "/claude_home")
    if not setup or not home:
        return None
    short = short_name(s, project_key, agent_name)
    if not claim:
        got = clones.peek(pathlib.Path(setup), pathlib.Path(home), short)
        got["workspace"] = str(clones.reader_workspace(pathlib.Path(setup), got["name"]))
        got["inbox"] = str(pathlib.Path(got["workspace"]) / "comms" / "inbox")
        return got
    return clones.claim(pathlib.Path(setup), pathlib.Path(home), short=short,
                        pid=os.getpid(), job_id=os.environ.get("SLURM_JOB_ID", ""))


def reader_binds(s, slot, setup):
    """The primary's bind list as a reader's: everything read-only, except this session's
    own workspace, its own Claude home, and the inboxes it may post into.

    A destination a writable bind takes is dropped from the read-only list rather than
    laid under it: Apptainer keeps the first mount at a destination, so a writable bind
    over a read-only one never applies, and the guard then refuses the start because the
    working tree is not writable. Anything nested inside a writable destination goes the
    same way.
    """
    ws, home = slot["workspace"], slot["home"]
    workdir = next((c for h, c, m in s["binds"] if h == setup and m == "rw"), None)
    writes = clone_writes(s) and workdir
    # Every inbox the registry gives this agent read-write is a door a reader keeps: it
    # is how a reader queues what it cannot write itself (META-M26). Its own inbox is
    # not one of those rows, because it sits inside the agent's own folder, so it is
    # bound here at its host path, which is the path a reader has for it.
    inboxes = [(h, c, "rw") for h, c, m in s["binds"]
               if m == "rw" and c.rstrip("/").endswith(("comms/inbox", "meta_comms/inbox"))]
    own = pathlib.Path(setup) / "comms" / "inbox"
    if own.is_dir() and not any(h == str(own) for h, _, _ in inboxes):
        inboxes.append((str(own), str(own), "rw"))
    writable = [(ws, READER_AT, "rw"), (home, "/claude_home", "rw")] + inboxes
    taken = [c for _, c, _ in writable]
    out = []
    for host, container, mode in s["binds"]:
        if any(container == t or container.startswith(t.rstrip("/") + "/") for t in taken):
            continue
        # A writing clone keeps the agent's own folder as the primary binds it, and what
        # the registry lays read-only inside it. Everything else is read-only, because
        # the check-outs reach only that folder.
        mine = writes and (container == workdir or container.startswith(workdir.rstrip("/") + "/"))
        out.append((host, container, mode if mine else "ro"))
    if writes:
        # The job spool and the broker's control folder also lie inside this agent's own
        # folder by another path, and they stay the primary's (ARC-CM19).
        for host, container, mode in s["binds"]:
            if mode == "rw" and container.endswith(("/spool", "/control")) and host.startswith(setup + "/"):
                out.append((host, workdir.rstrip("/") + host[len(setup):], "ro"))
    return out + writable


def as_reader(s, slot, make=False):
    """The same start as a reader's: every bind read-only but its own workspace, its own
    Claude home and the inboxes, and the working tree the guard is told about moved to
    that workspace. Applied again after the lock copy is made, because the plan is read
    from the registry a second time there. `make` creates the mount points a read-only
    bind needs to land on, which only a real start does: --print-binds and --dry-run
    read the tree and write nothing."""
    setup = bound_at(s, s["agent"]["workdir"])
    s["binds"] = reader_binds(s, slot, setup) + reader_memory(s, slot, slot["home"], make)
    shared = s["agent"]["workdir"] if clone_writes(s) else None
    s["agent"] = dict(s["agent"], workdir=READER_AT, shared_tree=shared)
    s["slot_name"] = slot["name"]
    return s


def reader_memory(s, slot, reader_home, make=False):
    """The primary's own folder in its Claude home, read-only, and its memory folder at
    the path this session will look for its own.

    A reader starts from the same standing instructions as the primary and cannot write
    one (ARC-CM22), and the roll-up its session-start hook prints is in that folder.
    Claude Code names the folder after the directory the session starts in, so the
    primary's is `-workspace` for an agent bound there and the reader's is `-reader`.
    """
    home = bound_at(s, "/claude_home")
    if not home:
        return []
    slug = s["agent"]["workdir"].replace("/", "-")
    mine = pathlib.Path(home) / ".claude" / "projects" / slug
    if not mine.is_dir():
        return []
    rslug = READER_AT.replace("/", "-")
    at = pathlib.Path(reader_home) / ".claude" / "projects"
    if make:
        (at / "-primary").mkdir(parents=True, exist_ok=True)
    binds = [(str(mine), "/claude_home/.claude/projects/-primary", "ro")]
    if (mine / "memory").is_dir():
        if make:
            (at / rslug / "memory").mkdir(parents=True, exist_ok=True)
        binds.append((str(mine / "memory"), f"/claude_home/.claude/projects/{rslug}/memory", "ro"))
    return binds


def furnish_reader(s, slot, setup, project_key, agent_name):
    """Generate the reader's workspace: its rule file with the agent's own inlined, the
    hooks and skill links every session has, and the sentinel the guard requires
    (ARC-CM21). Written at every start, so nothing in it is kept by hand."""
    argv = [str(setup), str(slot["workspace"]), "--name", slot["name"],
            "--agent", short_name(s, project_key, agent_name),
            "--mount", s["agent"]["workdir"].strip("/")]
    if clone_writes(s):
        argv.append("--writes")
    code = clone_setup.main(argv)
    if code:
        fail(66, f"the reader's workspace at {slot['workspace']} could not be furnished")


def note_writable(slot, binds, shared=None):
    """Replace the marker in the reader's rule file with the paths the launcher actually
    bound writable. A reader told it cannot reach the primary queues nothing; one that
    believes a path writable when it is not loses the work it wrote there."""
    f = pathlib.Path(slot["workspace"]) / "CLAUDE.md"
    if not f.exists():
        return
    lines = []
    for host, container, mode in binds:
        if mode != "rw":
            continue
        if container == READER_AT:
            what = "this session's own workspace, where it drafts"
        elif container == "/claude_home":
            what = "this session's own state; the primary's is untouched"
        elif container == shared:
            what = "the agent's own folder, by check-out only"
        elif container == str(pathlib.Path(slot["workspace"]).parents[2]):
            what = "the inbox of this agent's primary session"
        elif container.rstrip("/").endswith("inbox"):
            what = f"the inbox of the agent in {pathlib.Path(container).parents[1]}"
        else:
            what = "writable"
        lines.append(f"* `{container}` : {what}\n")
    text = f.read_text().split("\n")
    out = [l for l in text]
    for i, l in enumerate(text):
        if l.startswith("<!-- clone-writable"):
            out[i] = "".join(lines).rstrip("\n")
            break
    f.write_text("\n".join(out))


def rename_job(short, slot):
    """Tell Slurm what this session is: `meta-2` is the second session of this agent. The
    name a job was submitted under is a guess, because the slot is claimed when the
    session starts and a session opened in between takes it. Never fatal: a session under
    the wrong name is worth more than no session."""
    job = os.environ.get("SLURM_JOB_ID")
    if not job or not shutil.which("scontrol"):
        return
    name = f"{short}-{slot['slot']}".lower()
    r = subprocess.run(["scontrol", "update", f"JobId={job}", f"JobName={name}"],
                       capture_output=True, text=True)
    print(f"slurm job {job} is now called {name}" if r.returncode == 0
          else f"note: slurm would not rename job {job} to {name}; it keeps the name it was given")


def header(project_key, s, with_code=False):
    home = next((h for h, c, m in s["binds"] if c == "/claude_home"), "")
    workdir = s["agent"]["workdir"]
    host_workdir = next((h for h, c, m in s["binds"] if c == workdir), "")
    print(f"project:       {project_key or 'none: this agent works on the whole system'}")
    print(f"working tree:  {workdir} ({host_workdir})")
    version = dotted(s["lock"], "image.version") or s["agent"].get("image_version")
    print(f"image:         {version} ({s['image']})")
    if s["names"]["contract"]:
        print(f"contract:      {s['names']['contract']}")
    print(f"claude home:   {home}")
    if not with_code:
        return
    commit, state = code_version(s["agent"], s["names"])
    print(f"shared code:   {commit} ({state})" if commit else f"shared code:   none recorded ({state})")
    if project_key:
        commit, state = project_files_version(TREE / "analyses" / project_key)
        print(f"project files: {commit} ({state})" if commit else f"project files: none recorded ({state})")


def command(s, session_tmp, threads, args):
    workdir = s["agent"]["workdir"]
    commit, state = code_version(s["agent"], s["names"])
    # The node's resolver files, which dropping bind-paths also drops on the batch nodes:
    # there the container's /etc/resolv.conf comes up empty, nothing resolves, and no
    # session reaches Anthropic or Remote Control (2026-12-08, c0522, five of five).
    cmd = ["apptainer", "run", "--containall", "--cleanenv",
           "--no-mount", "home,cwd,hostfs,bind-paths",
           "--bind", "/etc/resolv.conf:/etc/resolv.conf:ro",
           "--bind", "/etc/hosts:/etc/hosts:ro",
           "--pwd", workdir, "--workdir", session_tmp,
           "--env", f"AGENT_WORKDIR={workdir}",
           "--env", f"OMP_NUM_THREADS={threads}",
           "--env", f"OPENBLAS_NUM_THREADS={threads}",
           "--env", f"MKL_NUM_THREADS={threads}"]
    # This machine's name, where it has one. The Meta-Agent's inbox is tracked in a
    # repository every machine clones, so an item in it may name the machine that can do
    # it, and the session-start hook prints in full only the items for this machine
    # (MQ128). Where the settings file names no machine, nothing is passed and the hook
    # prints every item and says the name did not reach it.
    if s["config"].get("machine"):
        cmd += ["--env", f"AGENT_MACHINE={s['config']['machine']}"]
    if commit:
        # The library inside the container cannot reach Git, so it records these.
        cmd += ["--env", f"AGENT_COMMIT={commit}", "--env", f"AGENT_COMMIT_STATE={state}"]
    if s.get("project_files_commit"):
        cmd += ["--env", f"AGENT_PROJECT_FILES_COMMIT={s['project_files_commit']}"]
    # Who this session is to the check-outs, and the folder they cover (ARC-CM23). A
    # primary has no slot name set, and the tool reads that as the primary. Every session
    # gets the job it runs under, a primary's included: a hold is ended by its holder's
    # job leaving the queue (ARC-CM25), and a hold recorded with no job could be ended by
    # nothing, so one session's death would keep a path from every other.
    shared = s["agent"].get("shared_tree") or (workdir if clone_writes(s) else None)
    job = os.environ.get("SLURM_JOB_ID", "")
    if shared:
        cmd += ["--env", f"AGENT_SHARED_TREE={shared}",
                "--env", f"AGENT_SLOT={s.get('slot_name') or 'primary'}",
                "--env", f"AGENT_SLOT_JOB={job}"]
    elif job:
        cmd += ["--env", f"AGENT_SLOT_JOB={job}"]
    # Where the tree is, for a tool that loads this launcher inside the container:
    # tools/check_restart.py, which the session-stop hook runs. The launcher works the
    # tree out from its own location, and inside the container that location is
    # /workspace/tools, whose tree would be /. Only for an agent that has the tree bound
    # at its own path, because no other container can read it.
    if any(h == c == str(TREE) for h, c, m in s["binds"]):
        cmd += ["--env", f"AGENT_WORK_TREE={TREE}"]
    # Where the tool store is bound, for a lock that names a pinned tool by its version
    # alone: the contract's resolver reads AGENT_TOOLS first (versioning.md).
    store = f"{s['names']['root']}/system/tools"
    if any(h == store for h, c, m in s["binds"]):
        cmd += ["--env", f"AGENT_TOOLS={store}"]
    for host, container, mode in s["binds"]:
        cmd += ["--bind", f"{host}:{container}:{mode}"]
    # A file bound read-write cannot carry the guard's sentinel, so the guard accepts it
    # only when named here (image 0.1.19 and later; an older guard refuses the start).
    #
    # Such a bind survives one kind of write and not the other, which is why the session
    # is warned about each one. A shell redirect or append writes the file in place and
    # reaches the host. Claude Code's editing tools write a new file and rename it over
    # the old one, as `sed -i` does, and the bind is then a bind to an inode the host no
    # longer has: the write succeeds inside the container, the session reports the file
    # as changed, and nothing of it reaches the host. Measured on 2026-11-08: the Edit
    # tool and the Write tool each replaced the inode, `>>` and `>` did not.
    files = [c for h, c, m in s["binds"] if m == "rw" and os.path.isfile(h)]
    if files:
        cmd += ["--env", "AGENT_WRITABLE_FILES=" + ":".join(files)]
        print(f"warning: {len(files)} file(s) bound read-write, which an editing tool "
              f"loses: write each with a shell redirect in place, never with an editor "
              f"or sed -i.\n  " + "\n  ".join(files), file=sys.stderr)
    return cmd + [s["image"]] + list(args)



def expired_login(cred):
    """Whether a Claude home's credentials file is there and no longer usable.

    A missing file brings a session up at a sign-in screen, which the note below
    already covers. A file whose refresh token has expired does not: the session
    starts, makes its first request and dies with "OAuth session expired and could
    not be refreshed", which no warning anywhere named. Three homes failed that way
    in one afternoon before the file was read rather than counted.
    """
    try:
        with open(cred, encoding="utf-8") as fh:
            at = json.load(fh).get("claudeAiOauth", {}).get("refreshTokenExpiresAt")
    except Exception:
        return False
    return bool(at) and at / 1000 < time.time()

def main(argv):
    # An agent that works on the whole system is named on its own: this agent and the
    # Resource Audit belong to no project, and the tree's own list says so with
    # `needs_project: false`. Everything else is a project and an agent, in that order.
    whole = whole_system_agents()
    if argv and not argv[0].startswith("-") and argv[0] in whole:
        project_key, agent_name, rest = None, argv[0], list(argv[1:])
    elif len(argv) < 2 or argv[0].startswith("-") or argv[1].startswith("-"):
        sys.stderr.write(__doc__.split("\n\n")[1] + "\n")
        return 64
    else:
        project_key, agent_name, rest = argv[0], argv[1], list(argv[2:])
    run = None
    if "--run" in rest:
        i = rest.index("--run")
        if i + 1 >= len(rest):
            fail(64, "--run needs a run id")
        run = rest[i + 1]
        del rest[i:i + 2]
    print_binds = rest[:1] == ["--print-binds"]
    # The list a primary session gets, whatever slot the next session would actually
    # take. Without it, --print-binds answers for the next free slot, so the same
    # command prints a primary's binds on a machine where that slot is free and a
    # reader's where it is not, and a comparison against a stored list reads as a
    # change in the launcher.
    primary_only = "--primary" in rest
    if primary_only:
        rest = [a for a in rest if a != "--primary"]
    dry = rest[:1] == ["--dry-run"]
    next_slot = rest[:1] == ["--next-slot"]
    args = [] if (print_binds or dry or next_slot) else rest

    # Which slot the next session of this agent would take, for a script that names the
    # allocation and the tmux session before the container starts. Claims nothing: the
    # claim is made by the start itself, so a session opened in between takes the slot.
    if next_slot:
        s = load(project_key, agent_name, run=run)
        slot = session_slot(s, project_key, agent_name, claim=False)
        if not slot:
            fail(66, f"{agent_name} has no session slots: it binds no working tree or no Claude home")
        # Whether that slot's Claude home already has a login, because Remote Control
        # opens only at a start whose home is signed in: a start into a fresh slot has
        # to sign in first and then start again, and the caller arranges both. A login
        # whose refresh token has expired is no login to Remote Control: the session comes
        # up, is signed in with /login, and stays out of the app (2026-12-09, the Hess
        # analysis agent), so it is reported as one and gets the same restart.
        home = pathlib.Path(slot["home"])
        cred = home / ".claude" / ".credentials.json"
        signed = 1 if clones.logged_in(home) and not expired_login(str(cred)) else 0
        print(f"{slot['slot']} {slot['name']} {slot['role']} {signed}")
        return 0

    if print_binds:
        s = load(project_key, agent_name, run=run)
        slot = (None if (run or primary_only)
                else session_slot(s, project_key, agent_name, claim=False))
        if slot and slot["role"] != "primary":
            s = as_reader(s, slot)
        header(project_key, s)
        if slot and slot["role"] != "primary":
            # A later session of a type that writes is a clone, not a reader: the word
            # is what a reader of this listing goes by, and the binds above it differ.
            kind = "a clone that writes by check-out" if clone_writes(s) else slot["role"]
            print(f"slot:          {slot['name']} ({kind}), slot {slot['slot']}")
        print("binds:")
        for host, container, mode in s["binds"]:
            print(f"  {host}:{container}:{mode}")
        return 0

    s = load(project_key, agent_name, run=run)
    # The image's guard has to know the agent's working tree, which it does from 0.1.16.
    # With a project the version comes from its lock; with no project, from the agent's
    # own entry, which is also where it would be changed.
    version = dotted(s["lock"], "image.version") or s["agent"].get("image_version")
    if not image_knows_workdir(version):
        where = s["lock_file"] or f"{TREE}/meta/agent_registry.yaml"
        fail(69, f"{project_key or agent_name} names image {version}, whose guard requires the "
                 f"agent's tree at /workspace; this layout binds it at {s['agent']['workdir']}. "
                 f"Build images 0.1.16 or later and name one in {where}.")

    # A run's held-out session takes no slot: its copy, its output and its Claude home
    # are the run's, so there is no second writer to keep out.
    slot = None if run else session_slot(s, project_key, agent_name, claim=False)
    reader = bool(slot) and slot["role"] != "primary"
    if reader and dry:
        s = as_reader(s, slot)
    home = bound_at(s, "/claude_home")

    scratch = pathlib.Path(s["names"]["root"]) / "system" / "scratch" / "agent_tmp"
    if dry:
        if slot:
            # A later session of a type that writes is a clone, not a reader: the word
            # is what a reader of this listing goes by, and the binds above it differ.
            kind = "a clone that writes by check-out" if clone_writes(s) else slot["role"]
            print(f"slot:          {slot['name']} ({kind}), slot {slot['slot']}")
        header(project_key, s, with_code=True)
        print("would run:")
        cmd = command(s, f"{scratch}/<a new folder per session>", "<the allocation's cpus>", args)
        # One flag and its value per line, so the list reads as the binds do.
        lines, i = [" ".join(cmd[:2])], 2
        while i < len(cmd):
            if cmd[i].startswith("--") and i + 1 < len(cmd) and not cmd[i + 1].startswith("--"):
                lines.append(f"{cmd[i]} {cmd[i + 1]}")
                i += 2
            else:
                lines.append(cmd[i])
                i += 1
        print("  " + " \\\n    ".join(lines))
        return 0

    # Checked only for a real start: --print-binds and --dry-run must read anywhere.
    if not os.path.exists(s["image"]):
        fail(66, f"{agent_name} runs in {s['image']}, which does not exist on this machine")

    # A commit made inside the session carries the user's own Git identity. Without
    # one, Git falls back to <user>@<node>, an address GitHub links to no account, so
    # the pushed work credits nobody. The machine's one template is the user's, at
    # system/homes/.gitconfig, and a home that already has a .gitconfig is left alone.
    identity = pathlib.Path(s["names"]["root"]) / "system" / "homes" / ".gitconfig"
    if home and identity.exists() and not (pathlib.Path(home) / ".gitconfig").exists():
        pathlib.Path(home).mkdir(parents=True, exist_ok=True)
        shutil.copy2(identity, pathlib.Path(home) / ".gitconfig")

    if not os.environ.get("SLURM_JOB_ID"):
        cpus = "1" if reader else "2"
        fail(2, "no SLURM_JOB_ID, so this is not inside an allocation. Start one first:\n"
                f"  srun --pty -p {s['interact']} -t 8:00:00 --job-name={project_key or 'system'}_{agent_name} \\\n"
                f"      --cpus-per-task={cpus} --mem=16g bash")

    # The recipe copy beside the project's lock has to be the one the locked image was
    # built from (MQ95). The copy is what says, in the project's own history, what
    # computed its results, so one that has drifted from the release describes an image
    # nobody ran. A copy Loki made is left alone: its lock names the release that run
    # used, which may since have been removed.
    if project_key and not run:
        stamp = (pathlib.Path(s["names"]["root"]) / "system" / "scratch"
                 / "image_hashes" / f"{project_key}.json")
        stamp.parent.mkdir(parents=True, exist_ok=True)
        found = check_image_recipe.faults(TREE / "analyses" / project_key, stamp)
        if found:
            fail(66, f"{project_key}'s image recipe and the image its lock names disagree:\n  "
                     + "\n  ".join(found)
                     + f"\n  Take the copy again with: python3 {TREE}/meta/tools/image_recipe.py "
                       f"{TREE}/analyses/{project_key}")

    # Which session this is, decided before the container starts, because write access
    # is a bind (ARC-CM18). The first session open takes the first slot and writes as the
    # registry says; every later one is a reader.
    if slot:
        slot = session_slot(s, project_key, agent_name, claim=True)
        reader = slot["role"] != "primary"
        print(f"slot: {slot['name']}, "
              + ("the primary; this session writes as the registry says" if not reader
                 else "a clone; it writes the agent's folder by check-out, and its own workspace"
                 if clone_writes(s)
                 else "a reader; it writes its own workspace, its own Claude home and the inboxes"))
        if clone_writes(s):
            (pathlib.Path(bound_at(s, s["agent"]["workdir"])) / "comms" / "checkouts").mkdir(
                parents=True, exist_ok=True)
        if reader:
            furnish_reader(s, slot, bound_at(s, s["agent"]["workdir"]), project_key, agent_name)
            s = as_reader(s, slot, make=True)
            note_writable(slot, s["binds"], s["agent"].get("shared_tree"))
            home = bound_at(s, "/claude_home")

    # The writable folders, each with the sentinel the image's guard requires; the
    # Claude home needs none. The empty folder must stay empty.
    empty = pathlib.Path(s["names"]["empty"])
    for host, container, mode in s["binds"]:
        p = pathlib.Path(host)
        if mode == "rw" and container == "/rerun":
            continue      # the clone a broker-started job makes; a folder made here blocks it
        if mode == "rw" and p.is_file():
            continue      # a file bound read-write is named to the guard; it takes no sentinel
        if mode == "rw":
            p.mkdir(parents=True, exist_ok=True)
            if container != "/claude_home":
                (p / SENTINEL).touch(exist_ok=True)
        elif p == empty:
            p.mkdir(parents=True, exist_ok=True)
            if any(p.iterdir()):
                fail(66, f"{empty} is laid over folders an agent must not see, and it is not empty")
    scratch.mkdir(parents=True, exist_ok=True)

    # The project's own files are committed before its agent starts, by the primary session
    # only: a reader session writes nothing, and a run's copy is not the project.
    project_files = None
    if project_key and not run:
        project_dir = TREE / "analyses" / project_key
        if not reader:
            commit_project_files(project_dir, agent_name)
        project_files = project_files_version(project_dir)[0]

    # A copy of the lock, so a repin on the host mid-session changes nothing. An agent
    # with no project has no lock and binds none.
    if s["lock_file"]:
        fd, lock_copy = tempfile.mkstemp(prefix="contract.lock.", dir=str(scratch))
        os.close(fd)
        shutil.copyfile(s["lock_file"], lock_copy)
        s = load(project_key, agent_name, lock_copy=lock_copy, run=run)
        if reader:
            s = as_reader(s, slot)
        s["project_files_commit"] = project_files

    threads = os.environ.get("SLURM_CPUS_PER_TASK") or os.environ.get("SLURM_CPUS_ON_NODE") or str(os.cpu_count())
    session_tmp = tempfile.mkdtemp(prefix=f"{project_key or 'system'}_{agent_name}.", dir=str(scratch))

    # The name a phone reaches the session by: the one the Slurm queue calls it, and the
    # slot, so the two open sessions of one agent are told apart in the app's list and
    # read the same there as in the queue. A caller that named the session itself
    # (`RC_NAME`, which the batch route sets) is left alone, slot and all.
    if "--remote-control" not in args:
        rc = os.environ.get("RC_NAME")
        if not rc:
            rc = short_name(s, project_key, agent_name)
            if slot:
                rc = f"{rc}-{slot['name']}"
            # The machine leads the name. An agent that runs on every machine, which this
            # one does, has a session in that list from each of them, and nothing else in
            # the name says which is which. A machine with no name adds nothing.
            machine = s["config"].get("machine")
            if machine:
                rc = f"{machine}-{rc}"
        args = args + ["--remote-control", rc]

    # A run's Claude home is fresh: it holds no memory of the real project. It is given
    # this machine's login for the agent, and a login the session refreshes goes back,
    # because a refresh rotates the token and the machine's copy would stop working.
    given = None
    if run and home:
        machine_home = pathlib.Path(s["names"]["root"]) / "system" / "homes" / pathlib.Path(home).name
        given = machine_home / ".claude" / ".credentials.json"
        mine = pathlib.Path(home) / ".claude" / ".credentials.json"
        if given.exists() and not mine.exists():
            mine.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(given, mine)
            if (machine_home / ".claude" / "settings.json").exists():
                shutil.copy2(machine_home / ".claude" / "settings.json", mine.parent / "settings.json")
        given = (given, mine, mine.read_bytes() if mine.exists() else None)

    cred = os.path.join(home or "", ".claude", ".credentials.json")
    if home and expired_login(cred):
        sys.stderr.write(f"note: {home} has a login whose refresh token has expired, so this "
                         "session will start and then fail to authenticate. Move the file aside "
                         "and sign in again:\n")
        sys.stderr.write(f"      mv {cred} {cred}.expired\n")
    if home and not (os.path.exists(cred) and os.path.getsize(cred) > 0):
        sys.stderr.write(f"note: {home} has no login, so this session comes up at a sign-in screen "
                         "and reaches nobody; sign it in once with `claude auth login` inside it.\n")
        sys.stderr.write("      Remote Control opens only at a start whose home is already signed "
                         "in, so this session will not appear in the app however the sign-in goes: "
                         "end it once signed in and start it again.\n")

    if slot:
        rename_job(short_name(s, project_key, agent_name), slot)
    cmd = command(s, session_tmp, threads, args)
    whose = f"{project_key} {agent_name}" if project_key else agent_name
    print(f"{whose}, working tree {s['agent']['workdir']}, {len(s['binds'])} binds"
          + (f", against the adversarial run {run}" if run else ""))
    sys.stdout.flush()
    if not given:
        os.execvp(cmd[0], cmd)
    code = subprocess.call(cmd)
    machine_cred, mine, at_start = given
    if mine.exists() and mine.read_bytes() != at_start:
        machine_cred.parent.mkdir(parents=True, exist_ok=True)   # a first sign-in made on a run
        shutil.copy2(mine, machine_cred)
        print(f"the session refreshed its login; copied back to {machine_cred}")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
