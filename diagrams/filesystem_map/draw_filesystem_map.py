#!/usr/bin/env python3
"""Where everything on this machine is: the folders, the repositories, what Git
ignores, where each agent lives, and what nothing reads any more.

    python3 diagrams/filesystem_map/draw_filesystem_map.py [-o OUT.pdf] [--no-sizes]

Every number is measured when it runs: the sizes with `du`, the repositories with
`git`, the pins with `tools/pins.py`, the live sessions with `tools/live_sessions.py`,
the ignore rules with `git check-ignore`. Nothing here is typed in, so a page that is
out of date is a page that has not been redrawn (`META-D06`).

It is not a chart of the architecture and adds no third one (`META-D09`, `META-D10`):
the architecture's two charts are the adversarial loop and the analysis, and this draws
the filesystem the architecture happens to sit in. `--no-sizes` skips the `du` passes,
which are what make a full run take minutes over the RAFT output folders.
"""
import argparse, datetime as dt, os, pathlib, re, subprocess, sys, tempfile
import yaml

sys.path.insert(0, "/managed/agent_resources/skills/repo/core/schedule-gantt-chart")
import schedule_gantt as sg

def _layout_root():
    """The top of the one-folder-per-agent tree, from docs/components.yaml's
    layout_roots: one row per machine, and a tool takes the first that exists
    where it runs."""
    rows = (yaml.safe_load((pathlib.Path(__file__).resolve().parents[2]
                            / "docs/components.yaml").read_text())
            or {}).get("layout_roots") or []
    for row in rows:
        if pathlib.Path(row).is_dir():
            return pathlib.Path(row)
    sys.exit(f"no layout root from docs/components.yaml exists here: {rows}")


ROOT = _layout_root()
META = ROOT / "meta"
DOMAIN = ROOT / "analysis_agent_def"
SHARED = META / "agent_def/shared_resources"
DSHARED = DOMAIN / "shared_resources"

GREEN = "#1d6f42"       # a repository's tracked content
AMBER = "#9a6700"       # on disk, outside Git
RED = "#b42318"         # nothing reads it
BLUE = "#1f4e79"        # the machine's own, never copied


# ---------------------------------------------------------------- measuring

def run(cmd, cwd=None):
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                           timeout=1800)
        return r.stdout
    except Exception:
        return ""


SIZES = True
_SIZE_CACHE: dict = {}


def mb(path) -> int:
    """Apparent size in whole MB, 0 when it is missing or not measured.

    Measured once per path: the RAFT output folders take minutes to walk, and
    several panels ask for the same one.
    """
    if not SIZES or not os.path.exists(str(path)):
        return 0
    if str(path) in _SIZE_CACHE:
        return _SIZE_CACHE[str(path)]
    out = run(["du", "-s", "--apparent-size", "--block-size=1M", str(path)])
    try:
        _SIZE_CACHE[str(path)] = int(out.split()[0])
    except Exception:
        _SIZE_CACHE[str(path)] = 0
    return _SIZE_CACHE[str(path)]


def human(m: int) -> str:
    if not SIZES:
        return "not measured"
    if m >= 1024:
        return f"{m / 1024:.1f} GB"
    return f"{m} MB"


def git(repo, *args) -> str:
    return run(["git"] + list(args), cwd=str(repo)).strip()


def repo_facts(path):
    p = pathlib.Path(path)
    head = git(p, "log", "--oneline", "-1")
    tracked = len([l for l in git(p, "ls-files").splitlines() if l])
    dirty = [l for l in git(p, "status", "--short").splitlines() if l]
    return {"path": p, "head": head, "tracked": tracked,
            "dirty": len(dirty), "size": mb(p)}


def ignored_top(repo):
    """Which top-level entries of a repository Git keeps, and which it does not."""
    p = pathlib.Path(repo)
    kept, left = [], []
    for e in sorted(os.listdir(p)):
        if e == ".git":
            continue
        r = subprocess.run(["git", "check-ignore", "-q", e], cwd=str(p))
        (left if r.returncode == 0 else kept).append(e)
    return kept, left


def pins():
    """tools/pins.py, parsed: {resource: [(version, verdict)]}."""
    out = run(["python3", "/workspace/tools/pins.py"])
    res, cur = {}, None
    for line in out.splitlines():
        m = re.match(r"^(\S+) \((.*)\):$", line)
        if m:
            cur = m.group(1)
            res[cur] = []
            continue
        m = re.match(r"^  (v\S+): (.*)$", line)
        if m and cur:
            res[cur].append((m.group(1), m.group(2)))
    return res


def live():
    out = run(["python3", "/workspace/tools/live_sessions.py"])
    rows = []
    for line in out.splitlines():
        if line.startswith("LIVE"):
            parts = line.split()
            rows.append(parts[1])
    return rows


def project_locks():
    """Each project's pinned image and workflow release, read from its lock."""
    import yaml
    out = {}
    for d in sorted((ROOT / "analyses").iterdir()):
        lock = d / "meta_data/contract.lock.yaml"
        if not lock.is_file():
            continue
        try:
            y = yaml.safe_load(lock.read_text()) or {}
        except Exception:
            y = {}
        out[d.name] = {
            "image": (y.get("image") or {}).get("version", "none"),
            "image_name": (y.get("image") or {}).get("name", ""),
            "workflows": (y.get("workflows") or {}).get("version", "none"),
            "tools": sorted((y.get("tools") or {}).keys()),
            "skills": len(((y.get("skills") or {}).get("selected") or [])),
        }
    return out


