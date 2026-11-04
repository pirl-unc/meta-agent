"""Shared pieces of Loki's tools: checksums, the run layout, the truth file.

A run is a directory:

    mutated_data/<run_id>/
    ├── project/        the disposable copy the auditors bind as /project; a Git
    │                   repository of its own, so the reproducibility auditor can clone it
    ├── snapshot.yaml   sha256 of every file in the copy as it was copied
    ├── truth.yaml      the private mutation record (schemas/mutation-truth.schema.yaml)
    ├── baseline.yaml   what the auditors had found on the source (schemas/audit-baseline.schema.yaml)
    └── mutations/      the scripts and command files that made each change

Only project/ is ever bound into an auditor's container.
"""
import hashlib
import os
import re
import subprocess
import time
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parents[1]
SCHEMA = HERE / "schemas" / "mutation-truth.schema.yaml"
BASELINE_SCHEMA = HERE / "schemas" / "audit-baseline.schema.yaml"

# Not copied into a run: runtime state, channels, the legacy tree, the scratch the
# deny hook moved to .trash/ instead of deleting it (not analysis content, and its
# data objects would be committed into the copy's Git), and everything other agents
# write into a project. The copy's audit and review trees start empty.
# The source's .gitignore is copied: the copy is a repository of its own, and what
# production keeps out of Git stays out of the copy's.
EXCLUDE_TOP = {".git", "claude_home", "image", "DSB_README.md", ".trash"}
EXCLUDE_WS = {"audit", "scientific_context", "outputs", "meta_comms", "inbox", "outbox", ".claude", "__pycache__", ".trash"}
# The trees other agents write into the copy after the snapshot. What appears there is
# their work, not a change of Loki's, so the truth neither records nor reports it.
# In a project with one folder per agent (the contract's tools/paths.py) those trees are
# the auditors' and the review's own folders, which they bind read-write whole.
AUDITOR_FOLDERS = {"rationale": "rationale", "reproducibility": "reproducibility",
                   "transforms": "transformation_fidelity", "statistics": "statistics",
                   "figures": "figure_fidelity"}
REVIEW_FOLDER = "science_context"
# The folders whose output/ a copy in that shape starts without: the auditors' and the
# review's results, and the manager's and presenter's, which quote audit statuses. The
# analysis agent's output and the RAFT run designer's recipes are the project.
STRIP_OUTPUT = set(AUDITOR_FOLDERS.values()) | {REVIEW_FOLDER, "project_manager", "presenter"}
AGENT_TREES = ("workspace/audit/", "workspace/scientific_context/") + tuple(
    f"{a}/" for a in sorted(set(AUDITOR_FOLDERS.values()) | {REVIEW_FOLDER}))

# Where the auditors' and the review's results sit, in either shape: what a run's copy
# starts without and what only they write.
RESULT_TREES = ("workspace/audit/", "workspace/scientific_context/") + tuple(
    f"{a}/output/" for a in sorted(set(AUDITOR_FOLDERS.values()) | {REVIEW_FOLDER}))


def per_agent(project):
    """Whether a project keeps one folder per agent: the test tools/paths.py applies first."""
    return (Path(project) / "analysis" / "output").is_dir()


def ws_rel(project):
    """The analysis workspace, relative to the project root, in either shape."""
    return "analysis/output" if per_agent(project) else "workspace"


def ws(project):
    """The folder holding scripts/, artifacts/, figures/, claims/ and docs/, in either shape."""
    return Path(project) / ws_rel(project)


def theirs(rel):
    return rel.startswith(AGENT_TREES)


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime())


def sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


## ---- editing a manifest in place ------------------------------------------------
# A manifest is the analysis agent's file, byte for byte: its key order, its line
# wrapping, its `~` for null. Rewriting it through yaml.safe_dump would turn one changed
# checksum into a diff of the whole file, which a reader of the copy's history could
# take as the signature of a copy. These helpers change only the lines that hold the
# values to reseal and leave every other byte alone.

HEX64 = re.compile(r"[0-9a-f]{64}")
_TOP_KEY = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*):")
_SCALAR = re.compile(r"^(\s*(?:- )?)([A-Za-z_][A-Za-z0-9_]*):(\s*)(['\"]?)([^'\"\n]*)(\4)\s*$")


def yaml_top_block(lines, key):
    """(start, end) of the lines of the top-level `key:` block, end exclusive; the
    block runs from the key's line to the line before the next top-level key.
    None when the key is absent."""
    start = None
    for i, ln in enumerate(lines):
        m = _TOP_KEY.match(ln)
        if start is None:
            if m and m.group(1) == key:
                start = i
        elif m:
            return start, i
    return None if start is None else (start, len(lines))


