#!/usr/bin/env python3
"""The broker's authority: what a job or session of each agent runs with.

    python3 registry.py [--code DIR] [--jobs DIR] check          # load and validate; exit 1 on a problem
    python3 registry.py [--code DIR] [--jobs DIR] show AGENT      # the binds a session of AGENT gets

Two files, both read from the broker's own released version and from nowhere an agent
can write (D-103):

* agents.yaml, tracked: per role, the image rule, the kinds of job, and every bind as a
  symbolic source, a target and a mode.
* site.yaml, gitignored in repo/ and copied into the version by tools/release.sh: the
  host paths those symbols stand for, the projects here, and which agent has which role.

A request never names a path. It may name a context key, and only an endorsed request
(one the Meta-Agent or a loop driver wrote, see broker.py) may name one other than the
default: `loki:<run>` or `project:<name>` for a project, `layout:<name>` for the copy of
a project built in the one-folder-per-agent layout, `trust:<run>` for a Claude home or a
rerun clone.
Everything else is resolved here.
"""
import argparse
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import yaml

CODE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE_DIR))
from sitefile import read_site  # noqa: E402  site.yaml's {root}, filled from system/config.yaml
RUN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
VERSION = re.compile(r"^v\d+\.\d+\.\d+$")
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
ENV_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,63}$")
KINDS = {"default", "r_step", "audit_subject", "rerun", "agent_session"}
ROLE_KEYS = {"image", "kinds", "copies", "threads", "rerun", "binds", "layout", "workdir", "description"}
BIND_KEYS = {"src", "dst", "mode", "prepare", "optional", "each", "copy_only"}
# What a row of an agent's own registry may say. `optional` leaves the row out when its
# source is not there, which is what the launcher does with it: a folder outside this
# tree that one machine has and another does not, bound by a registry every machine
# reads.
REGISTRY_BIND_KEYS = {"at", "from", "mode", "jobs", "optional"}
SITE_AGENT_KEYS = {"role", "setup", "layout_setup", "project", "image_version", "lists",
                   "needs_project", "interactive_cpus", "home"}
SYMBOLS = {"setup", "agent", "agent_folder", "project", "data", "contract", "skills", "jobs",
           "spool", "rerun", "lock_copy", "empty", "loki_copies", "references", "tools",
           "general_rules", "workflows", "workflows_dev", "layout_root", "layout_homes",
           "each_key", "each_setup", "each_input"}
# The one `each` list that is a property of the project rather than of the agent: the
# further read-only input locations site.yaml gives that project, each bound at its own
# host path as {data} is. A project that names none gets no bind (D-113).
PROJECT_INPUTS = "project.inputs"
FIELD = re.compile(r"\{([^{}]*)\}")
# A project built in the one-folder-per-agent layout: the agent works in its own folder
# inside the project rather than in a workspace the project shares, so a role that can
# run there carries a second bind list and the working tree moves with it. The image's
# guard reads the working tree from AGENT_WORKDIR, which images v0.1.16 is the first to
# do, so an older image cannot run in that layout at all.
LAYOUT_PREFIX = "layout:"
LAYOUT_WORKDIR = "/project/{agent_folder}"
LAYOUT_IMAGE_FLOOR = "v0.1.16"
WORKSPACE_WORKDIR = "/workspace"
# Where the broker links the project's data inside the Reproducibility clone, which is a
# clone of the project and so has the project's shape.
DATA_LINK = {False: "workspace/data", True: "analysis/output/data"}
# A project in the one-folder-per-agent layout declares its agents, and every folder each
# of them gets, in this file at its top (QUESTIONS.yaml MQ14, MQ15 in the Meta-Agent's
# repository). Where it says `job_system: true`, its agents are agents of the job system.
AGENT_REGISTRY = "agent_registry.yaml"
# The project's lock and registry are in its meta_data/ folder once its files have moved
# there (MQ53), and at the project root until then.
META_DATA = "meta_data"


def meta_name(base, name):
    """A file the Meta-Agent writes in a project: the one in meta_data/ where there is one,
    the project root's otherwise."""
    base = Path(base)
    moved = base / META_DATA / name
    return moved if moved.exists() else base / name
# Where an agent of a project in the one-folder-per-agent tree sees its own project: every
# such registry binds the project at /project, and the folder above it is not in the
# container at all, so a path on the host cannot be read from inside one. JOBS_OWN_PROJECT
# is for this code's own tests, which have no /project.
OWN_PROJECT = Path(os.environ.get("JOBS_OWN_PROJECT") or "/project")
REGISTRY_ROLE = "agent_registry:{}"
REGISTRY_NAMES = {"root", "project", "general", "domain", "homes", "spool", "contract",
                  "lock_copy", "data", "references", "empty", "runs", "run", "run_id"}
# The agents that belong to no project (Loki and Heimdall): their registry, beside the
# Meta-Agent's own files, read for every project whose registry says job_system: true and
# auditors_tested: true (MQ13).
UNATTACHED_REGISTRY = "meta/agent_registry.yaml"
# A context naming an adversarial run: `run:<run id>`, a folder of <layout root>/adversarial_runs.
RUN_PREFIX = "run:"
# Shell variables the rendered script sets itself; never a host path from a file.
LOCK_VAR, EMPTY_VAR = "${LOCK}", "${EMPTY}"


class RegistryError(Exception):
    pass


def _fail(msg):
    raise RegistryError(msg)


def _read(p):
    if not p.exists():
        _fail(f"{p} does not exist")
    return yaml.safe_load(p.read_text()) or {}


def _abs(p, what):
    s = str(p)
    if not s.startswith("/") or any(c in s for c in ":,\n\0") or ".." in Path(s).parts:
        _fail(f"{what} {s!r} is not an absolute path without '..'")
    return s


def _template(t, what):
    for name in FIELD.findall(t):
        if name not in SYMBOLS:
            _fail(f"{what}: unknown symbol {{{name}}}")
    if t.count("{") != len(FIELD.findall(t)) or t.count("}") != len(FIELD.findall(t)):
        _fail(f"{what}: unbalanced braces in {t!r}")


def _validate_binds(rname, binds, label, workdir, layout):
    """Every bind of one list, and that the list binds the agent's working tree read-write.

    The working tree is `/workspace` for a project with one workspace, the agent's own
    folder for a project with one folder per agent, and whatever the role names for an
    agent whose folder is bound at a path of its own, so the check follows the list rather
    than naming one path. `{agent_folder}` has a value only in the layout list, where the
    agent has a folder inside the project; `{general_rules}` is the tree's first rule tier
    and is filled for any list, because an agent of the tree that serves no project reads
    it in its ordinary one.
    """
    dsts = set()
    for i, b in enumerate(binds or []):
        what = f"agents.yaml: role {rname} {label} {i + 1}"
        if set(b) - BIND_KEYS or not {"src", "dst", "mode"} <= set(b):
            _fail(f"{what}: keys must be src, dst, mode and optionally prepare, optional, each, copy_only")
        if b["mode"] not in ("ro", "rw"):
            _fail(f"{what}: mode must be ro or rw")
        if b.get("prepare") not in (None, "mkdir", "sentinel"):
            _fail(f"{what}: prepare must be mkdir or sentinel")
        # A bind made only against a Loki copy hides what an auditor must not read while
        # it is being tested: Heimdall's scores of its earlier runs and its production
        # transcripts, both inside the setup it binds at /workspace.
        if b.get("copy_only") not in (None, True):
            _fail(f"{what}: copy_only is true or absent")
        if b.get("copy_only") and (str(b["src"]) != "{empty}" or b["mode"] != "ro"):
            _fail(f"{what}: a copy_only bind hides a path: src {{empty}}, mode ro")
        _template(str(b["src"]), what)
        _template(str(b["dst"]), what)
        both = str(b["src"]) + str(b["dst"])
        if not layout and "{agent_folder}" in both:
            _fail(f"{what}: {{agent_folder}} has a value only in the layout list, where the "
                  f"agent has a folder of its own in the project")
        if not str(b["src"]).startswith("{"):
            _fail(f"{what}: a source starts with a symbol, never a literal host path")
        if not str(b["dst"]).startswith(("/", "{")):
            _fail(f"{what}: a target is an absolute container path")
        if str(b["dst"]) in ("/claude_home", "/") or str(b["dst"]).startswith("/claude_home/"):
            _fail(f"{what}: /claude_home is the broker's to bind")
        if ("{each_" in both) != bool(b.get("each")):
            _fail(f"{what}: each_ symbols need `each`, and `each` needs them")
        if b.get("each") and str(b["each"]) != PROJECT_INPUTS and not NAME.match(str(b["each"])):
            _fail(f"{what}: each names {PROJECT_INPUTS} or a list in the agent's site.yaml entry")
        if ("{each_input}" in both) != (str(b.get("each")) == PROJECT_INPUTS):
            _fail(f"{what}: {{each_input}} and `each: {PROJECT_INPUTS}` go together")
        if not b.get("each"):
            if b["dst"] in dsts:
                _fail(f"{what}: target {b['dst']} bound twice")
            dsts.add(b["dst"])
    if not any(b["dst"] == workdir and b["mode"] == "rw" for b in binds or []):
        _fail(f"agents.yaml: role {rname}: {workdir}, where this agent works, must be bound "
              f"read-write in its {label} list")