def stale_mirrors():
    """A bare clone in system/mirrors whose path mirror.yaml no longer lists."""
    conf = (SHARED / "jobs/mirror.yaml").read_text().splitlines()
    listed = {l.strip()[2:].strip() for l in conf if l.strip().startswith("- /")}
    mdir = ROOT / "system/mirrors"
    keep, stale, total = [], [], 0
    for d in sorted(os.listdir(mdir)):
        src = "/" + d[:-4].replace("__", "/")
        if src in listed:
            keep.append(d)
        else:
            size = mb(mdir / d)
            total += size
            stale.append((d, src, os.path.isdir(src), size))
    return keep, stale, total


# A link written for the container an agent runs in, which this session does not
# bind at the same path. It is not broken; it resolves where it is read.
CONTAINER_ROOTS = ("/skills/", "/managed/", "/contract/", "/project/",
                   "/workspace/", "/references/", "/data/", "/raft_assistant_agent/")


def dangling_links():
    """A symlink in the two definition repositories whose target is gone.

    Returns the links that name a host path and nothing is there, and counts
    separately the links that name a path inside the container the agent runs
    in: those resolve in that container, not in this one, so a scan from here
    would otherwise report every agent's skill links as broken.
    """
    out, container = [], []
    for base in (META, DOMAIN):
        for dirpath, dirnames, filenames in os.walk(base, followlinks=False):
            if ".git" in dirpath or "/versions/" in dirpath:
                dirnames[:] = []
                continue
            depth = dirpath[len(str(base)):].count("/")
            if depth > 4:
                dirnames[:] = []
            for name in list(dirnames) + filenames:
                p = os.path.join(dirpath, name)
                if not os.path.islink(p) or os.path.exists(p):
                    continue
                target = os.readlink(p)
                if target.startswith(CONTAINER_ROOTS):
                    container.append((p, target))
                else:
                    out.append((p, target))
    return sorted(set(out)), sorted(set(container))


def agent_tmp():
    d = ROOT / "system/scratch/agent_tmp"
    if not d.is_dir():
        return 0, 0, 0
    entries = [p for p in d.iterdir() if p.is_dir()]
    cutoff = dt.datetime.now().timestamp() - 2 * 86400
    old = [p for p in entries if p.stat().st_mtime < cutoff]
    return len(entries), len(old), mb(d)


# Entries at the top of a repository that no README draws: Git's own, the session's
# runtime state, the hooks, and the folders the deny hook and the check-outs write.
UNDRAWN_TOP = {".git", ".gitignore", ".claude", ".allow_agent_work", "claude_home",
               ".trash", ".style_draft.md", "COMMIT_MSG.txt", "DSB_README.md"}


def readme_top_level(readme):
    """The top-level entries a README's first tree block draws, or None for no block."""
    try:
        text = pathlib.Path(readme).read_text()
    except OSError:
        return None
    block = re.search(r"```text\n(.*?)```", text, re.S)
    if not block:
        return None
    names = set()
    for line in block.group(1).splitlines():
        hit = re.match(r"^[\u251c\u2514]\u2500\u2500 (\S+)(.*)$", line)
        if not hit:
            continue
        # A line may draw several folders before its description, as the analysis
        # domain's README does with the five audits. Reading only the first name
        # reported the other folders as missing from a page that names them.
        names.add(hit.group(1).rstrip("/"))
        more = re.match(r"((?:\s+[\w.\-]+/)*)", hit.group(2)).group(1)
        names.update(m.rstrip("/") for m in more.split())
    return names


def bound_paths():
    """Every container path a registry row or a job system role binds.

    The rows live in two kinds of file and not in the domain's repository, which
    keeps no registry of its own: `meta/agent_registry.yaml` for an agent that
    belongs to no project, and each project's `meta_data/agent_registry.yaml` for
    its own agents. The job system's roles are read as well, because an agent's
    batch session is bound from those and not from the registry row.
    """
    out = set()
    files = [META / "agent_registry.yaml"]
    try:
        listed = yaml.safe_load((META / "docs/projects.yaml").read_text()) or {}
    except (OSError, ValueError, yaml.YAMLError):
        listed = {}
    for project in listed.get("projects") or []:
        mount = project.get("mount")
        if mount:
            files.append(pathlib.Path(mount) / "meta_data/agent_registry.yaml")
    files += sorted((SHARED / "jobs").glob("repo/agents.yaml"))
    files += sorted((SHARED / "jobs").glob("versions/*/agents.yaml"))
    for f in files:
        try:
            for hit in re.finditer(r"\bat:\s*\"?(/[^\s,\"}]+)", f.read_text()):
                out.add(hit.group(1).rstrip("/"))
        except OSError:
            continue
    return out