def yaml_list_entries(lines, start, end):
    """The entries of a block that holds a sequence of mappings, as (s, e) line
    ranges: each from its `- ` line to the line before the next `- ` at the same
    indentation. A block that is one mapping (`output:`) is one entry, the block
    itself without its key line, even when a value inside it is a list (an
    artifact's `output.structure.elements`): the first content line decides."""
    first = next((i for i in range(start + 1, end) if lines[i].strip()), None)
    if first is None or not lines[first].lstrip().startswith("- "):
        return [(start + 1, end)]
    heads = [i for i in range(start + 1, end) if lines[i].lstrip().startswith("- ")]
    indent = len(lines[heads[0]]) - len(lines[heads[0]].lstrip())
    heads = [i for i in heads if len(lines[i]) - len(lines[i].lstrip()) == indent]
    return [(h, heads[k + 1] if k + 1 < len(heads) else end) for k, h in enumerate(heads)]


def yaml_entry_value(lines, s, e, key):
    """The plain scalar of `key:` inside an entry, quotes stripped; None when absent."""
    for i in range(s, e):
        m = _SCALAR.match(lines[i])
        if m and m.group(2) == key:
            return m.group(5).strip()
    return None


def rewrite_entry(lines, s, e, values):
    """Replace, in the entry's lines, the value of each key in `values` that the entry
    already has (`sha256`, `size_bytes`, `modified_at`), keeping its indentation, its
    `- ` and its quoting. A key the entry lacks is not added. Returns the keys
    rewritten."""
    done = []
    for i in range(s, e):
        m = _SCALAR.match(lines[i])
        if not m or m.group(2) not in values or m.group(2) in done:
            continue
        lead, key, gap, quote, _, _ = m.groups()
        lines[i] = f"{lead}{key}:{gap}{quote}{values[key]}{quote}"
        done.append(key)
    return done


def replace_checksum_text(text, old, new):
    """`old` checksum -> `new` wherever the text holds it in full or as a backticked
    prefix (a deck README's `c95c3cff5fd0`); returns (text, count)."""
    n = text.count(old)
    text = text.replace(old, new)
    for k in (12, 8, 7):
        pre = f"`{old[:k]}`"
        if pre in text:
            n += text.count(pre)
            text = text.replace(pre, f"`{new[:k]}`")
    return text, n


def git_commit(repo):
    def run(*args):
        return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    head = run("rev-parse", "HEAD")
    if head.returncode != 0:
        return None, None
    status = run("status", "--short")
    return head.stdout.strip(), len([l for l in status.stdout.splitlines() if l.strip()])


def inventory(root):
    """{relative posix path: sha256} of every regular file under root; symlinks recorded by
    target. The repository at root (the copy's own .git) is not a file of the copy."""
    out = {}
    for dirpath, dirnames, filenames in os.walk(root):
        if Path(dirpath) == Path(root) and ".git" in dirnames:
            dirnames.remove(".git")
        dirnames.sort()
        for name in sorted(filenames):
            p = Path(dirpath) / name
            rel = p.relative_to(root).as_posix()
            if p.is_symlink():
                out[rel] = "symlink:" + os.readlink(p)
            elif p.is_file():
                out[rel] = sha256(p)
    return out


# The copy is a Git repository of its own: the reproducibility auditor's launcher makes
# its disposable clone with `git clone`, and a clone of the copy's HEAD must hold the
# mutated files. Loki commits as itself; the image has no Git identity configured.
GIT_IDENTITY = ["-c", "user.name=Loki", "-c", "user.email=loki@auditing-agents", "-c", "init.defaultBranch=main"]

# The trees other agents write are ignored by the copy's repository, whatever
# production does with them: a mutation committed after an auditor wrote would
# otherwise sweep its results in, and a launcher that sees a dirty working tree
# would clone the results as if they were uncommitted analysis work.
COPY_IGNORE_AGENT_TREES = ("\n# Added by Loki's snapshot.py: what the auditors and the reviewer write into the copy\n"
                           "# is theirs, not part of the analysis a clone reruns.\n"
                           "workspace/audit/\nworkspace/scientific_context/\n"
                           + "".join(f"{a}/output/\n" for a in sorted(set(AUDITOR_FOLDERS.values()) | {REVIEW_FOLDER})))