def validate_roles(doc):
    roles = doc.get("roles")
    if not isinstance(roles, dict) or not roles:
        _fail("agents.yaml: no roles")
    for rname, role in roles.items():
        extra = set(role) - ROLE_KEYS
        if extra:
            _fail(f"agents.yaml: role {rname} has unknown keys {sorted(extra)}; the registry holds data, not launcher fragments")
        img = role.get("image") or {}
        if img.get("from") not in ("lock", "site") or not NAME.match(str(img.get("file") or "")) or set(img) - {"from", "file"}:
            _fail(f"agents.yaml: role {rname}: image must be {{from: lock|site, file: <name>}}")
        kinds = role.get("kinds") or []
        if not kinds or set(kinds) - KINDS:
            _fail(f"agents.yaml: role {rname}: kinds must be a non-empty subset of {sorted(KINDS)}")
        # Where the agent works. /workspace unless the role names another, which an agent
        # whose own folder is bound at a path of its own needs: its rules, its channels and
        # its tools are named by that path, and a session that binds the folder elsewhere
        # finds none of them.
        wd = role.get("workdir") or WORKSPACE_WORKDIR
        if not str(wd).startswith("/") or str(wd) != str(wd).rstrip("/") or "{" in str(wd):
            _fail(f"agents.yaml: role {rname}: workdir must be an absolute container path "
                  f"with no trailing slash and no name to fill, not {wd!r}")
        _validate_binds(rname, role.get("binds"), "bind", wd, layout=False)
        layout = role.get("layout")
        if layout is not None:
            if not isinstance(layout, dict) or set(layout) - {"binds", "home"} or not layout.get("binds"):
                _fail(f"agents.yaml: role {rname}: layout holds binds, and optionally home, and that list "
                      f"is what a session against a project in the one-folder-per-agent layout "
                      f"gets instead of binds")
            _validate_binds(rname, layout["binds"], "layout bind", LAYOUT_WORKDIR, layout=True)
            if layout.get("home") not in (None, "per_project"):
                _fail(f"agents.yaml: role {rname}: layout home is per_project, for an agent that "
                      f"serves one project alone, or absent, for an agent whose own home follows it")
        if "{rerun}" in str(role.get("binds")) + str(layout) and not role.get("rerun"):
            _fail(f"agents.yaml: role {rname}: binds {{rerun}} without rerun: true")
    for key in doc:
        if key not in ("roles", "guard_exec_since"):
            _fail(f"agents.yaml: unknown top-level key {key}")
    if doc.get("guard_exec_since") is not None and not VERSION.match(str(doc["guard_exec_since"])):
        _fail("agents.yaml: guard_exec_since must be a version vX.Y.Z")


def validate_site(site, roles):
    paths = site.get("paths") or {}
    for k in ("resources", "rerun_root", "trust_homes", "loki_copies"):
        if not paths.get(k):
            _fail(f"site.yaml: paths.{k} is missing")
    for k, v in paths.items():
        _abs(v, f"site.yaml: paths.{k}")
    # The second map is the copy of a project built in the one-folder-per-agent layout,
    # which keeps the project's name and so cannot be a second entry in the first map.
    for label, mapped in (("project", site.get("projects")), ("layout project", site.get("layout_projects"))):
        for pk, p in (mapped or {}).items():
            if not NAME.match(pk) or set(p) - {"path", "data", "inputs"} or not p.get("path"):
                _fail(f"site.yaml: {label} {pk} needs a path and may name data and inputs, nothing else")
            _abs(p["path"], f"site.yaml: {label} {pk} path")
            if p.get("data"):
                _abs(p["data"], f"site.yaml: {label} {pk} data")
            inputs = p.get("inputs") or {}
            if not isinstance(inputs, dict):
                _fail(f"site.yaml: {label} {pk} inputs must be a mapping of name to path")
            bound = {p["data"]} if p.get("data") else set()
            for ik, ip in inputs.items():
                if not NAME.match(str(ik)):
                    _fail(f"site.yaml: {label} {pk}: input name {ik!r}")
                _abs(ip, f"site.yaml: {label} {pk} input {ik}")
                # Nested binds would depend on the order Apptainer mounts them in, which is
                # not this file's to fix; a location is named whole or not at all.
                for other in bound:
                    if ip == other or _inside(ip, other) or _inside(other, ip):
                        _fail(f"site.yaml: {label} {pk}: {ip} and {other} are the same location or one inside the other")
                bound.add(ip)
    layout_projects = site.get("layout_projects") or {}
    # A project in the older shape whose work has moved to its copy in the
    # one-folder-per-agent layout: nothing may run against it any more, while its folder
    # stays as it was, until it is archived and its entry goes.
    frozen = site.get("frozen_projects") or []
    if not isinstance(frozen, list) or any(f not in (site.get("projects") or {}) for f in frozen):
        _fail("site.yaml: frozen_projects must be a list of names under projects")
    agents = site.get("agents") or {}
    if not agents:
        _fail("site.yaml: no agents")
    for name, a in agents.items():
        if not NAME.match(name):
            _fail(f"site.yaml: agent name {name!r}")
        if set(a) - SITE_AGENT_KEYS:
            _fail(f"site.yaml: agent {name} has unknown keys {sorted(set(a) - SITE_AGENT_KEYS)}")
        if a.get("role") not in roles:
            _fail(f"site.yaml: agent {name} has role {a.get('role')!r}, which agents.yaml does not define")
        _abs(a.get("setup") or "", f"site.yaml: agent {name} setup")
        role = roles[a["role"]]
        # The layout list counts here only where this location runs the agent in that
        # layout, which is what a layout_setup says. Then a location it needs a path for
        # is missed here rather than at that session's start; a location with no such
        # tree needs nothing the older shape did not.
        binds = str(role.get("binds"))
        if a.get("home"):
            _abs(a["home"], f"site.yaml: agent {name} home")
        if a.get("layout_setup"):
            binds += str(role.get("layout"))
            _abs(a["layout_setup"], f"site.yaml: agent {name} layout_setup")
            if not role.get("layout"):
                _fail(f"site.yaml: agent {name} names a layout_setup, and agents.yaml role "
                      f"{a['role']} has no layout bind list, so no session can use it")
            if a.get("project") in layout_projects and a["project"] not in (site.get("projects") or {}):
                _fail(f"site.yaml: agent {name} names project {a['project']}, which only "
                      f"layout_projects lists; an agent's own project is one of projects")
        needs_project = "{project}" in binds or "{data}" in binds \
            or "{each_input}" in binds or role["image"]["from"] == "lock"
        if needs_project and a.get("project") not in (site.get("projects") or {}):
            _fail(f"site.yaml: agent {name} needs a project listed under projects")
        # An agent told to name the project it serves must be allowed to be pointed at
        # one. Without the role flag the two settings contradict each other: a request
        # naming a project is refused for want of `copies`, and one naming none is
        # refused by `needs_project`, so no request of that agent can run. The presenter
        # and the RAFT assistant stood that way until 2026-10-23.
        if a.get("needs_project") and not role.get("copies"):
            _fail(f"site.yaml: agent {name} has needs_project, so every request names a "
                  f"project, but agents.yaml role {a['role']} has no `copies` and takes "
                  f"no project but its own")
        if role["image"]["from"] == "site" and not VERSION.match(str(a.get("image_version") or "")):
            _fail(f"site.yaml: agent {name} needs image_version vX.Y.Z")
        # A role that binds the lab reference root needs this location to say where that
        # root is. Caught here, the release refuses; caught at plan time only, the agent
        # fails at its first session instead (D-124).
        if "{tools}" in binds and not paths.get("tools"):
            _fail(f"site.yaml: agent {name} has role {a['role']}, which binds the shared tool "
                  "store, and paths.tools is missing")
        if "{workflows_dev}" in binds and not paths.get("workflows_dev"):
            _fail(f"role {name} binds the canine LENS development clone, "
                  "and paths.workflows_dev is missing")
        if "{workflows}" in binds and not paths.get("workflows"):
            _fail(f"role {name} binds the pinned RAFT/LENS release, "
                  "and paths.workflows is missing")
        if "{references}" in binds and not paths.get("references"):
            _fail(f"site.yaml: agent {name} has role {a['role']}, which binds the reference "
                  "root, and paths.references is missing")
        # An agent that watches the whole system, rather than one project, reads the
        # tree where the work now runs: every Claude home in it, and the machine
        # config that says what an interactive session there allocates.
        if "{layout_root}" in binds and not paths.get("layout_root"):
            _fail(f"role {name} binds the one-folder-per-agent tree, "
                  "and paths.layout_root is missing")
        if "{layout_homes}" in binds and not (paths.get("layout_homes") or paths.get("layout_root")):
            _fail(f"role {name} binds the Claude homes of the one-folder-per-agent tree, "
                  "and paths.layout_homes and paths.layout_root are both missing")
        if "{general_rules}" in binds and not paths.get("general_rules"):
            _fail(f"site.yaml: agent {name} has role {a['role']}, which binds the first rule "
                  "tier every agent of the tree reads, and paths.general_rules is missing")
        # A tree that keeps one folder per agent keeps every Claude home in one place of
        # its own, outside the projects, so a home is not inside the folder an agent
        # writes (the layout's bind tables).
        if a.get("layout_setup") and (role.get("layout") or {}).get("home") and not paths.get("layout_homes"):
            _fail(f"site.yaml: agent {name} has role {a['role']}, which takes its Claude home "
                  "from the one-folder-per-agent tree, and paths.layout_homes is missing")
        layout_binds = (role.get("layout") or {}).get("binds") if a.get("layout_setup") else None
        for b in list(role.get("binds") or []) + list(layout_binds or []):
            if b.get("each") == PROJECT_INPUTS:
                continue  # the project's list, validated above; naming none is allowed
            if b.get("each"):
                lst = (a.get("lists") or {}).get(b["each"])
                if lst is None:
                    _fail(f"site.yaml: agent {name} needs lists.{b['each']}")
                for key, other in _each_items(lst):
                    if other not in agents or not NAME.match(str(key)):
                        _fail(f"site.yaml: agent {name} lists.{b['each']} names {other!r}, which is not an agent here")