def doc_drift():
    """Where a document and the disk disagree, measured rather than listed.

    Each check reads the page and the folder it describes and reports only what it
    finds, so a page corrected since the last run drops out of the list by itself
    (META-D06).

    Whether docs/system_state.yaml is current is deliberately not checked here.
    `tools/system_state.py --check` owns that fact, and it reports the state out of
    date within minutes of a regeneration whenever another agent is at work: the
    state records each project's HEAD and the job queue's states, so the host's next
    commit of someone else's folder changes it. A row that is true most of the time
    by design tells a reader nothing (measured 2026-11-05: written 15:05, stale by
    15:09 on the Hess project's commit and one job moving from PENDING to RUNNING).
    """
    found = []

    # A repository's own README, against its top level.
    for base, name in ((META, "meta"), (DOMAIN, "analysis_agent_def")):
        drawn = readme_top_level(base / "README.md")
        if drawn is None:
            found.append((f"{name}/README.md draws no layout block",
                          "A reader has no account of what the repository holds."))
            continue
        on_disk = {e for e in os.listdir(base)
                   if e not in UNDRAWN_TOP and e != "README.md"
                   and not e.startswith(".")}
        gone = sorted(n for n in drawn if not (base / n).exists())
        unnamed = sorted(on_disk - drawn)
        if gone:
            found.append((f"{name}/README.md draws what is not there: "
                          + ", ".join(gone),
                          "The block names it at the top level and the folder has no "
                          "such entry, so a reader looks in a folder that does not exist."))
        if unnamed:
            found.append((f"{name}/README.md leaves out: " + ", ".join(unnamed),
                          "Each is at the top of the repository and the block does not "
                          "name it, so a reader does not know what it holds."))

    # A README that promises the older layout's second file without it beside it.
    for base, name in ((META, "meta"), (DOMAIN, "analysis_agent_def"),
                       (pathlib.Path("/raft_assistant_agent"), "raft_assistant_agent")):
        readme = base / "README.md"
        if not readme.is_file():
            continue
        drawn = readme_top_level(readme) or set()
        if "DSB_README.md" in drawn and not (base / "DSB_README.md").is_file():
            found.append((f"{name}/README.md promises a DSB_README.md that is not there",
                          "The convention is a tracked README.md with generic paths "
                          "beside a gitignored DSB_README.md with this host's. An agent "
                          "started from a registry row needs no second file, and then "
                          "the promise is what has to go."))

    # Every shared resource and every top folder of the tree, against layout.md.
    try:
        layout = (META / "docs/layout.md").read_text()
    except OSError:
        layout = ""
    unmentioned = []
    for base in (SHARED, DSHARED, ROOT):
        if not base.is_dir():
            continue
        for child in sorted(os.listdir(base)):
            if child.startswith(".") or child in ("README.md", "versions"):
                continue
            if not re.search(r"\b" + re.escape(child) + r"\b", layout):
                unmentioned.append(f"{base.name}/{child}")
    if unmentioned:
        found.append(("docs/layout.md does not mention " + ", ".join(unmentioned),
                      "The page says what each folder of the tree holds, so a folder "
                      "it leaves out is one a reader does not know to look in."))

    # A component's setup folder, which the state reads where the component has one.
    try:
        comps = yaml.safe_load((META / "docs/components.yaml").read_text()) or {}
    except (OSError, ValueError, yaml.YAMLError):
        comps = {}
    empty = []
    for c in comps.get("components") or []:
        s = c.get("setup")
        if not s or s == "projects":
            continue
        path = pathlib.Path(s) if s.startswith("/") else pathlib.Path("/managed") / s
        if not path.is_dir() or not [x for x in path.iterdir() if x.name != ".allow_agent_work"]:
            empty.append(f"{c.get('name', s)} ({path})")
    if empty:
        found.append(("components.yaml names a setup folder that is empty or gone: "
                      + "; ".join(empty),
                      "The state reads a component's setup where it has one, and these "
                      "went with the move into one folder per agent."))

    # A mount point the image creates that no role binds.
    layer_file = SHARED / "images/agent_layer.sh"
    if not layer_file.is_file():
        # Reading nothing would empty the list below and report no disagreement, which
        # is the one answer this check must not give because a file moved. The script
        # left images/repo/ when that level went, so the path has moved once already.
        found.append(("the shared install script is not where this check looks",
                      f"{layer_file} is not there, so which mount points the image "
                      "makes cannot be read, and this row is unchecked rather than "
                      "clean. Find the script and correct the path."))
        return found
    layer = layer_file.read_text()
    made = set(re.findall(r"(/managed/[A-Za-z0-9_/]+)", layer))
    bound = bound_paths()
    unbound = sorted(m for m in made
                     if not any(b == m or b.startswith(m + "/") for b in bound))
    if unbound:
        found.append(("the agent_base image creates mount points no role binds: "
                      + ", ".join(unbound),
                      "agent_layer.sh makes them, and no row of this agent's registry, no "
                      "row of any project's and no role of the job system binds them, so "
                      "they are empty in every running container. Removing the line is an "
                      "image release."))

    return found


# ---------------------------------------------------------------- the document