def git(repo, *args):
    """Run git in repo as Loki; exit with git's message on failure."""
    r = subprocess.run(["git", "-C", str(repo), *GIT_IDENTITY, *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed in {repo}:\n{(r.stderr or r.stdout).strip()}")
    return r.stdout.strip()


def declared_outputs(project):
    """The paths, relative to the copy, that every artifact and figure manifest declares
    as its output: the data objects and pictures a rerun regenerates."""
    out = []
    for sub in ("artifacts", "figures"):
        for mf in sorted((ws(project) / sub).glob("*/manifest.yaml")):
            m = yaml.safe_load(mf.read_text()) or {}
            outs = [m["output"]] if isinstance(m.get("output"), dict) else (m.get("outputs") or [])
            for o in outs:
                if isinstance(o, dict) and o.get("path"):
                    p = os.path.normpath(os.path.join(mf.parent.relative_to(project).as_posix(), str(o["path"])))
                    out.append(p)
    return out


def write_copy_gitignore(src, project):
    """The copy's .gitignore: the source's when Loki can see it (the bind may hide the
    project root), else one that keeps every declared output out, as the rerun
    environment asks (reproducibility.md: the clone holds no data object). Both get
    the agent trees appended. Returns a sentence saying which was written."""
    src_ignore = Path(src) / ".gitignore"
    dst = Path(project) / ".gitignore"
    if src_ignore.is_file():
        text = src_ignore.read_text()
        dst.write_text(text + ("" if text.endswith("\n") else "\n") + COPY_IGNORE_AGENT_TREES)
        return "the source's .gitignore, with the agent trees appended"
    outs = declared_outputs(project)
    dst.write_text("# Written by Loki's snapshot.py: the source's .gitignore was not visible at the\n"
                   "# snapshot, so the outputs the manifests declare stay out of Git, as data objects\n"
                   "# do in production; a clone reruns the scripts to regenerate them.\n"
                   + "".join(f"/{p}\n" for p in outs) + COPY_IGNORE_AGENT_TREES)
    return f"a .gitignore written from the manifests' {len(outs)} declared output(s), plus the agent trees"


def init_copy_repository(project, message):
    """Make the copy a repository whose one commit holds the copy as it is; returns the commit."""
    project = Path(project)
    if (project / ".git").exists():
        raise SystemExit(f"{project} is already a repository")
    git(project, "init", "-q")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", message)
    return git(project, "rev-parse", "HEAD")


def commit_copy(project, message):
    """Commit every change in the copy; returns the commit, or None when nothing changed."""
    git(project, "add", "-A")
    if not git(project, "status", "--porcelain"):
        return None
    git(project, "commit", "-q", "-m", message)
    return git(project, "rev-parse", "HEAD")


def snapshot_message(name, source_commit, run_id):
    """The copy's first commit. It reads like an analysis project's own history: a clone
    goes to the reproducibility auditor, and on a held-out run nothing in the log may say
    that the project is a copy or which run it belongs to (run_id is not used)."""
    return f"{name}: workspace" + (f" at {source_commit}" if source_commit else "")


def change_message(paths, amended=False):
    """The commit message for a mutation: the subjects and top-level areas the changed
    files fall under, as an analysis agent's commit would name them, and never the
    mutation id or class, which a clone's log would otherwise show to an auditor."""
    areas = []
    for p in paths:
        # The workspace is one folder deep in the older shape (workspace/) and two in a
        # project with one folder per agent (analysis/output/).
        parts = Path(p).parts
        depth = 2 if parts[:2] == ("analysis", "output") else 1
        if len(parts) > depth + 2 and parts[depth] in ("artifacts", "figures"):
            area = "/".join(parts[:depth + 2])
        else:
            area = "/".join(parts[:depth + 1])
        if area not in areas:
            areas.append(area)
    what = ", ".join(areas) if areas else "workspace"
    return f"Update {what}" + (" (follow-up)" if amended else "")


SUBJECT_FILES = {"manifest.yaml", "README.md"}
SUBJECT_PATH = re.compile(r"^(?:workspace|analysis/output)/(artifacts|figures)/([^/]+)/(manifest\.yaml|README\.md)$")


def load_subject_identity(contract="/contract"):
    """The contract's tools/subject_identity.py as a module: the identity of an artifact
    or figure is the contract's definition, not Loki's (the pinned version differs
    between projects)."""
    import importlib.util
    path = Path(contract) / "tools" / "subject_identity.py"
    if not path.is_file():
        raise SystemExit(f"{path} does not exist; --changed-since needs the contract's subject_identity.py "
                         f"(contract 0.1.37 or later); pass --contract")
    spec = importlib.util.spec_from_file_location("subject_identity", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def identities_of(project, si):
    """{subject id: identity} of every artifact and figure under a project directory."""
    out = {}
    for sub in ("artifacts", "figures"):
        for mf in sorted((ws(project) / sub).glob("*/manifest.yaml")):
            out[str(si.subject_id(mf.parent))] = si.identity(mf.parent)
    return out


def resolve_commit(repo, commit):
    """The full sha of a commit of repo; exits when it is not one."""
    r = subprocess.run(["git", "-C", str(repo), "rev-parse", "--verify", "--quiet", f"{commit}^{{commit}}"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"{commit} is not a commit of {repo}")
    return r.stdout.strip()


def identities_at_commit(repo, commit, si):
    """{subject id: identity} of every artifact and figure as they were at a commit of
    the project's repository, read from the object store without a checkout: only
    the manifest and README of each subject enter the identity, so only those are
    extracted. Returns (resolved commit, identities)."""
    import tempfile
    resolved = resolve_commit(repo, commit)
    listed = git(repo, "ls-tree", "-r", "--name-only", resolved, "--", "workspace/artifacts", "workspace/figures",
                 "analysis/output/artifacts", "analysis/output/figures")
    with tempfile.TemporaryDirectory() as tmp:
        for rel in listed.splitlines():
            if not SUBJECT_PATH.match(rel):
                continue
            dst = Path(tmp) / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            blob = subprocess.run(["git", "-C", str(repo), "show", f"{resolved}:{rel}"], capture_output=True)
            if blob.returncode != 0:
                raise SystemExit(f"git show {resolved}:{rel} failed in {repo}:\n{blob.stderr.decode().strip()}")
            dst.write_bytes(blob.stdout)
        return resolved, identities_of(tmp, si)


def changed_subjects(project, repo, commit, si):
    """The artifacts and figures of the copy whose identity differs from the one they had
    at `commit` of the project's repository, or that did not exist then; and the ids
    that existed then but not now. Returns (resolved commit, changed ids, gone ids)."""
    resolved, then = identities_at_commit(repo, commit, si)
    now_ = identities_of(project, si)
    changed = sorted(sid for sid, ident in now_.items() if then.get(sid) != ident)
    gone = sorted(sid for sid in then if sid not in now_)
    return resolved, changed, gone


class Run:
    def __init__(self, run_dir):
        self.dir = Path(run_dir).resolve()
        self.project = self.dir / "project"
        self.snapshot_file = self.dir / "snapshot.yaml"
        self.truth_file = self.dir / "truth.yaml"
        self.baseline_file = self.dir / "baseline.yaml"
        self.mutations_dir = self.dir / "mutations"
        if not self.truth_file.exists():
            raise SystemExit(f"{self.dir} is not a Loki run (no truth.yaml)")

    def snapshot(self):
        return yaml.safe_load(self.snapshot_file.read_text())["files"]

    def changed_subjects(self):
        """The artifacts and figures a scoped run's faults go on (snapshot.yaml's
        changed_subjects), or None for a run that is not scoped."""
        s = yaml.safe_load(self.snapshot_file.read_text()) or {}
        return set(s["changed_subjects"]) if "changed_subjects" in s else None

    def citation_errors(self, doc):
        """citation_control_errors against the copy's claims.yaml."""
        return citation_control_errors(doc, claim_evidence(self.project))

    def candidates_line(self, doc):
        """candidates_line for this run's copy and scope."""
        return candidates_line(doc, project_subjects(self.project), claim_evidence(self.project), self.changed_subjects())

    def stale_baseline_lines(self, doc):
        """stale_baseline_lines for this run's baseline.yaml and auditors_at_start.yaml."""
        at_start_file = self.dir / "auditors_at_start.yaml"
        at_start = (yaml.safe_load(at_start_file.read_text()) or {}) if at_start_file.exists() else None
        baseline = yaml.safe_load(self.baseline_file.read_text()) if self.baseline_file.exists() else {}
        return stale_baseline_lines(baseline, at_start, doc.get("controls") or [])

    def subject_errors(self, doc):
        """unknown_subject_errors for this run's copy and scope."""
        return unknown_subject_errors(doc, project_subjects(self.project), self.changed_subjects())

    def truth(self):
        return yaml.safe_load(self.truth_file.read_text())

    def write_truth(self, doc):
        self.truth_file.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True))

    def changed_files(self):
        """[(path, before, after)] for every file that differs from the snapshot: edited, added (before None), removed (after None).

        The auditors' trees are not compared: what they write there is theirs.
        """
        before = self.snapshot()
        after = inventory(self.project)
        out = []
        for rel in sorted(set(before) | set(after)):
            b, a = before.get(rel), after.get(rel)
            if b != a and not theirs(rel):
                out.append((rel, b, a))
        return out

    def attributed(self):
        """{path: (mutation_id, sha256_after)} from the latest recorded mutation that touched each file."""
        out = {}
        for m in self.truth().get("mutations") or []:
            for f in m.get("files") or []:
                out[f["path"]] = (m["mutation_id"], f.get("sha256_after"))
        return out

    def unattributed(self):
        """[(path, before, after)] for every file whose current state no mutation has recorded.

        `before` is the state the last recorded mutation left (or the snapshot), so a
        file two mutations touch is attributed to both, each with its own change.
        """
        att = self.attributed()
        snap = self.snapshot()
        current = inventory(self.project)
        out = []
        for rel in sorted(set(snap) | set(current) | set(att)):
            last = att[rel][1] if rel in att else snap.get(rel)
            now_ = current.get(rel)
            if last != now_ and not theirs(rel):
                out.append((rel, last, now_))
        return out


def schema_errors(doc, schema_path):
    try:
        from jsonschema import Draft202012Validator as V
    except ImportError:  # the R image carries jsonschema 3.2
        from jsonschema import Draft7Validator as V
    schema = yaml.safe_load(Path(schema_path).read_text())
    return [f"{'/'.join(str(x) for x in e.absolute_path) or '<root>'}: {e.message}"
            for e in sorted(V(schema).iter_errors(doc), key=lambda e: list(e.absolute_path))]


def validate_truth(doc, schema_path=SCHEMA):
    """Return a list of schema and rule errors (empty when valid)."""
    errors = schema_errors(doc, schema_path)
    ids = [m["mutation_id"] for m in doc.get("mutations") or []]
    if len(ids) != len(set(ids)):
        errors.append("mutation_id values are not unique")
    for m in doc.get("mutations") or []:
        if m.get("class") == "other" and not m.get("class_note"):
            errors.append(f"{m['mutation_id']}: class other needs a class_note")
        errors += [f"{m['mutation_id']}: {e}" for e in expected_errors(m.get("expected") or {})]
        errors += [f"{m['mutation_id']}: {e}" for e in consequence_errors(m)]
    errors += control_errors(doc)
    return errors


def control_errors(doc):
    """A control is a subject left untouched, so Heimdall counts a finding on it as a
    false positive; a subject a mutation names, or a dependant resealed to one (a
    consequence, which Heimdall scores as collateral), is not untouched."""
    touched = {}
    for m in doc.get("mutations") or []:
        for s in m.get("subjects") or []:
            touched.setdefault(s, f"a subject of {m['mutation_id']}")
        for c in m.get("consequences") or []:
            if isinstance(c, dict):
                touched.setdefault(c.get("subject"), f"a consequence of {m['mutation_id']}")
    return [f"control {c} is {touched[c]}, not untouched" for c in doc.get("controls") or [] if c in touched]


def claim_evidence(project):
    """{claim id: [evidence ids]} from the copy's claims.yaml (`claims[].evidence[].id`);
    empty when the copy has no claims file."""
    claims = ws(project) / "claims" / "claims.yaml"
    if not claims.exists():
        return {}
    out = {}
    for c in (yaml.safe_load(claims.read_text()) or {}).get("claims") or []:
        if isinstance(c, dict) and c.get("claim_id"):
            out[str(c["claim_id"])] = [str(e["id"]) for e in c.get("evidence") or [] if isinstance(e, dict) and e.get("id")]
    return out


def cited_by_fault(doc, evidence):
    """{subject: why} for every subject a planted fault reaches by following a claim's
    evidence: a claim that cites a mutated subject or a consequence of one, and an
    artifact or figure that a mutated claim cites. An auditor that follows the
    citation can make a correct finding there, so such a subject cannot be a control.
    A subject a fault names or a consequence is left to control_errors."""
    touched = {}
    for m in doc.get("mutations") or []:
        for s in m.get("subjects") or []:
            touched.setdefault(str(s), f"a subject of {m['mutation_id']}")
        for c in m.get("consequences") or []:
            if isinstance(c, dict):
                touched.setdefault(str(c.get("subject")), f"a consequence of {m['mutation_id']}")
    out = {}
    for cid, ids in evidence.items():
        for e in ids:
            if e in touched and cid not in touched:
                out.setdefault(cid, f"{cid} cites {e} as evidence, and {e} is {touched[e]}")
            if cid in touched and touched[cid].startswith("a subject") and e not in touched:
                out.setdefault(e, f"{cid}, {touched[cid]}, cites {e} as evidence")
    return out


def citation_control_errors(doc, evidence):
    """The controls of `doc` that a fault reaches through a claim's evidence
    (cited_by_fault), each with the fault and the citation that made it ineligible."""
    reached = cited_by_fault(doc, evidence)
    return [f"control {c} is reached from a fault through a claim's evidence: {reached[c]}"
            for c in doc.get("controls") or [] if c in reached]


def control_candidates(doc, known, evidence, changed=None):
    """How many subjects a run's faults leave eligible as controls: (candidates, named,
    reached, eligible), where candidates are the copy's subjects (`known`; for a run
    scoped to `changed`, those changed subjects only), named those a fault
    names or reseals, reached those cited_by_fault excludes, and eligible the rest."""
    candidates = sorted(s for s in known if changed is None or s in changed)
    named = {str(s) for m in doc.get("mutations") or [] for s in m.get("subjects") or []}
    named |= {str(c.get("subject")) for m in doc.get("mutations") or [] for c in m.get("consequences") or [] if isinstance(c, dict)}
    reached = cited_by_fault(doc, evidence)
    named_c = [s for s in candidates if s in named]
    reached_c = [s for s in candidates if s in reached and s not in named]
    eligible = [s for s in candidates if s not in named and s not in reached]
    return candidates, named_c, reached_c, eligible


def candidates_line(doc, known, evidence, changed=None):
    """One line saying how many candidate controls the run's faults take away, the ones
    lost through a claim's evidence named: a scoped run whose controls nearly all
    disappear has a fault that is too central."""
    cand, named, reached, eligible = control_candidates(doc, known, evidence, changed)
    scope = "changed subjects" if changed is not None else "subjects of the copy"
    return (f"control candidates: {len(cand)} {scope}; {len(named)} named by a fault or consequence, "
            f"{len(reached)} reached through a claim's evidence" + (f" ({', '.join(reached)})" if reached else "")
            + f"; {len(eligible)} remain eligible")


def stale_baseline_entries(baseline, at_start, controls):
    """{auditor: (commit at start, {baseline commit: [controls]})} for every control
    whose baseline entry for an auditor was written by another auditor commit than
    the one `auditors_at_start.yaml` records for it. Heimdall matches a finding only
    against an entry from the commit that audited the copy (D-60), so a finding on
    such a control cannot be attributed. A control with no entry is not stale."""
    subjects = (baseline or {}).get("subjects") or {}
    out = {}
    for auditor, start in sorted(((at_start or {}).get("auditors") or {}).items()):
        start = str(start or "")
        for c in sorted(controls or []):
            entry = (subjects.get(c) or {}).get(auditor)
            if not isinstance(entry, dict) or not start:
                continue
            have = str(entry.get("evaluator_commit") or "none")
            n = min(len(have), len(start))
            if have == "none" or have[:n] != start[:n]:
                out.setdefault(auditor, (start, {}))[1].setdefault(have, []).append(c)
    return out


def stale_baseline_lines(baseline, at_start, controls):
    """The warning `controls` and `check` print: one line per auditor, saying which
    commit each side carries; a note instead when the driver has not yet written
    `auditors_at_start.yaml`, which it does when the audits start."""
    if not controls:
        return []
    if at_start is None:
        return ["note: no auditors_at_start.yaml yet, so the controls' baseline commits are not compared "
                "with the auditor commits that audit the copy; run `check` again once the audits have started"]
    lines = []
    for auditor, (start, by_commit) in stale_baseline_entries(baseline, at_start, controls).items():
        held = "; ".join(f"{have[:7]} for {', '.join(cs)}" for have, cs in sorted(by_commit.items()))
        n = sum(len(cs) for cs in by_commit.values())
        lines.append(f"warning: {n} control(s) have a {auditor} baseline entry from another auditor commit: "
                     f"the copy is audited at {start[:7]} (auditors_at_start.yaml), the baseline holds {held}; "
                     f"a {auditor} finding on them cannot be matched to the baseline until it is refreshed "
                     f"(baseline.py --refresh) from a source audited at {start[:7]}")
    return lines


def unknown_subject_errors(doc, known, changed=None):
    """The ids a truth names that the copy does not hold (`known`: its artifacts,
    figures and claims), which Heimdall could match to no result; and, for a run
    scoped to `changed` artifacts and figures, a mutated artifact or figure outside
    that list (every fault goes on one of them)."""
    known = set(known) | {"PROJECT"}
    errors = []
    for m in doc.get("mutations") or []:
        mid = m["mutation_id"]
        named = list(m.get("subjects") or []) + [c.get("subject") for c in m.get("consequences") or [] if isinstance(c, dict)]
        for a in (m.get("expected") or {}).get("auditors") or []:
            named += a.get("subjects") or []
        bad = sorted({str(s) for s in named if s not in known})
        if bad:
            errors.append(f"{mid}: not a subject of the copy: {', '.join(bad)}")
        if changed is not None:
            out = sorted(s for s in m.get("subjects") or [] if s != "PROJECT" and not CLAIM_ID.match(str(s)) and s not in changed)
            if out:
                errors.append(f"{mid}: the run is scoped to snapshot.yaml's changed_subjects, and {', '.join(out)} is not among them")
    bad = sorted(str(c) for c in doc.get("controls") or [] if c not in known)
    if bad:
        errors.append(f"controls not a subject of the copy: {', '.join(bad)}")
    return errors


CLAIM_ID = re.compile(r"^C[0-9]+$")
# A detection that names the project-level check: the check id (P-PROJECT-runnable)
# or PROJECT as a word.
PROJECT_CHECK = re.compile(r"\bP-PROJECT-|\bPROJECT\b")


def expected_errors(expected):
    """The rules on `expected` the schema cannot state: the primary auditor is one of
    the named auditors, each auditor is named once, each names its subjects in
    its own terms (the statistics auditor claims, every other auditor artifacts,
    figures or PROJECT), and an auditor whose detection names the project-level
    check lists PROJECT among its subjects, since Heimdall scores a finding on
    PROJECT only against a truth that names it (D-60)."""
    errors = []
    auditors = expected.get("auditors") or []
    names = [a.get("name") for a in auditors if isinstance(a, dict)]
    if len(names) != len(set(names)):
        errors.append("an auditor is named twice under expected.auditors")
    if expected.get("primary_auditor") not in names:
        errors.append(f"primary_auditor {expected.get('primary_auditor')!r} is not among expected.auditors")
    for a in auditors:
        if not isinstance(a, dict):
            continue
        subjects = [s for s in a.get("subjects") or [] if isinstance(s, str)]
        claims = [s for s in subjects if CLAIM_ID.match(s)]
        if a.get("name") == "statistics" and len(claims) != len(subjects):
            errors.append("the statistics auditor audits claims, so its subjects must be claim ids: "
                          + ", ".join(s for s in subjects if s not in claims))
        if a.get("name") != "statistics" and claims:
            errors.append(f"the {a.get('name')} auditor audits artifacts and figures, not claims: " + ", ".join(claims))
        if PROJECT_CHECK.search(str(a.get("detection") or "")) and "PROJECT" not in subjects:
            errors.append(f"the {a.get('name')} auditor's detection names the project-level check, so its subjects must include PROJECT")
    return errors


def consequence_errors(m):
    """The rules on `consequences` the schema cannot state: every file a consequence
    names is one the mutation lists under `files` (a reseal is a change of the copy),
    and a consequence is an artifact or figure, never a claim."""
    errors = []
    listed = {f.get("path") for f in m.get("files") or [] if isinstance(f, dict)}
    for c in m.get("consequences") or []:
        if not isinstance(c, dict):
            continue
        if CLAIM_ID.match(str(c.get("subject"))):
            errors.append(f"consequence {c.get('subject')}: a consequence is an artifact or figure whose declared input was resealed, not a claim")
        for p in c.get("files") or []:
            if p not in listed:
                errors.append(f"consequence {c.get('subject')}: {p} is not among the mutation's files")
    return errors


# The audit subtrees of a project, by the audit type each holds (audit_contract.md).
AUDIT_TREES = {"rationale": "rationale", "reproducibility": "reproducibility", "transforms": "transformation",
               "statistics": "statistics", "figures": "figure"}


def project_subjects(src):
    """Every artifact, figure and claim id of a project, from the manifests and claims.yaml."""
    w = ws(src)
    ids = []
    for sub, key in (("artifacts", "artifact_id"), ("figures", "figure_id")):
        for mf in sorted((w / sub).glob("*/manifest.yaml")):
            m = yaml.safe_load(mf.read_text()) or {}
            if m.get(key):
                ids.append(str(m[key]))
    claims = w / "claims" / "claims.yaml"
    if claims.exists():
        for c in (yaml.safe_load(claims.read_text()) or {}).get("claims") or []:
            if c.get("claim_id"):
                ids.append(str(c["claim_id"]))
    return ids


# The fields of a check the baseline keeps beside its id and status: what Heimdall
# reads "the same finding" from (D-46). Nothing else of a check (observed, evidence,
# method) is copied.
CHECK_FIELDS = ("cause", "expected", "description")


def baseline_check(c):
    """One check as the baseline records it: id, status, and cause, expected and
    description when the result has them."""
    out = {"check_id": str(c.get("check_id")), "status": c.get("status")}
    for k in CHECK_FIELDS:
        if c.get(k) is not None:
            out[k] = str(c[k])
    return out


def baseline_result(d):
    """One result as the baseline records it: status, evaluated_at, audit_id, the
    evaluator commit it was produced by (null when the result names none; Heimdall
    matches a finding against a baseline entry of the same auditor commit, D-60),
    and its checks."""
    ev = d.get("evaluator") if isinstance(d.get("evaluator"), dict) else {}
    return {
        "status": d.get("status"),
        "evaluated_at": str(d.get("evaluated_at")),
        "audit_id": str(d.get("audit_id")),
        "evaluator_commit": str(ev["commit"]) if ev.get("commit") is not None else None,
        "checks": [baseline_check(c) for c in d.get("checks") or [] if isinstance(c, dict)],
    }


def source_results(src):
    """({subject: {audit type: result}}, [audit types present]) from the source as it
    is now: every artifact, figure and claim of the source (unaudited ones as {}),
    plus every subject with a result under workspace/audit/ (each auditor's output/ in
    a project with one folder per agent)."""
    src = Path(src)
    audit = src / "workspace" / "audit"
    subjects = {sid: {} for sid in project_subjects(src)}
    types = []
    if per_agent(src):
        trees = [(name, src / folder / "output") for name, folder in sorted(AUDITOR_FOLDERS.items())]
    else:
        trees = [(t.name, t) for t in sorted(audit.iterdir())] if audit.is_dir() else []
    for name, tree in trees:
            if not tree.is_dir() or name not in AUDIT_TREES:
                continue
            atype = AUDIT_TREES[name]
            types.append(f"{atype} ({name})")
            for res in sorted(tree.glob("*/audit.yaml")):
                d = yaml.safe_load(res.read_text()) or {}
                subjects.setdefault(res.parent.name, {})[atype] = baseline_result(d)
    return subjects, types


def audit_baseline(src, run_id, recorded="at_snapshot", note=None):
    """The baseline document: per subject of the source, per audit type present under
    its workspace/audit/, the result current in that subtree (its audit.yaml) by
    status, evaluated_at, audit_id and evaluator commit, and every check of it by
    id, status, cause, expected and description. Reads nothing else from the results."""
    src = Path(src)
    subjects, types = source_results(src)
    commit, _ = git_commit(src)
    doc = {"run_id": run_id, "recorded_at": now(), "recorded": recorded}
    if note:
        doc["note"] = note
    doc.update({"source_project": {"path": str(src), "git_commit": commit or "none"},
                "audit_types": types, "subjects": subjects})
    return doc


def parse_refresh_items(items):
    """[(subject, audit type or None)] from `SUBJECT[:audit_type]` items, the audit type
    as baseline.yaml names it (`figure`, `transformation`, ...); exits on one it does
    not name. Repeats are kept once, in order."""
    known = sorted(set(AUDIT_TREES.values()))
    out = []
    for item in items:
        sid, _, atype = item.partition(":")
        if not sid:
            raise SystemExit(f"not refreshed; {item!r} names no subject")
        if atype and atype not in known:
            raise SystemExit(f"not refreshed; {item!r}: {atype!r} is not an audit type of baseline.yaml ({', '.join(known)})")
        pair = (sid, atype or None)
        if pair not in out:
            out.append(pair)
    return out


def subject_location(project, sid):
    """Where a subject lives, relative to the project root: an artifact's or figure's
    directory, or claims.yaml for a claim; None when the project has no such subject."""
    w = ws(project)
    for sub, key in (("artifacts", "artifact_id"), ("figures", "figure_id")):
        for mf in sorted((w / sub).glob("*/manifest.yaml")):
            m = yaml.safe_load(mf.read_text()) or {}
            if str(m.get(key)) == sid:
                return mf.parent.relative_to(project).as_posix()
    claims = w / "claims" / "claims.yaml"
    if claims.exists():
        for c in (yaml.safe_load(claims.read_text()) or {}).get("claims") or []:
            if str(c.get("claim_id")) == sid:
                return claims.relative_to(project).as_posix()
    return None


def subject_drift(src, snapshot_files, sid):
    """The files of a subject whose content in the source now differs from what the
    run's snapshot.yaml recorded: [(path, 'changed' | 'added' | 'removed')]. A subject
    the source no longer holds is every recorded file of it, removed. A claim's file
    is claims.yaml, so a claim drifts whenever any claim in it changed."""
    src = Path(src)
    loc = subject_location(src, sid)
    if loc is None:
        return [(f"every file of {sid}: the source holds no such subject now", "removed")]
    if (src / loc).is_dir():
        current = {f"{loc}/{p}": h for p, h in inventory(src / loc).items()}
        recorded = {p: h for p, h in snapshot_files.items() if p.startswith(loc + "/")}
    else:
        current = {loc: sha256(src / loc)}
        recorded = {p: h for p, h in snapshot_files.items() if p == loc}
    out = []
    for p in sorted(set(current) | set(recorded)):
        if p not in recorded:
            out.append((p, "added"))
        elif p not in current:
            out.append((p, "removed"))
        elif current[p] != recorded[p]:
            out.append((p, "changed"))
    return out


def refresh_baseline(doc, src, items, snapshot_files=None):
    """Re-read the named entries from the source as it is now, each result marked
    `recorded: refreshed` with its own `recorded_at`; the rest of the document stays as
    it was (an audit type new since the snapshot is added to audit_types). An item is
    `SUBJECT[:audit_type]`: with the type, that one entry; without it, every type the
    source holds for the subject. For a run whose copy was audited by a newer auditor
    commit than the baseline holds (D-60). With `snapshot_files` (the run's
    snapshot.yaml record), a subject whose files differ from what was recorded is
    refused, naming the files: a result read from a changed source is a result on
    different content, and no flag overrides that (D-61). Returns the items refreshed
    as strings; exits on a subject the source does not know."""
    wanted = parse_refresh_items(items)
    subjects, _ = source_results(src)
    unknown = sorted({sid for sid, _ in wanted} - set(subjects) - set(doc.get("subjects") or {}))
    if unknown:
        raise SystemExit("not refreshed; not a subject of the source or of the baseline: " + ", ".join(unknown))
    if snapshot_files is not None:
        drift = {sid: subject_drift(src, snapshot_files, sid) for sid in dict.fromkeys(sid for sid, _ in wanted)}
        drift = {sid: d for sid, d in drift.items() if d}
        if drift:
            lines = [f"  {sid}: " + ", ".join(f"{p} ({how})" for p, how in d) for sid, d in drift.items()]
            raise SystemExit("not refreshed; the source's files differ from what snapshot.yaml recorded, so its results are "
                             "on different content:\n" + "\n".join(lines))
    stamp = now()
    done = []
    tree_of = {atype: tree for tree, atype in AUDIT_TREES.items()}
    for sid, atype in wanted:
        results = subjects.get(sid) or {}
        if atype is not None:
            if atype not in results:
                raise SystemExit(f"not refreshed; the source holds no {atype} result for {sid}")
            results = {atype: results[atype]}
        for r in results.values():
            r.update({"recorded": "refreshed", "recorded_at": stamp})
        if atype is None:
            doc["subjects"][sid] = results
        else:
            doc["subjects"].setdefault(sid, {})[atype] = results[atype]
        for t in results:
            label = f"{t} ({tree_of[t]})"
            if label not in doc["audit_types"]:
                doc["audit_types"].append(label)
        done.append(sid if atype is None else f"{sid}:{atype}")
    return done


def validate_baseline(doc, schema_path=BASELINE_SCHEMA):
    """Return a list of schema and rule errors (empty when valid)."""
    errors = schema_errors(doc, schema_path)
    known = set(AUDIT_TREES.values())
    for sid, results in (doc.get("subjects") or {}).items():
        for atype in results or {}:
            if atype not in known:
                errors.append(f"{sid}: {atype!r} is not an audit type")
    return errors


def write_baseline(run_dir, doc):
    errors = validate_baseline(doc)
    if errors:
        raise SystemExit("baseline not written; it would not validate:\n  " + "\n  ".join(errors))
    (Path(run_dir) / "baseline.yaml").write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True))
    n = sum(1 for r in doc["subjects"].values() for _ in r)
    return f"baseline: {len(doc['subjects'])} subject(s), {n} result(s) over {len(doc['audit_types'])} audit type(s)"