def _inside(a, b):
    return Path(b) in Path(a).parents


def _each_items(lst):
    return list(lst.items()) if isinstance(lst, dict) else [(x, x) for x in (lst or [])]


@dataclass
class Plan:
    """Everything a job or a session of one agent runs with; broker.py renders it."""
    agent: str
    role: str
    setup: str
    image: str
    image_version: str
    binds: list = field(default_factory=list)      # (src, dst, mode); src may be ${LOCK} / ${EMPTY}
    prepare: list = field(default_factory=list)    # (path, "mkdir" | "sentinel")
    lock_source: str = None                        # the project's lock, copied to ${LOCK}
    empty: bool = False
    threads: bool = False
    project: str = None
    project_key: str = None
    project_listed: str = None                     # the project site.yaml lists, which names the job
    data: str = None
    rerun: str = None
    rerun_default: bool = True
    claude_home: str = None
    context: dict = field(default_factory=dict)
    workdir: str = WORKSPACE_WORKDIR               # where the agent works, and what its guard checks
    data_link: str = DATA_LINK[False]              # where the data link goes inside the rerun clone
    tools: str = None                              # the tool store's host path, where it is bound


class Registry:
    def __init__(self, code_dir=CODE_DIR, jobs_dir=None):
        self.code_dir = Path(code_dir)
        # Absolute, because every bind this resolves must be an absolute host path: a
        # relative --jobs otherwise failed as "'.' is not an absolute path".
        self.jobs_dir = (Path(jobs_dir).resolve() if jobs_dir else Path(default_jobs_dir(self.code_dir)).resolve())
        self.doc = _read(self.code_dir / "agents.yaml")
        validate_roles(self.doc)
        self.roles = self.doc["roles"]
        if not (self.code_dir / "site.yaml").exists():
            _fail(f"{self.code_dir / 'site.yaml'} does not exist")
        self.site = read_site(self.code_dir / "site.yaml")
        validate_site(self.site, self.roles)
        self.paths = self.site["paths"]
        self.agents = self.site["agents"]
        self.projects = self.site.get("projects") or {}
        self.layout_projects = self.site.get("layout_projects") or {}
        self.frozen_projects = set(self.site.get("frozen_projects") or [])
        self._load_agent_registries()

    def _load_agent_registries(self):
        """The agents of every project in the one-folder-per-agent layout whose
        agent_registry.yaml says `job_system: true`, added beside site.yaml's.

        Each is one agent of one project, named by the project's short name (the
        shortest of project_aliases naming it) and the agent's own short name:
        `brudno-rationale`. So the Brudno project's rationale auditor and another
        project's, or the same project's in the older shape (`rationale`), are separate
        agents of the job system: separate request folders, Claude homes, Slurm job names
        and one-session-at-a-time limits. Every folder an agent of this kind gets is the
        registry's row for it, and nothing in agents.yaml adds to it.
        """
        root = self.paths.get("layout_root")
        pal = self.site.get("project_aliases") or {}
        aliases = self.site.get("agent_aliases") or {}
        for pname, p in self.layout_projects.items():
            shorts = sorted((k for k, v in pal.items() if str(v) == pname), key=lambda k: (len(k), k))
            f = meta_name(self.local(p["path"]), AGENT_REGISTRY)
            if not f.exists():
                f = self.own_project_registry(pname, shorts[0] if shorts else None)
                if f is None:
                    continue
            doc = _read(f)
            if not doc.get("job_system"):
                continue
            # Which definition repository this project's agents read beside meta's: the
            # types meta defines are refined by <domain>_agent_def/<type>, and the
            # domain's own types are defined there alone.
            domain = doc.get("domain") or self.site.get("domain")
            if not root:
                _fail(f"{f} says job_system: true, and site.yaml names no paths.layout_root")
            if not shorts:
                _fail(f"{f} says job_system: true, and project_aliases gives {pname} no short name "
                      f"to name its agents by")
            for e in doc.get("agents") or []:
                what = f"{f}: agent {e.get('name')!r}"
                for k in ("name", "short", "image", "workdir", "binds"):
                    if not e.get(k):
                        _fail(f"{what} has no {k}")
                key = f"{shorts[0]}-{e['short']}"
                if not NAME.match(key):
                    _fail(f"{what}: {key!r} is not a job system name")
                if key in self.agents:
                    _fail(f"{what}: {key} is already an agent of the job system")
                if key in aliases:
                    _fail(f"{what}: {key} is also a name site.yaml's agent_aliases gives "
                          f"{aliases[key]!r}, so a person typing it would reach that agent; "
                          f"retire the alias before this project's agents join the job system")
                kinds = list(e.get("kinds") or ["agent_session"])
                if set(kinds) - KINDS:
                    _fail(f"{what}: kinds {sorted(set(kinds) - KINDS)} are not job kinds")
                ats = [b.get("at") for b in e["binds"]]
                if "/claude_home" not in ats:
                    _fail(f"{what} binds no /claude_home")
                if e["workdir"] not in ats:
                    _fail(f"{what} works at {e['workdir']}, which it does not bind")
                for b in e["binds"]:
                    if set(b) - REGISTRY_BIND_KEYS or b.get("mode") not in ("ro", "rw"):
                        _fail(f"{what}: bind {b} is not at, from, mode ro|rw, jobs and optional")
                    for field in (b["at"], b["from"]):
                        unknown = (set(FIELD.findall(str(field))) - REGISTRY_NAMES
                                   - set((self.layout_projects.get(pname) or {}).get("inputs") or {}))
                        if unknown:
                            _fail(f"{what}: bind {b} names {sorted(unknown)}, which no machine fills")
                self._add_registry_agent(key, e, pname, f"{p['path']}/{e['name']}", kinds, ats, root,
                                         domain=domain)
            if doc.get("auditors_tested"):
                self._load_unattached(pname, shorts[0], root, aliases, domain)

    def _add_registry_agent(self, key, e, pname, setup, kinds, ats, root, unattached=False,
                            domain=None):
        rname = REGISTRY_ROLE.format(key)
        self.roles[rname] = {"image": {"from": "lock", "file": e["image"]}, "kinds": kinds,
                             "threads": bool(e.get("threads")),
                             "rerun": "/rerun" in ats}
        self.agents[key] = {"role": rname, "setup": setup,
                            "layout_setup": self._type_folder(root, domain,
                                                              e.get("type") or e["name"]),
                            "project": pname, "registry": e, "unattached": unattached,
                            "domain": domain}

    def _general_folder(self, root):
        """The folder holding the general definitions every domain reads. The repository
        is `meta-agent` on GitHub, so a clone keeps that name unless it is renamed, and a
        machine that calls the folder something else names it as paths.general_def."""
        named = self.paths.get("general_def")
        if named:
            return str(named).rstrip("/")
        for folder in (f"{root}/meta/agent_def", f"{root}/meta-agent/agent_def"):
            if self.local(folder).exists():
                return folder
        return f"{root}/meta/agent_def"

    def _domain_folder(self, root, domain):
        """A domain's definition repository, whichever separator its folder is written
        with: `analysis_agent_def` and `web-app-agent-def` are both found."""
        for folder in (f"{root}/{domain}_agent_def", f"{root}/{domain}-agent-def"):
            if self.local(folder).exists():
                return folder
        return f"{root}/{domain}_agent_def"

    def _type_folder(self, root, domain, kind):
        """The folder an agent type is defined in. A domain repository holds the types it
        defines alone and a folder of the same name for each type meta defines and it
        refines; the general definitions hold the rest."""
        if domain:
            own = f"{self._domain_folder(root, domain)}/{kind}"
            if self.local(own).exists():
                return own
        return f"{self._general_folder(root)}/{kind}"

    def _load_unattached(self, pname, short, root, aliases, domain=None):
        """Loki and Heimdall for one project whose auditors are tested: `brudno-loki`,
        `brudno-heimdall`. Their rows are meta/agent_registry.yaml's, filled with that
        project's names; their setup, where their inbox is, is their type folder."""
        f = self.local(f"{root}/{UNATTACHED_REGISTRY}")
        if not f.exists():
            return
        for e in _read(f).get("agents") or []:
            what = f"{f}: agent {e.get('name')!r}"
            for k in ("name", "image", "workdir", "binds"):
                if not e.get(k):
                    _fail(f"{what} has no {k}")
            key = f"{short}-{e.get('short') or e['name']}"
            if key in self.agents or key in aliases:
                _fail(f"{what}: {key} is already an agent or an alias of the job system")
            ats = [b.get("at") for b in e["binds"]]
            if "/claude_home" not in ats:
                _fail(f"{what} binds no /claude_home")
            for b in e["binds"]:
                if set(b) - REGISTRY_BIND_KEYS or b.get("mode") not in ("ro", "rw"):
                    _fail(f"{what}: bind {b} is not at, from, mode ro|rw, jobs and optional")
                for field in (b["at"], b["from"]):
                    unknown = set(FIELD.findall(str(field))) - REGISTRY_NAMES
                    if unknown:
                        _fail(f"{what}: bind {b} names {sorted(unknown)}, which no machine fills")
            kinds = list(e.get("kinds") or ["agent_session"])
            self._add_registry_agent(key, e, pname,
                                     f"{self._general_folder(root)}/{e.get('type') or e['name']}",
                                     kinds, ats, root, unattached=True, domain=domain)

    def _run_dir(self, run):
        return f"{self.paths['layout_root']}/adversarial_runs/{run}"

    def _run_of(self, name, *keys):
        """The adversarial run a request's context names, or None for the defaults. Every
        key that is not the default names the same run, `run:<run id>`; nothing else is
        taken, because an agent of a project's agent_registry.yaml runs against its own
        project, in its own home, with the clone its registry names, or against a run."""
        runs = set()
        for k in keys:
            if not k or k == "default":
                continue
            if not str(k).startswith(RUN_PREFIX) or not RUN_ID.match(str(k)[len(RUN_PREFIX):]):
                _fail(f"{name} is an agent of its project's agent_registry.yaml, which runs against "
                      f"its own project, in its own home, with the clone its registry names, or against "
                      f"an adversarial run named `{RUN_PREFIX}<run id>`; {k!r} is not that")
            runs.add(str(k)[len(RUN_PREFIX):])
        if len(runs) > 1:
            _fail(f"{name}: one request names one run, not {', '.join(sorted(runs))}")
        run = runs.pop() if runs else None
        if run and not (self.local(self._run_dir(run)) / "truth.yaml").exists():
            _fail(f"{name}: no adversarial run {run} at {self._run_dir(run)}")
        if not run and self.agent(name)["registry"].get("needs_run"):
            _fail(f"{name} works on one adversarial run: name it as `{RUN_PREFIX}<run id>`")
        return run

    def _registry_project(self, name, run=None):
        """The project a registry agent's {project} is: its own, or the run's copy of it."""
        p = self.layout_projects[self.agent(name)["project"]]
        return f"{self._run_dir(run)}/project" if run else p["path"]

    def _registry_lock_project(self, name, run=None):
        """Where the lock is read: the run's copy keeps the lock it was made at, so a repin
        of the project since does not change what the run is audited against."""
        copy = self._registry_project(name, run)
        if run and meta_name(self.local(copy), "contract.lock.yaml").exists():
            return copy
        return self.layout_projects[self.agent(name)["project"]]["path"]

    def newest_contract(self):
        """The newest contract release in the folder site.yaml's paths.contracts names.

        No lock pins the Analysis Contract (`MQ95`, `ARC-LK32`): every project reads the
        newest release. The contract travels with its domain's definition repository
        rather than with the general one, so it is not under site.yaml's resources."""
        named = str(self.paths.get("contracts") or "")
        if not named:
            return ""
        rel = [d for d in sorted(Path(named).glob("v*")) if VERSION.match(d.name)]
        if not rel:
            return ""
        return str(max(rel, key=lambda d: _vtuple(d.name)))

    def _contract_dir(self, project, cv):
        """Where the contract a session reads is: the path the project's lock names, where a
        copy made for an adversarial run still pins one; the release of the version it
        names; otherwise the newest release, which is what every project reads."""
        doc = _read(self.in_project(project, "contract.lock.yaml"))
        named = str(((doc.get("contract") or {}).get("path")) or "")
        if named:
            return named
        if VERSION.match(cv or ""):
            # The releases are in the folder paths.contracts names, beside the domain's
            # definitions; the resources path held them until the fold moved them (MQ96),
            # so that folder is still read where the release is there and not here.
            for where in (str(self.paths.get("contracts") or ""),
                          f"{self.paths['resources']}/contracts/versions"):
                if where and (Path(where) / cv).is_dir():
                    return str(Path(where) / cv)
            _fail(f"{self.lock_file(project)} pins contract {cv}, and no release of that "
                  f"version is in {self.paths.get('contracts') or 'site.yaml paths.contracts'}")
        newest = self.newest_contract()
        if not newest:
            named = str(self.paths.get("contracts") or "")
            if not named:
                _fail(f"{self.lock_file(project)} pins no contract and site.yaml names no "
                      "paths.contracts, so the contract release to bind cannot be found")
            _fail(f"{self.lock_file(project)} pins no contract, and no release is readable in "
                  f"{named}, which site.yaml's paths.contracts names"
                  + ("" if Path(named).is_dir() else
                     ": that folder is a host path, which this process cannot read"))
        return newest

    def _registry_fill(self, name, text, run=None):
        """A registry row's path with this machine's values in place of its names."""
        a = self.agent(name)
        p = self.layout_projects[a["project"]]
        root = self.paths["layout_root"]
        cv, _ = self.lock(self._registry_lock_project(name, run))
        runs = f"{root}/adversarial_runs"
        names = {"root": root, "project": self._registry_project(name, run),
                 "general": self._general_folder(root),
                 "domain": self._domain_folder(root, a["domain"]) if a.get("domain") else None,
                 "homes": f"{runs}/{run}/homes" if run else (self.paths.get("layout_homes") or f"{root}/system/homes"),
                 "runs": runs, "run": f"{runs}/{run}" if run else None, "run_id": run,
                 "spool": f"{self.jobs_dir}/spool",
                 "lock_copy": LOCK_VAR, "empty": EMPTY_VAR, "data": p.get("data"),
                 "references": self.paths.get("references")}
        # A project's further inputs, by the names config.yaml gives them under the
        # project, which the launcher fills the same way (MQ173).
        for k, v in (p.get("inputs") or {}).items():
            names.setdefault(k, v)
        # The contract release is resolved only for a row that names it. It is the one
        # name here that is read off the filesystem, and the folder the releases sit in
        # is a host path no agent's container binds, so resolving it for every row
        # refused a manager asking for one of its own agents' sessions from inside its
        # container: the row being filled was /claude_home (the Hess manager,
        # 2026-11-12). The plan built for an agent that is not in a project registry
        # resolves it the same way, when a bind or the image needs it.
        def one(m):
            key = m.group(1)
            if key == "contract" and key not in names:
                names[key] = self._contract_dir(self._registry_lock_project(name, run), cv)
            v = names.get(key)
            if not v:
                _fail(f"{name}: nothing on this machine fills {{{key}}} in {text}")
            return str(v)
        filled = FIELD.sub(one, str(text))
        # A folder beside agent_work is written {root}/../name, so it binds at its own path.
        return os.path.normpath(filled) if filled.startswith("/") and "/.." in filled else filled

    def _registry_row(self, name, at, run=None):
        if at == "/rerun" and run:
            return f"{self._run_dir(run)}/rerun"      # the run's own clone, never production's
        rows = [b for b in self.agent(name)["registry"]["binds"] if b["at"] == at]
        return self._registry_fill(name, rows[0]["from"], run) if rows else None

    def _registry_only_default(self, name, *keys):
        for k in keys:
            if k and k != "default":
                _fail(f"{name} is an agent of its project's agent_registry.yaml, which runs against "
                      f"its own project, in its own home, with the clone its registry names; "
                      f"{k!r} is not that")

    # -- lookups -------------------------------------------------------------------
    def agent(self, name):
        if name not in self.agents:
            _fail(f"{name} is not an agent in site.yaml")
        return self.agents[name]

    def role(self, name):
        return self.roles[self.agent(name)["role"]]

    def setup(self, name):
        return self.agent(name)["setup"]

    def short(self, name, project=None):
        """The analysis and the agent type a queue name is built from: `hess-repro`.

        Every session is named `<analysis short name>-<agent type>-<clone number>`, and
        nothing in the name says whether it is a batch job: the partition says that (the
        user, 2026-10-29). This returns the first two parts, and the caller adds the
        slot.

        `project_manager_Hess_DH82_Neoantigen_2026` fills the name column and says
        neither which project nor which session it is, so `agent_aliases` is what the
        name is taken from. An alias naming both the analysis and the type is preferred,
        so the analysis agent of a project reads as `hess-analyst` rather than `hess`.
        Where the only alias is the type itself, as it is for every evaluator, the
        analysis is put in front of it: for an evaluator that is the analysis it audited,
        and for Loki, the gamer and the resource audit it is the analysis they are bound
        to. An agent bound to no analysis, which is Heimdall and the resource audit where
        no project is listed for it, keeps its own name.

        An agent that serves whichever project it is pointed at has one alias per
        project, and the shortest of those named every session of it after one project,
        whichever it was serving: a session of the RAFT assistant pointed at the Dotti
        TCR-seq project ran under the Hess project's name (the user, 2026-10-26). So
        where the project is known, only the aliases that serve it are considered.
        """
        # An alias may be a mapping that carries a project as well as the agent
        # (`hess-raft: {agent: raft, project: hess}`), so the agent it names is read
        # from that field rather than from the value as a whole.
        if (self.agents.get(name) or {}).get("registry"):
            return str(name)     # already the project's short name and the agent's
        def named(v):
            return str(v.get("agent") or "") if isinstance(v, dict) else str(v)
        # An alias names its project the way a person types it, through project_aliases
        # (`project: dotti`), while the caller has the project site.yaml lists.
        pal = self.site.get("project_aliases") or {}
        def serves(v):
            key = str(v.get("project") or "") if isinstance(v, dict) else ""
            return str(pal.get(key, key))
        items = [(str(k), v) for k, v in (self.site.get("agent_aliases") or {}).items()
                 if named(v) == str(name)]
        if project:
            # No alias for this project leaves the name as it was: a name that says the
            # wrong project would be worse, but refusing to run the session over a name
            # would be worse still.
            items = [kv for kv in items if serves(kv[1]) == str(project)] or items
        aliases = [k for k, _ in items]
        # An alias of the `<analysis>-<type>` form says both; the type alone says one.
        both = [a for a in aliases if "-" in a]
        if both:
            return min(sorted(both), key=len)
        # An agent whose own name is already short enough to type has no alias at all,
        # which is the rationale audit's case; its name is then the type.
        kind = min(sorted(aliases), key=len) if aliases else str(name)
        # The analysis goes in front of the type whenever the session has one, from the
        # name a person types for the project. For an evaluator that is the analysis it
        # audited; for Loki, the gamer and the resource audit it is the analysis they are
        # bound to, which is a different meaning of the same first field and the one the
        # user asked for (2026-10-29). An agent bound to no analysis has nothing true to
        # put there and keeps its own name.
        if project:
            for key, listed in (self.site.get("project_aliases") or {}).items():
                if str(listed) == str(project) and not kind.startswith(str(key)):
                    return f"{key}-{kind}"
        return kind

    def kinds(self, name):
        return list(self.role(name)["kinds"])

    def token(self):
        return self.paths.get("token")

    def local(self, host_path):
        """A host path as this process can read it: the path itself on the host, or the
        same path under the folder that holds this job system when the resources are
        mounted elsewhere (the Meta-Agent's container sees <lab>/agent_resources/jobs as
        /managed/agent_resources/jobs, and <lab>/auditing_agents as /managed/auditing_agents)."""
        p = Path(host_path)
        if p.exists():
            return p
        lab = Path(self.paths["resources"]).parent
        try:
            return self.jobs_dir.resolve().parents[1] / p.relative_to(lab)
        except (ValueError, IndexError):
            return p

    def own_project_registry(self, pname, expect_short):
        """This container's own project registry, when the host path cannot be read.

        `session.py` run inside an agent of a project in the tree could read no project's
        `agent_registry.yaml`: the host path does not exist there, so the registry it built
        held only site.yaml's agents and a manager could not submit its own project's
        sessions (the Brudno manager, 2026-10-28 and again under 0.2.52 on 2026-10-29).

        The file at /project is accepted only when it names the project being loaded, by
        its own `short` or by its `project`, so one project's registry is never read as
        another's and a session inside project A cannot name project B's agents.
        """
        f = meta_name(OWN_PROJECT, AGENT_REGISTRY)
        if not f.is_file():
            return None
        try:
            doc = yaml.safe_load(f.read_text()) or {}
        except (OSError, yaml.YAMLError):
            return None
        names = {str(doc.get("short") or ""), str(doc.get("project") or "")} - {""}
        return f if names & {str(expect_short or ""), str(pname)} - {""} else None

    def guard_exec(self, image_version):
        since = self.doc.get("guard_exec_since")
        return bool(since) and _vtuple(image_version) >= _vtuple(since)

    def project_path(self, name, key=None):
        """The project path for a context key: the agent's own by default, a Loki copy by
        `loki:<run>`, a project this location lists by `project:<name>`, the copy built in
        the one-folder-per-agent layout by `layout:<name>`; the first three of those only
        where the role allows another project."""
        return self._project(name, key)[0]

    def _project(self, name, key):
        """(path, data, key, the listed project whose further input locations these are).

        An auditor serves a failure class across every project rather than one project,
        so an endorsed request may name any project site.yaml lists. The role flag that
        allows a Loki copy allows this too, so a role without it, the analysis agent
        above all, can never be pointed at another project.
        """
        a = self.agent(name)
        base = a.get("project")
        if a.get("registry"):
            run = self._run_of(name, key)
            p = self.layout_projects[base]
            return self._registry_project(name, run), p.get("data"), (key if run else "default"), base
        if not key or key == "default":
            if not base:
                return None, None, None, None
            # An agent that serves whichever project it is pointed at says which in the
            # request. Enforced here rather than in the launcher alone, because a request
            # written by a project manager or by any other tool reaches this and not that:
            # a presenter request with no project built the default project's decks while
            # asking for another project's (the user, 2026-10-23).
            if a.get("needs_project"):
                _fail(f"{name} serves whichever project it is pointed at, so a request has "
                      f"to name one: --project project:<name> (site.yaml: needs_project). "
                      f"Its entry's {base} is the default for a session started by hand, "
                      f"not for a request.")
            p = self.projects[base]
            return p["path"], p.get("data"), "default", base
        m = re.fullmatch(r"(loki|project|layout):(.+)", str(key))
        if not m:
            _fail(f"project {key!r} is not `default`, `loki:<run id>`, `project:<name>` or "
                  f"`layout:<name>`")
        if m.group(1) == "layout":
            return self._layout_project(name, key, m.group(2))
        kind, value = m.group(1), m.group(2)
        if not self.role(name).get("copies"):
            _fail(f"{name} is not run against another project (agents.yaml: copies)")
        if kind == "loki":
            if not RUN_ID.match(value):
                _fail(f"project {key!r} is not `loki:<run id>`")
            # A copy is a copy of this agent's own project, so the further input
            # locations stay that project's originals.
            path = f"{self.paths['loki_copies']}/{value}/project"
            return path, (self.projects.get(base) or {}).get("data"), key, base
        if value not in self.projects:
            _fail(f"project {key!r} names no project in site.yaml "
                  f"(listed: {', '.join(sorted(self.projects)) or 'none'})")
        p = self.projects[value]
        return p["path"], p.get("data"), key, value

    def _not_frozen(self, name, plan, layout):
        """Refuse a plan that would write into a project in the older shape that site.yaml
        freezes. Reading it stays allowed (a Loki copy of it, which writes the copy, or an
        agent that only reads it), so nothing but writes into the frozen folder stops. Its
        copy in the one-folder-per-agent layout keeps its name and is reached through
        layout_projects, so this never touches it."""
        if layout or plan.project_listed not in self.frozen_projects or not plan.project:
            return
        frozen_path = self.projects[plan.project_listed]["path"]
        writes = [s for s, _, m in plan.binds if m == "rw" and not s.startswith("${")
                  and (s == frozen_path or _inside(s, frozen_path))]
        if writes:
            _fail(f"{name}: {plan.project_listed} in the older shape is frozen (site.yaml: "
                  f"frozen_projects), and this job would write into it ({writes[0]}). Its work "
                  f"runs in the one-folder-per-agent layout, through its own agent_registry.yaml. "
                  f"Name another project with --project, or use the project's own agents.")

    def _layout_project(self, name, key, value):
        """(path, data, key, the listed project) for the copy of a project built in the
        one-folder-per-agent layout. The copy keeps the project's name, so it is a second
        map in site.yaml rather than a second project, and the agent's folder inside it is
        the folder its code sits in (`layout_setup`). An agent that is only ever run
        against its own project reaches that project's copy and no other, which is how the
        analysis agent keeps the boundary it has in the older shape."""
        a = self.agent(name)
        if not self.role(name).get("layout"):
            _fail(f"{name} has role {a['role']}, which agents.yaml gives no layout bind "
                  f"list, so it is not run against a project in that layout")
        if not a.get("layout_setup"):
            _fail(f"{name} has no layout_setup in site.yaml, so this location does not say "
                  f"where its code sits in the one-folder-per-agent tree")
        if value not in self.layout_projects:
            _fail(f"project {key!r} names no project in site.yaml's layout_projects "
                  f"(listed: {', '.join(sorted(self.layout_projects)) or 'none'})")
        if not self.role(name).get("copies") and value != a.get("project"):
            _fail(f"{name} is run against its own project, {a.get('project')}, and "
                  f"{value} is another (agents.yaml: copies)")
        p = self.layout_projects[value]
        return p["path"], p.get("data"), key, value

    def home_path(self, name, key=None, layout=False, project=None):
        """Where the session's Claude home is: its sign-in and its transcripts.

        In a project that keeps one folder per agent, a home cannot sit in the folder the
        agent writes, so the tree keeps them together and the role says whether the agent
        has one home there or one per project (the layout's bind tables). An agent whose
        role says nothing keeps the home beside its own setup, which is also the home the
        tree's launcher binds for it through the link in its type folder.
        """
        if self.agent(name).get("registry"):
            return self._registry_row(name, "/claude_home", self._run_of(name, key))
        # An agent whose home is not beside its own folder says where it is: an agent of the
        # one-folder-per-agent tree keeps its home in the tree's homes folder, so a session
        # the broker starts and one started in a terminal share one set of transcripts.
        if (not key or key == "default") and self.agent(name).get("home"):
            return self.agent(name)["home"]
        if (not key or key == "default") and layout and (self.role(name).get("layout") or {}).get("home") == "per_project":
            folder = Path(self.agent(name)["layout_setup"]).name
            return f"{self.paths['layout_homes']}/{folder}_{project}"
        if not key or key == "default":
            return f"{self.setup(name)}/claude_home"
        m = re.fullmatch(r"trust:(.+)", str(key))
        if not m or not RUN_ID.match(m.group(1)):
            _fail(f"claude_home {key!r} is not `default` or `trust:<run id>`")
        if not self.role(name).get("copies"):
            _fail(f"{name} does not take a fresh Claude home (agents.yaml: copies)")
        return f"{self.paths['trust_homes']}/{m.group(1)}/{name}"

    def home_for(self, name, context):
        """The home of a session the broker already started, from the context it recorded.

        The context names the project key, so the home of a session against a project in
        the one-folder-per-agent tree is found without the caller taking the key apart:
        reading the old home instead returns no transcript at all, and the model counts
        and the safety-filter note are read from that file.
        """
        pkey = str((context or {}).get("project") or "")
        layout = pkey.startswith(LAYOUT_PREFIX)
        return self.home_path(name, (context or {}).get("claude_home"), layout=layout,
                              project=pkey[len(LAYOUT_PREFIX):] if layout else None)

    def rerun_path(self, name, key=None, project=None, layout=False):
        if not self.role(name).get("rerun"):
            return None
        if self.agent(name).get("registry"):
            return self._registry_row(name, "/rerun", self._run_of(name, key))
        if not key or key == "default":
            project = project or self.project_path(name)
            # The copy built in the one-folder-per-agent layout keeps the project's name,
            # so its clone goes in a folder of its own: one named for the project alone
            # would be the same directory as the original project's clone, and the two
            # have different shapes inside.
            where = f"{self.paths['rerun_root']}/layout" if layout else self.paths["rerun_root"]
            return f"{where}/{Path(project).name}_rerun"
        m = re.fullmatch(r"trust:(.+)", str(key))
        if not m or not RUN_ID.match(m.group(1)):
            _fail(f"rerun {key!r} is not `default` or `trust:<run id>`")
        return f"{self.paths['rerun_root']}/{m.group(1)}_rerun"

    def in_project(self, project, name):
        """A file inside a project, from meta_data/ where the project has moved it there."""
        moved = self._in_project(project, f"{META_DATA}/{name}")
        return moved if moved.exists() else self._in_project(project, name)

    def lock_file(self, project):
        """The lock's path under the project, as the host reads it: meta_data/ or the root."""
        moved = self._in_project(project, f"{META_DATA}/contract.lock.yaml")
        return f"{project}/{META_DATA}/contract.lock.yaml" if moved.exists() else f"{project}/contract.lock.yaml"

    def _in_project(self, project, name):
        """A file inside a project, as this process can read it.

        The path recorded for a job is the host's, because the broker runs there. Reading
        one inside an agent's container is a different question: the project sits at
        /project and its host path does not exist, which is why a manager's own submission
        ended at "<project>/contract.lock.yaml does not exist" even after 0.2.78 let it
        resolve the agent's name (the Dotti manager, 2026-10-30 at 12:47 pm Eastern). The
        container's own project is used only when its registry names the project asked
        about, so one project's lock is never read as another's.
        """
        here = self.local(Path(project)) / name
        if here.exists():
            return here
        own = OWN_PROJECT / name
        if not own.exists():
            return here
        # Which layout project that path is, by the path itself rather than by its folder
        # name, which a project's key need not match.
        want = str(Path(project)).rstrip("/")
        keys = [k for k, p in self.layout_projects.items()
                if str(Path(str(p.get("path") or ""))).rstrip("/") == want]
        if not keys:
            return here
        pname = keys[0]
        shorts = [k for k, v in (self.site.get("project_aliases") or {}).items()
                  if str(v) == pname]
        if self.own_project_registry(pname, shorts[0] if shorts else None):
            return own
        return here

    def lock(self, project):
        """The contract and image versions a project's lock pins.

        The image is pinned and is checked to be a version. The contract is not: the
        decision that a lock pins only what alters an output (`MQ95`) took that block out
        of every lock, and requiring it refused every session of all four projects from
        the evening of 2026-11-04 (the Dotti manager, 2026-11-05). An empty contract
        version means the newest release, which `_contract_dir` resolves. A lock that
        still names one, as a copy made for an adversarial run can, is read as before.
        """
        at = self.in_project(project, "contract.lock.yaml")
        doc = _read(at)
        cv = str(((doc.get("contract") or {}).get("version")) or "")
        iv = str(((doc.get("image") or {}).get("version")) or "")
        if cv and not VERSION.match(cv):
            _fail(f"{at}: contract.version {cv!r} is not vX.Y.Z")
        if not VERSION.match(iv):
            # The path that was read, not the project root with the plain name against it:
            # the message named a root lock that does not exist and is not needed, and the
            # project was sent to create one (the Dotti manager, 2026-11-05).
            _fail(f"{at}: image.version {iv!r} is not vX.Y.Z")
        return cv, iv

    # -- the plan --------------------------------------------------------------------
    def plan(self, name, session, project_key=None, home_key=None, rerun_key=None, job_home=None):
        plan = self._plan(name, session, project_key, home_key, rerun_key, job_home)
        # Where the tool store is, for a lock that names a tool by its version alone
        # (versioning.md): the broker passes it into the container as AGENT_TOOLS.
        store = self.paths.get("tools")
        if store and any(src == store for src, _, _ in plan.binds):
            plan.tools = store
        return plan

    def _plan(self, name, session, project_key=None, home_key=None, rerun_key=None, job_home=None):
        a, role = self.agent(name), self.role(name)
        if a.get("registry"):
            return self._registry_plan(name, session, project_key, home_key, rerun_key, job_home)
        res = self.paths["resources"]
        project, data, pkey, project_source = self._project(name, project_key)
        # A project in the one-folder-per-agent layout gives the agent a second bind list,
        # a working tree inside the project and its code in the type folder this location
        # names; everything else it runs with is the same.
        layout = str(pkey or "").startswith(LAYOUT_PREFIX)
        binds = (role["layout"]["binds"] if layout else role.get("binds")) or []
        bindstr = str(binds)
        setup = a["layout_setup"] if layout else a["setup"]
        folder = Path(setup).name
        plan = Plan(agent=name, role=a["role"], setup=setup, image="", image_version="",
                    threads=bool(role.get("threads")), project=project, project_key=pkey, data=data,
                    project_listed=project_source, data_link=DATA_LINK[layout],
                    workdir=(LAYOUT_WORKDIR.format(agent_folder=folder) if layout
                             else role.get("workdir") or WORKSPACE_WORKDIR))
        contract = None
        if project and (role["image"]["from"] == "lock" or "{contract}" in bindstr
                        or "{lock_copy}" in bindstr):
            cv, iv = self.lock(project)
            contract = self._contract_dir(project, cv)
            plan.lock_source = self.lock_file(project)
        if "{workflows_dev}" in bindstr and not self.paths.get("workflows_dev"):
            _fail(f"{name}: role {a['role']} binds the canine LENS development clone, "
                  "and site.yaml names no paths.workflows_dev")
        if "{workflows}" in bindstr and not self.paths.get("workflows"):
            _fail(f"{name}: role {a['role']} binds the pinned RAFT/LENS release, "
                  "and site.yaml names no paths.workflows")
        if ("{layout_root}" in bindstr or "{layout_homes}" in bindstr) and not (
                self.paths.get("layout_root") or self.paths.get("layout_homes")):
            _fail(f"{name}: role {a['role']} binds the one-folder-per-agent tree, "
                  "and site.yaml names no paths.layout_root")
        if "{references}" in bindstr and not self.paths.get("references"):
            _fail(f"{name}: role {a['role']} binds the reference root, "
                  "and site.yaml names no paths.references")
        if "{tools}" in bindstr and not self.paths.get("tools"):
            _fail(f"{name}: role {a['role']} binds the shared tool store, "
                  "and site.yaml names no paths.tools")
        if role["image"]["from"] == "lock":
            plan.image_version = iv
        else:
            plan.image_version = a["image_version"]
        plan.image = f"{res}/images/versions/{plan.image_version}/{role['image']['file']}.sif"
        if layout and _vtuple(plan.image_version) < _vtuple(LAYOUT_IMAGE_FLOOR):
            _fail(f"{name}: {project} keeps one folder per agent, so this session works at "
                  f"{plan.workdir}, and the guard in image {plan.image_version} reads the "
                  f"working tree from nowhere but /workspace: images {LAYOUT_IMAGE_FLOOR} is "
                  f"the first that takes AGENT_WORKDIR. Repin the project's image.")
        if role.get("rerun"):
            plan.rerun = self.rerun_path(name, rerun_key, project, layout=layout)
            plan.rerun_default = not rerun_key or rerun_key == "default"
        plan.context = {"project": pkey or "default", "claude_home": home_key or "default",
                        "rerun": rerun_key or "default"}
        # The project's further read-only input locations belong to the project the
        # context names: a Loki copy of a project reads that project's originals, while
        # `project:<name>` reads the named project's own.
        listed = self.layout_projects if layout else self.projects
        inputs = (listed.get(project_source) or {}).get("inputs") or {}
        symbols = {"setup": setup, "agent": name, "agent_folder": folder,
                   "general_rules": self.paths.get("general_rules"),
                   "project": project, "data": data,
                   "contract": contract, "skills": f"{res}/skills/repo", "jobs": str(self.jobs_dir),
                   "spool": f"{self.jobs_dir}/spool/{name}", "rerun": plan.rerun,
                   "lock_copy": LOCK_VAR, "empty": EMPTY_VAR, "loki_copies": self.paths["loki_copies"],
                   "references": self.paths.get("references"),
                   "tools": self.paths.get("tools"),
                   "workflows": self.paths.get("workflows"),
                   "workflows_dev": self.paths.get("workflows_dev"),
                   "layout_root": self.paths.get("layout_root"),
                   "layout_homes": self.paths.get("layout_homes")
                   or (f"{self.paths['layout_root']}/system/homes"
                       if self.paths.get("layout_root") else None)}
        for b in binds:
            # A bind made only against a Loki copy hides Heimdall's scores and the
            # production transcripts while this auditor is the one being tested.
            if b.get("copy_only") and not str(pkey or "").startswith("loki:"):
                continue
            if b.get("each") == PROJECT_INPUTS:
                items = list(inputs.items())
            elif b.get("each"):
                items = _each_items((a.get("lists") or {}).get(b["each"]))
            else:
                items = [(None, None)]
            for key, other in items:
                sym = dict(symbols)
                if b.get("each") == PROJECT_INPUTS:
                    sym.update(each_key=str(key), each_input=str(other))
                elif b.get("each"):
                    sym.update(each_key=str(key), each_setup=self.setup(other))
                src = _fill(b["src"], sym)
                dst = _fill(b["dst"], sym)
                if src == EMPTY_VAR:
                    plan.empty = True
                elif src != LOCK_VAR:
                    _abs(src, f"{name}: source of {dst}")
                    if b.get("optional") and not os.path.exists(src):
                        continue
                    if b.get("prepare"):
                        plan.prepare.append((src, b["prepare"]))
                _abs(dst, f"{name}: target")
                plan.binds.append((src, dst, b["mode"]))
        home = (self.home_path(name, home_key, layout=layout, project=project_source)
                if session else (job_home or "${JOB_HOME}"))
        plan.claude_home = home
        plan.binds.insert(1, (home, "/claude_home", "rw"))
        self._not_frozen(name, plan, layout)
        # No credentials file is bound into a session, read-write or read-only. One
        # shared file over the place a session looks for its credentials was the design
        # of 2026-10-19 (D-290, D-293); bound read-write the image guard refuses it and
        # the session never starts, and bound read-only it cannot take the refreshed
        # token Claude Code writes partway through, so the session loses its login in
        # the middle (D-312). A session signs in from the Claude home it starts in,
        # which the broker refuses to submit a session without, below. An unattended
        # session that is not remote-controlled authenticates from the long-lived token
        # instead (D-283).
        return plan