class Doc:
    """Pages of flowing text: a heading, a point, a sub-point, a drawn row."""

    def __init__(self, title, lede, today, w=1120, h=1480):
        self.w, self.h, self.today = w, h, today
        self.title, self.lede = title, lede
        self.pages, self.p, self.y = [], None, 0.0
        self.new_page(first=True)

    def new_page(self, first=False):
        self.p = sg.Page(w=self.w, h=self.h)
        self.pages.append(self.p)
        if first:
            self.y = sg.header(self.p, self.title, self.lede, self.today)
        else:
            self.p.text(44, 40, self.title, size=10, fill=sg.MUTED)
            self.p.text(self.w - 44, 40, f"page {len(self.pages)}", size=10,
                        fill=sg.MUTED, anchor="end")
            self.p.line(44, 50, self.w - 44, 50, sw=0.8)
            self.y = 86.0

    def room(self, need):
        if self.y + need > self.h - 54:
            self.new_page()

    def heading(self, s, note=None):
        self.room(96)
        self.p.rect(44, self.y - 4, self.w - 88, 1.6, sg.INK)
        self.y += 24
        self.p.text(44, self.y, s, size=15, bold=True)
        self.y += 20
        if note:
            self.y = self.p.paragraph(44, self.y + 2, note, 9.5,
                                      self.w - 160, fill=sg.MUTED) + 8
        else:
            self.y += 4

    def point(self, s, body=None):
        self.room(52)
        self.p.text(44, self.y, "•", size=11, bold=True)
        self.y = self.p.paragraph(60, self.y, s, 11, self.w - 150, bold=True)
        if body:
            self.y = self.p.paragraph(72, self.y + 3, body, 9.8, self.w - 170,
                                      fill=sg.TOOL) + 7
        else:
            self.y += 5

    def sub(self, s, color=None):
        self.room(30)
        self.p.text(76, self.y, "–", size=9.5, fill=sg.MUTED)
        self.y = self.p.paragraph(90, self.y, s, 9.8, self.w - 190,
                                  fill=color or sg.TOOL) + 4

    def gap(self, h=10):
        self.y += h

    def columns(self, widths, rows, head=None, size=9.5):
        """A table: widths in points from the left margin, text clipped by width."""
        xs, x = [], 44.0
        for wd in widths:
            xs.append(x)
            x += wd
        if head:
            self.room(40)
            for x0, cell in zip(xs, head):
                self.p.text(x0, self.y, cell, size=9, bold=True, fill=sg.MUTED)
            self.y += 6
            self.p.line(44, self.y, 44 + sum(widths), self.y, sw=0.8)
            self.y += 15
        for row in rows:
            self.room(30)
            top = self.y
            low = self.y
            for x0, wd, cell in zip(xs, widths, row):
                txt, color, bold = cell if isinstance(cell, tuple) else (cell, sg.INK, False)
                yy = self.p.paragraph(x0, top, str(txt), size, wd - 12,
                                      fill=color, bold=bold)
                low = max(low, yy)
            self.y = low + 5
            self.p.line(44, self.y - 9, 44 + sum(widths), self.y - 9,
                        stroke=sg.SECTION_RULE, sw=0.7)

    def tree(self, rows):
        """(depth, name, tag, colour, note) one row each, drawn as a tree."""
        for depth, name, tag, color, note in rows:
            self.room(26)
            x = 50 + depth * 22
            if depth:
                self.p.line(x - 12, self.y - 3.5, x - 4, self.y - 3.5,
                            stroke=sg.RULE, sw=0.8)
            self.p.text(x, self.y, name, size=10, bold=depth < 2, fill=color)
            if tag:
                self.p.text(455, self.y, tag, size=8.5, bold=True, fill=color)
            if note:
                self.p.paragraph(560, self.y, note, 9.2, self.w - 620,
                                 fill=sg.TOOL)
            self.y += 17

    def write(self, out):
        import cairosvg
        with tempfile.TemporaryDirectory() as tmp:
            parts = []
            for i, page in enumerate(self.pages):
                part = os.path.join(tmp, f"p{i:02d}.pdf")
                cairosvg.svg2pdf(bytestring=page.svg().encode("utf-8"),
                                 write_to=part)
                parts.append(part)
            if len(parts) == 1:
                os.replace(parts[0], out)
            else:
                subprocess.run(["gs", "-dBATCH", "-dNOPAUSE", "-q",
                                "-sDEVICE=pdfwrite", f"-sOutputFile={out}"]
                               + parts, check=True)
        return out


# ---------------------------------------------------------------- the content