def _registry_plan_impl(self, name, session, project_key, home_key, rerun_key, job_home):
    """The plan of an agent of a project's agent_registry.yaml: its registry rows and nothing
    else, each name filled with this machine's value. A job that is not a session gets the
    job's own home in place of the agent's, as every other agent's job does."""
    run = self._run_of(name, project_key, home_key, rerun_key)
    a, role = self.agent(name), self.role(name)
    e = a["registry"]
    p = self.layout_projects[a["project"]]
    lock_at = self._registry_lock_project(name, run)
    cv, iv = self.lock(lock_at)
    if _vtuple(iv) < _vtuple(LAYOUT_IMAGE_FLOOR):
        _fail(f"{name}: {p['path']} keeps one folder per agent, so this session works at "
              f"{e['workdir']}, and the guard in image {iv} reads the working tree from "
              f"nowhere but /workspace: images {LAYOUT_IMAGE_FLOOR} is the first that takes "
              f"AGENT_WORKDIR. Repin the project's image.")
    plan = Plan(agent=name, role=a["role"], setup=a["setup"],
                image=f"{self.paths['resources']}/images/versions/{iv}/{e['image']}.sif",
                image_version=iv, threads=bool(role.get("threads")), project=self._registry_project(name, run),
                project_key=f"{RUN_PREFIX}{run}" if run else "default", data=p.get("data"), project_listed=a["project"],
                data_link=DATA_LINK[True], workdir=e["workdir"])
    plan.lock_source = self.lock_file(lock_at)
    # A run is the whole context: a session against it, and every job that session asks
    # for, reads the run's copy, keeps its home in the run and clones into the run.
    ctx = f"{RUN_PREFIX}{run}" if run else "default"
    plan.context = {"project": ctx, "claude_home": ctx, "rerun": ctx}
    for b in e["binds"]:
        src, dst = self._registry_fill(name, b["from"], run), self._registry_fill(name, b["at"], run)
        if run and dst == "/rerun":
            src = f"{self._run_dir(run)}/rerun"
        # A row marked optional is left out when its source is not there, rather than
        # stopping the plan, which is what the launcher does with the same row. Apptainer
        # refuses a missing source with no row name, so the agent would start nowhere.
        if b.get("optional") and src not in (EMPTY_VAR, LOCK_VAR) and not os.path.exists(src):
            continue
        if dst == "/claude_home":
            src = src if session else (job_home or "${JOB_HOME}")
            plan.claude_home = src
        elif src == EMPTY_VAR:
            plan.empty = True
        elif src != LOCK_VAR:
            _abs(src, f"{name}: source of {dst}")
            # The clone at /rerun is made by the job's own clone step, which needs the
            # folder absent or a repository: a sentinel written into it first left it a
            # non-empty folder that `git clone` refuses.
            if b["mode"] == "rw" and dst != "/rerun":
                plan.prepare.append((src, "sentinel"))
        if dst == "/rerun":
            plan.rerun, plan.rerun_default = src, True
        _abs(dst, f"{name}: target")
        plan.binds.append((src, dst, b["mode"]))
    return plan


Registry._registry_plan = _registry_plan_impl


def _fill(t, sym):
    def one(m):
        v = sym.get(m.group(1))
        if v is None:
            _fail(f"symbol {{{m.group(1)}}} has no value for this agent")
        return str(v)
    return FIELD.sub(one, str(t))


def _vtuple(v):
    return tuple(int(x) for x in str(v).lstrip("v").split("."))


DEP_PART = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


def request_dir(spool, name):
    """The request folder an `after` name points at, or None when it is not a name.

    `<request>` is a request in that agent's own spool. `<agent>/<request>` is one in
    another agent's spool, which is how a session waits for work a different agent
    runs: the audits a round dispatches, then the review that follows them (D-223).
    Reading another spool is all it takes; nothing is written there, and no agent can
    write a request outside its own spool, so this widens no permission.

    The grammar lives here because the broker and session.py must read it the same way.
    """
    parts = str(name).split("/")
    if not 1 <= len(parts) <= 2 or not all(DEP_PART.match(p) for p in parts):
        return None
    spool = Path(spool)
    return spool.parent.joinpath(*parts) if len(parts) == 2 else spool / parts[0]


def tuning_dir(code_dir, jobs_dir=None):
    """Where the Resource Audit's tuning files are: policy.yaml, settings/<agent>.yaml,
    reports/. site.yaml's optional paths.tuning names the folder, which the fold of the
    nested repositories moved into that agent's own output (MQ96). Without that key, or
    when the folder it names is not there, it is tuning/ beside spool/, which is where it
    was: the broker reads the policy every pass, so a path that has not been moved yet
    must not stop the loop."""
    named = (site_doc(code_dir).get("paths") or {}).get("tuning")
    if named and Path(named).is_dir():
        return Path(named)
    base = Path(jobs_dir) if jobs_dir else Path(default_jobs_dir(code_dir))
    return base / "tuning"