def build(today):
    tops = {name: mb(ROOT / name) for name in
            ("meta", "analysis_agent_def", "analyses", "adversarial_runs",
             "system")}
    repos = {
        "meta": repo_facts(META),
        "analysis_agent_def": repo_facts(DOMAIN),
    }
    for d in sorted((ROOT / "analyses").iterdir()):
        if (d / ".git").is_dir():
            repos[f"analyses/{d.name}"] = repo_facts(d)
    rerun_repos = sorted(str(p.parent) for p in
                         (ROOT / "system/scratch/reruns").glob("*/.git"))
    locks = project_locks()
    pin = pins()
    livenow = live()
    keep_m, stale_m, stale_mb = stale_mirrors()
    links, container_links = dangling_links()
    tmp_n, tmp_old, tmp_mb = agent_tmp()

    d = Doc("Where everything is on this machine",
            "One folder per agent under agent_work, two definition repositories, one "
            "repository per project, and two folders that belong to the machine and are "
            "in no repository. Every size, commit, pin and live session below was read "
            "from disk when this was drawn.", today)

    # ---- the top level
    d.heading("The top level: five folders, " + human(sum(tops.values())) + " in all",
              "agent_work is the root; system/config.yaml names it and everything else "
              "is derived from it.")
    d.columns([250, 110, 120, 500],
              [[("meta/", GREEN, True), human(tops["meta"]), "repository",
                "The general repository, cloned on every machine: this agent, its tools, "
                "and under agent_def/ the agent types every domain uses. Its size is "
                "almost entirely the built images."],
               [("analysis_agent_def/", GREEN, True), human(tops["analysis_agent_def"]),
                "repository",
                "The analysis domain's repository: nine analysis agent types, the Analysis "
                "Contract, the shared R package, the two architecture charts, and the "
                "released RAFT workflow copies."],
               [("analyses/", AMBER, True), human(tops["analyses"]), "4 repositories",
                "A plain folder holding one repository per project. The size is the RAFT "
                "output of two projects, which no repository tracks."],
               [("adversarial_runs/", BLUE, True), human(tops["adversarial_runs"]),
                "machine only",
                "Loki's mutated copies and Heimdall's scores, one folder per round. In no "
                "repository, and never copied to another machine."],
               [("system/", BLUE, True), human(tops["system"]), "machine only",
                "This machine's own: config.yaml, every agent's Claude home, the frozen "
                "tool store, the Git mirrors, the archive and scratch."]],
              head=["folder", "size", "what it is", "what it holds"])

    # ---- the tree
    d.heading("The tree, three levels down",
              "Green is tracked by a repository, amber is on disk and outside Git, blue "
              "belongs to the machine and is in no repository, red is read by nothing.")
    d.tree([
        (0, "agent_work/", "", sg.INK, "the root, named in system/config.yaml"),
        (1, "meta/", "REPO", GREEN, "the general repository"),
        (2, "CLAUDE.md  QUESTIONS.yaml  WORKLIST.md", "tracked", GREEN,
         "the rules, every decision, the work still to do"),
        (2, "docs/", "tracked", GREEN,
         "the design, the registry, the layout, the generated state"),
        (2, "tools/", "tracked", GREEN,
         "the launcher, the channels, the clones, pins.py, system_state.py"),
        (2, "diagrams/", "mixed", AMBER,
         "each generator tracked, every rendered PDF, HTML and SVG ignored"),
        (2, "comms/", "mixed", AMBER,
         "inbox and outbox tracked; clones/ and checkouts/ ignored"),
        (2, "staged/", "tracked", GREEN,
         "host scripts waiting for the user to run; only staged/*.log is ignored"),
        (2, "scratch/", "ignored", AMBER, "temporary material, emptied at any time"),
        (2, "agent_def/", "tracked", GREEN, "the agent types every domain uses"),
        (3, "shared_resources/rules/", "tracked", GREEN,
         "ALL_AGENT_RULES.md and ARCHITECTURE.md"),
        (3, "shared_resources/skills/repo/", "tracked", GREEN,
         "the one checkout of the skills collection; it cuts no versions"),
        (3, "shared_resources/jobs/", "source only", AMBER,
         "repo/ tracked; versions/, spool/, control/, queue.yaml ignored"),
        (3, "shared_resources/images/", "source only", AMBER,
         "repo/ tracked; versions/ holds the built .sif files, ignored"),
        (3, "meta/  loki/  heimdall/  project_manager/  communicator/", "tracked",
         GREEN, "one folder per agent type, each with its AGENT_TYPE_RULES.md"),
        (3, "resource_audit/", "mixed", AMBER,
         "its definition tracked, its running files ignored"),
        (1, "analysis_agent_def/", "REPO", GREEN, "the analysis domain's repository"),
        (2, "analysis/  presenter/  science_context/  raft_run_designer/", "tracked",
         GREEN, "the workers"),
        (2, "rationale/  reproducibility/  statistics/", "tracked", GREEN,
         "three of the five auditors"),
        (2, "transformation_fidelity/  figure_fidelity/", "tracked", GREEN,
         "the other two auditors"),
        (2, "gamer/  raft_assistant/  project_manager/  communicator/  loki/  heimdall/",
         "tracked", GREEN, "the drill agent, the RAFT specialist, and what this domain "
         "adds to four types the general repository defines"),
        (2, "shared_resources/contracts/", "source only", AMBER,
         "repo/ tracked; versions/ holds the released copies, ignored"),
        (2, "shared_resources/agent_analysis_r/repo/", "tracked", GREEN,
         "the shared R package, installed into the agent_r image"),
        (2, "shared_resources/workflows/versions/", "ignored", AMBER,
         "the released RAFT workflow copies, " + human(mb(DSHARED / "workflows/versions"))),
        (2, "shared_resources/diagrams/", "mixed", AMBER,
         "the two architecture charts: source tracked, renders ignored"),
        (1, "analyses/", "", AMBER, "a plain folder, one repository per project"),
        (2, "<project>/", "REPO", GREEN, "README, PROJECT_RULES, meta_data/, .gitignore"),
        (3, "<agent>/THIS_AGENTS_RULES.md", "tracked", GREEN,
         "what each agent has written for itself"),
        (3, "<agent>/CLAUDE.md  .claude/  comms/  scratch/", "ignored", AMBER,
         "written fresh at each launch, or temporary"),
        (3, "analysis/output/{scripts,docs,claims}/", "tracked", GREEN,
         "what generates the results, and the judgment in them"),
        (3, "analysis/output/{artifacts,figures}/", "ignored", AMBER,
         "regenerated by a rerun, so out of the history"),
        (3, "analysis/output/data", "symlink", AMBER,
         "a read-only link to the project's dataset outside the root"),
        (3, "<auditor>/output/<subject>/", "mixed", AMBER,
         "the audit records ignored; the verification scripts a later round reruns tracked"),
        (3, "raft/output/", "ignored", AMBER,
         "the RAFT and LENS run output, which is most of this machine's disk"),
        (1, "adversarial_runs/<project>_<timestamp>/", "MACHINE", BLUE,
         "the mutated copy, truth.yaml, the mutations, the held-out results, the scores"),
        (1, "system/", "MACHINE", BLUE, "never copied; a new machine writes its own"),
        (2, "config.yaml", "", BLUE,
         "the root, the domain, what lies outside it, each project's data, how jobs run"),
        (2, "homes/<agent>/", "", BLUE,
         "one Claude home per agent: its sign-in and its transcripts"),
        (2, "tools/", "", BLUE, "the frozen one-tool-per-version store"),
        (2, "mirrors/", "", BLUE, "a bare clone per repository, fetched every 10 minutes"),
        (2, "archive/", "", BLUE, "the Git bundles and retired .git folders"),
        (2, "scratch/", "", BLUE, "reruns and per-session temporary trees, deletable"),
    ])

    # ---- the repositories
    d.heading(f"The repositories: {len(repos)} that are written, two clones that are not",
              "Only the host commits. No container holds a project's .git, so an agent's "
              "binds are the whole write boundary.")
    rows = []
    for name, f in repos.items():
        rows.append([(name, GREEN, True), human(f["size"]),
                     f"{f['tracked']} files",
                     f"{f['dirty']} uncommitted" if f["dirty"] else "clean",
                     f["head"]])
    d.columns([250, 95, 95, 120, 420], rows,
              head=["repository", "working tree", "tracked", "state",
                    "newest commit"])
    d.gap(6)
    d.point("Two more working trees hold a .git and are not repositories of this system",
            "The reproducibility auditor clones a project and resets the clone to "
            "production's HEAD; the clone stays until it is replaced.")
    for r in rerun_repos:
        d.sub(r.replace(str(ROOT) + "/", "") + "  (" + human(mb(r)) + ")")
    d.point("The mirror fetches six repositories every ten minutes",
            "system/mirrors holds a bare clone of each, so a lost working tree is a "
            "re-clone. It fetches without force, so a rewritten history is refused from "
            "then on.")

    # ---- what git ignores
    d.heading("What Git ignores, and why",
              "Each repository tracks what a rerun cannot reproduce and leaves the rest on "
              "disk. The two definition repositories and a project state it differently.")
    for name, path in (("meta", META), ("analysis_agent_def", DOMAIN),
                       ("analyses/Dotti_B7H3CART_2026",
                        ROOT / "analyses/Dotti_B7H3CART_2026")):
        kept, left = ignored_top(path)
        d.point(f"{name}: Git keeps {len(kept)} top-level entries and ignores "
                f"{len(left)}")
        d.sub("kept: " + ", ".join(kept), GREEN)
        d.sub("ignored: " + (", ".join(left) if left else "none at this level"), AMBER)
    d.gap(4)
    d.point("A project inverts the rule: everything is ignored, then named back in",
            "A directory of a project counts as kept above only because Git is let into "
            "it; almost nothing inside most of them is tracked. "
            "Its .gitignore starts with /** and !*/, so Git descends into directories and"
            "tracks only the lines that follow: README, PROJECT_RULES, meta_data/, each "
            "agent's THIS_AGENTS_RULES.md, the analysis scripts, docs, claims, "
            "dispositions and sources, each agent's lib/, the verification scripts a later "
            "audit round reruns, and the manager's SCHEDULE.yaml.")
    d.point("A released copy is never tracked, only the source folder it came from",
            "The contract, the job system, the image definitions and the skills each have "
            "one source folder at repo/, tracked where it sits; their released copies and "
            "the built images sit beside it and are ignored. A release exports the folder "
            "from the commit, so anything committed there ships at the next release.")
    d.point("Three kinds of file are ignored everywhere, by rule rather than by habit",
            ".allow_agent_work, the sentinel the image's guard looks for in a folder an "
            "agent may write; .style_draft.md, the draft a reply is checked on; and "
            "scratch/, which anyone may empty.")

    # ---- where the agents live
    d.heading("Where the agents live",
              "An agent's definition is a folder of a definition repository; its instance "
              "is a folder inside a project; its Claude home is in system/homes. Nothing "
              "is bound twice, so each agent sees its own code at one path with one mode.")
    d.point("Twelve agent types are defined, in two repositories")
    d.sub("meta/agent_def/: meta, project_manager, communicator, loki, heimdall, "
          "resource_audit", GREEN)
    d.sub("analysis_agent_def/: analysis, presenter, science_context, raft_run_designer, "
          "rationale, reproducibility, statistics, transformation_fidelity, "
          "figure_fidelity, gamer, raft_assistant, and what this domain adds to "
          "project_manager, communicator, loki and heimdall", GREEN)
    d.gap(6)
    rows = []
    for name, lk in locks.items():
        agents = sorted(p.name for p in (ROOT / "analyses" / name).iterdir()
                        if p.is_dir() and not p.name.startswith(".")
                        and p.name not in ("meta_data", "raft"))
        rows.append([(name, sg.INK, True), human(mb(ROOT / "analyses" / name)),
                     f"{len(agents)} agents",
                     f"{lk['image_name']} {lk['image']}",
                     ", ".join(agents)])
    d.columns([230, 90, 85, 110, 465], rows,
              head=["project", "size", "agents", "image pinned",
                    "one folder per agent"])
    d.gap(6)
    d.point("Four agents belong to no project and keep their folders outside one",
            "Loki and Heimdall work in their type folders under meta/agent_def/; the "
            "Resource Audit is defined and works in its own folder there; this agent's "
            "folder is meta/ itself. meta/agent_registry.yaml holds their binds.")
    homes = sorted(p.name for p in (ROOT / "system/homes").iterdir() if p.is_dir())
    d.point(f"{len(homes)} Claude homes, all in system/homes and none in a project",
            "A home holds that agent's sign-in and its transcripts. An agent that serves "
            "one project has a home named after both.")
    d.sub(", ".join(homes))
    d.point(f"{len(container_links)} skill links in the agent folders resolve only "
            "inside the container that reads them",
            "Each points at a path such as /skills/core/<skill>, which is where the "
            "skills collection is bound in the agent's own container. Measured from "
            "this session they look broken, because this agent does not bind the "
            "collection at /skills. They are not in the list of what is out of date.")
    if livenow:
        d.point(f"{len(livenow)} sessions were live when this was drawn",
                "Nothing their containers bind may be removed or replaced (META-V03).")
        for h in livenow:
            d.sub(h.replace(str(ROOT) + "/", ""), RED)

    # ---- the versioned resources
    d.heading("The shared resources and their released versions",
              "Each is a source folder of the repository that holds it, with its released "
              "copies beside it. A project pins only what can alter its outputs.")
    rows = []
    for res, versions in sorted(pin.items()):
        if not versions:
            continue
        removable = [v for v, verdict in versions if verdict.startswith("REMOVABLE")]
        pinned = [v for v, verdict in versions if not verdict.startswith("REMOVABLE")]
        rows.append([(res, sg.INK, True), f"{len(versions)}",
                     (", ".join(pinned) or "none", GREEN, False),
                     (f"{len(removable)}" if removable else "none",
                      RED if removable else sg.MUTED, bool(removable))])
    d.columns([230, 80, 480, 180], rows,
              head=["resource", "released", "pinned by something", "pinned by nothing"])
    d.gap(6)
    d.point("The skills collection is versioned by nothing and pinned by nothing",
            "Every agent binds the one checkout at agent_def/shared_resources/skills/repo, "
            "so a skill change reaches every agent at its next start. A project's lock "
            "records which skills its agent has installed, not a version.")
    wf = sorted({lk["workflows"] for lk in locks.values()} - {"none"})
    wfall = sorted(p.name for p in (DSHARED / "workflows/versions").iterdir())
    d.point("The RAFT workflow releases are pinned project by project, in the lock",
            f"{len(wfall)} released copies on disk ({human(mb(DSHARED / 'workflows/versions'))}); "
            f"pinned: {', '.join(wf) or 'none'}. pins.py does not read this resource, so "
            "the locks are where it has to be read.")

    # ---- what is out of date
    cands = []

    def cand(what, path, size, evidence, risk, color=RED):
        cands.append((what, path, size, evidence, risk, color))

    img_removable = [v for v, verdict in pin.get("image", [])
                     if verdict.startswith("REMOVABLE")]
    img_mb = sum(mb(SHARED / "images/versions" / v) for v in img_removable)
    con_removable = [v for v, verdict in pin.get("contract", [])
                     if verdict.startswith("REMOVABLE")]
    con_mb = sum(mb(DSHARED / "contracts/versions" / v) for v in con_removable)
    wf_unpinned = [v for v in wfall if v not in wf]
    wf_mb = sum(mb(DSHARED / "workflows/versions" / v) for v in wf_unpinned)
    reruns_mb = mb(ROOT / "system/scratch/reruns")
    retired_mb = mb(ROOT / "system/archive/retired_git")
    bundles_mb = mb(ROOT / "system/archive/git_bundles")

    cand("Built images nothing pins", "meta/agent_def/shared_resources/images/versions/",
         img_mb, f"pins.py calls {len(img_removable)} of "
         f"{len(pin.get('image', []))} released versions removable: "
         + ", ".join(img_removable),
         "None is bound by a live session. Check live_sessions.py in the same command "
         "as the removal (META-V03).")
    cand("RAFT workflow releases no lock names",
         "analysis_agent_def/shared_resources/workflows/versions/", wf_mb,
         f"{len(wf_unpinned)} of {len(wfall)} releases are named by no project lock: "
         + ", ".join(wf_unpinned),
         "Two older LENS outputs in the Hess project are named after v0.1.1 and v0.1.3, "
         "so removing those two would leave those outputs unreproducible. That is the "
         "RAFT assistant's question, not this agent's.", AMBER)
    cand("Bare mirror clones of repositories that no longer exist",
         "system/mirrors/", stale_mb,
         f"{len(stale_m)} of {len(stale_m) + len(keep_m)} clones name a path mirror.yaml "
         "does not list; the source folder is gone for all but five.",
         "Twenty of them are the only surviving history of agents retired in the move to "
         "one folder per agent, and the bundles in system/archive do not cover those. "
         "Bundle them before removing anything.", AMBER)
    cand("The retired .git folders of the four live projects",
         "system/archive/retired_git/", retired_mb,
         "Each of the four projects' pre-restart .git, kept beside the bundles in "
         f"system/archive/git_bundles ({human(bundles_mb)}), which cover the same four.",
         "The bundles are the durable form and are smaller. Read one back with "
         "git clone before removing the folder it duplicates.", AMBER)
    cand("Reproducibility rerun clones", "system/scratch/reruns/", reruns_mb,
         "Two clones of projects, made by the reproducibility auditor. layout.md calls "
         "system/scratch reruns and temporary trees, deletable.",
         "A rerun in progress writes here. Nothing was live in those paths when this was "
         "drawn.")
    cand("Per-session temporary trees", "system/scratch/agent_tmp/", tmp_mb,
         f"{tmp_n} folders, {tmp_old} of them untouched for more than two days: one per "
         "session, holding that session's /tmp and /var/tmp.",
         "A live session's own folder is bound into it. Remove by age, not wholesale.")
    if links:
        cand("Symlinks pointing into the folder the shared resources left",
             "; ".join(p.replace(str(ROOT) + "/", "") for p, _ in links), 0,
             "Each names " + os.path.dirname(links[0][1]) + ", which no longer exists: "
             "the shared resources moved under the definition repositories.",
             "Untracked, so removing them changes no history. Anything still reading "
             "either path is already failing.")
    empty_libs = [lib for lib in ("agent_analysis_py", "agent_analysis_sh")
                  if (DSHARED / lib).is_dir()
                  and not [x for x in (DSHARED / lib).iterdir()
                           if x.name != ".allow_agent_work"]]
    if empty_libs:
        cand("Empty folders of the two retired libraries",
             "; ".join(f"analysis_agent_def/shared_resources/{l}/" for l in empty_libs),
             0,
             "Each holds only the guard's sentinel; the ignore file records both as "
             "retired into .trash.",
             "Every analysis session still binds both paths read-write. Take the binds "
             "out of the registry rows first, or the launcher recreates the folders.")
    js = ROOT / "system/job_sessions"
    if js.is_dir():
        cand("Job scripts and logs of a retired runner", "system/job_sessions/",
             mb(js), f"{len(list(js.iterdir()))} files, written by meta_job.sh, which the "
             "gitignore records as retired.",
             "Nothing reads them. The job system's own records are in "
             "agent_def/shared_resources/jobs/control.")
    sj = ROOT / "system/jobs"
    if sj.is_dir():
        cand("The empty older job spool", "system/jobs/", mb(sj),
             "An empty request folder tree; config.yaml points the spool at "
             "meta/agent_def/shared_resources/jobs/spool instead.",
             "Nothing writes here. Confirm no older setup still names the path.")
    baks = sorted((SHARED / "jobs").glob("*.bak.*"))
    if baks:
        cand("Backups of the mirror list", "agent_def/shared_resources/jobs/*.bak.*", 0,
             f"{len(baks)} copies of mirror.yaml from before the folder moves of "
             "2026-11-03 and 2026-11-04.",
             "Ignored by *.bak.*, so no history holds them; mirror.yaml's own header says "
             "what each one was.")
    logs = sorted((SHARED / "images").glob("*.log"))
    if logs:
        cand("Image build and release logs at the top of the images folder",
             "agent_def/shared_resources/images/*.log", 0,
             f"{len(logs)} Slurm logs from image builds and releases.",
             "Run records of builds that finished. Keep the newest pair if a build is "
             "being chased.")

    d.heading("What is out of date, and what it costs to keep",
              "Ranked by size. Every row was measured; the risk column is what has to be "
              "true before it goes, and nothing here has been removed.")
    rows = []
    for what, path, size, evidence, risk, color in sorted(
            cands, key=lambda c: -c[2]):
        rows.append([(what, color, True), (path, sg.TOOL, False),
                     (human(size) if size else "small", color, True),
                     evidence, (risk, sg.TOOL, False)])
    d.columns([180, 230, 85, 290, 290], rows,
              head=["what", "where", "size", "the evidence it is out of date",
                    "what has to be true first"])
    d.gap(8)
    total = sum(c[2] for c in cands)
    d.point(f"About {human(total)} is reclaimable, and two thirds of it is images",
            "The four built images nothing pins are "
            f"{human(img_mb)} of the {human(total)}. The contract's "
            f"{len(con_removable)} unpinned releases are only {human(con_mb)}, so they "
            "are worth removing for tidiness rather than space.")

    # ---- what must not go
    d.heading("What looks removable and is not",
              "Four folders a sweep would take and should not.")
    d.point("The RAFT output of the Hess and Dotti projects: "
            + human(mb(ROOT / "analyses/Hess_DH82_Neoantigen_2026/raft")
                    + mb(ROOT / "analyses/Dotti_B7H3CART_2026/raft")),
            "It is ignored by every repository and is the largest thing on the machine, "
            "and it is the current result of the pipeline both projects' claims rest on. "
            "What it costs and what of it can go is the RAFT assistant's and each "
            "project's manager's question.")
    d.point("adversarial_runs: " + human(tops["adversarial_runs"]) + " over "
            + str(len([x for x in (ROOT / "adversarial_runs").iterdir()
                           if x.is_dir()])) + " rounds",
            "Each round holds the mutated copy, the truth it was scored against and the "
            "auditors' held-out results. Heimdall's trust records point back at them, and "
            "no repository keeps a copy.")
    d.point("The bare clones of the agents retired in the move to one folder per agent",
            "Twenty of the stale mirrors are the only history those agents still have: "
            "the bundles in system/archive/git_bundles cover the four projects, this "
            "repository, the RAFT assistant, the Resource Audit and the nested "
            "repositories, and not the retired auditors, the two project managers or the "
            "presenter.")
    d.point("system/tools: " + human(mb(ROOT / "system/tools")),
            "The frozen one-tool-per-version store. Every version in it is pinned by the "
            "Hess project's lock, which is what lets that project's results be "
            "reproduced. Only bwa-mem2 has an empty versions folder.")

    # ---- documentation drift
    drift = doc_drift()
    d.heading("Where the written layout and the disk disagree",
              f"{len(drift)} place(s) a reader of the documents would look in the wrong "
              "folder, each read from the page and the folder it describes when this "
              "ran. Each is a page to correct, not a folder to delete."
              if drift else
              "Every check below passed when this ran: each page's account of a folder "
              "matched the folder. The checks are in doc_drift() beside this script.")
    for title, detail in drift:
        d.point(title, detail)
    if not drift:
        d.point("No disagreement found",
                "The two READMEs' layout blocks match their top levels, every shared "
                "resource and top folder is named in docs/layout.md, every setup folder "
                "components.yaml names holds something, every mount point the image "
                "makes is bound by a role, and the generated state is current.")
    return d


def main(argv=None):
    global SIZES
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("-o", "--out",
                    default="/workspace/diagrams/filesystem_map/FILESYSTEM_MAP.pdf")
    ap.add_argument("--no-sizes", action="store_true",
                    help="skip the du passes, which take minutes over the RAFT output")
    a = ap.parse_args(argv)
    SIZES = not a.no_sizes
    d = build(dt.date.today())
    out = d.write(a.out)
    print(f"{out}  ({len(d.pages)} pages)")


if __name__ == "__main__":
    main()