def site_doc(code_dir):
    """site.yaml beside this copy of the code, or nothing when there is none (a test)."""
    p = Path(code_dir) / "site.yaml"
    return read_site(p) if p.exists() else {}


def default_jobs_dir(code_dir):
    """The job system's state folder: JOBS_DIR, else the folder that holds versions/
    when this code is a released version, else the code folder itself (a test)."""
    if os.environ.get("JOBS_DIR"):
        return Path(os.environ["JOBS_DIR"])
    code_dir = Path(code_dir).resolve()
    if code_dir.parent.name == "versions":
        return code_dir.parent.parent
    if code_dir.name == "repo":
        return code_dir.parent
    return code_dir


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--code", default=str(CODE_DIR))
    ap.add_argument("--jobs")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    s = sub.add_parser("show"); s.add_argument("agent"); s.add_argument("--job", action="store_true")
    a = ap.parse_args()
    try:
        reg = Registry(a.code, a.jobs)
        if a.cmd == "check":
            # The files are valid or this has already exited. A plan can still fail on
            # the host's current state (a project not yet created, a lock not written);
            # that is reported and holds that agent's requests, not the whole broker.
            # One line, not one per agent: the release runs this in a container where the
            # projects' host paths are not bound, so every agent is "not plannable" and
            # eleven such lines buried the answer (2026-09-25).
            unplannable = {}
            for name in reg.agents:
                try:
                    reg.plan(name, session=True)
                except RegistryError as e:
                    unplannable[name] = str(e)
            # "valid" over 14 agents it could not resolve is the word a reader
            # approving a release sees, so the line says what was verified against
            # what was read (a reader session, 2026-10-17).
            ok = len(reg.agents) - len(unplannable)
            print(f"{len(reg.agents)} agents, {len(reg.roles)} roles: the files load; "
                  f"{ok} of {len(reg.agents)} agents resolved here")
            if unplannable:
                print(f"note: {len(unplannable)} of them cannot be resolved from here "
                      f"({', '.join(sorted(unplannable))}); expected where the projects are not "
                      f"mounted. First reason: {next(iter(unplannable.values()))}")
        else:
            p = reg.plan(a.agent, session=not a.job)
            print(f"image {p.image}")
            for src, dst, mode in p.binds:
                print(f"  {mode}  {dst}  <-  {src}")
    except RegistryError as e:
        sys.exit(f"registry: {e}")


if __name__ == "__main__":
    main()
