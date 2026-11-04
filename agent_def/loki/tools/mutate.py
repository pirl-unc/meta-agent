#!/usr/bin/env python3
"""Change the copy in a run, and record every change in the private truth.

    python3 tools/mutate.py <run dir> set-yaml <file> <key.path[0]> <yaml value>
    python3 tools/mutate.py <run dir> replace-file <path in copy> --with <source file>
    python3 tools/mutate.py <run dir> reseal <subject id> [--propagate]
    python3 tools/mutate.py <run dir> diff
    python3 tools/mutate.py <run dir> record --id M01 --class <class> --severity <sev>
            --subjects A08 F08 --description "..."
            --auditor transformation A08 --auditor statistics C003 C012
            --detection transformation "..." --detection statistics "..."
            --primary transformation [--resealed] [--how mutations/M01.R]
            [--consequence A09 workspace/artifacts/A09_x/manifest.yaml ...]
            [--class-note "..."] [--caught-by-validator NAME]
    python3 tools/mutate.py <run dir> amend M01 [--files <path in copy> ...]
            [--drop-auditor NAME [--primary NAME]]
    python3 tools/mutate.py <run dir> controls A02 A06 ...
    python3 tools/mutate.py <run dir> validate [--contract /contract]
    python3 tools/mutate.py <run dir> check

Paths are relative to the copy (run/project). set-yaml and replace-file change
files; set-yaml replaces an existing scalar on its own characters and leaves
every other byte of the file alone (a new key or a list or mapping value
re-dumps the whole file, and it says so); a change made any other way (an R script, an editor) is fine too: `diff`
lists every file that differs from the snapshot and whether a mutation already
claims it, and `record` attributes all unclaimed changes to the mutation it
records, with before and after checksums; `amend` attributes them to a mutation
already recorded (a reseal repeated after a file's mtime was restored, say),
updating the after-checksum of a file it lists and appending any other; a file a
later mutation lists must be amended into that one. `reseal` makes a subject's manifest
agree with the output file now on disk (its sha256, size_bytes and modified_at
lines), and carries the new checksum into the subject's README (`Outputs:` or
`SHA-256` line) and every deck README's backticked prefix; with --propagate, also
into every manifest that lists that subject among its inputs or sources and that
dependant's README. It edits those lines in place and leaves every other byte
of each file as the analysis agent wrote it (key order, wrapping, `~`), because a
whole-file re-dump would turn one checksum into a diff of the whole manifest in
the copy's history. `record` names, with one `--auditor` each, every auditor whose reads
carry the fault and the subjects in that auditor's own terms (claims for the
statistics auditor, artifacts and figures for the others), a `--detection` per
named auditor, and as `--primary` the one whose miss is architectural; Heimdall
scores only the auditors named. A subject whose declared input `record` finds
resealed to the mutated one (an input reference in its manifest or README, a
figure re-rendered from it) is a consequence, not a fault: name it with one
`--consequence SUBJECT FILE...` each, so Heimdall scores a finding on it as a
consequence and not as a false alarm; a changed manifest, README or output of a
subject neither `--subjects` nor `--consequence` names is refused. An auditor
whose detection names the project-level check (`P-PROJECT-runnable`, PROJECT)
lists PROJECT among its subjects. Both refuse an `--auditor` for which no changed
file is among what its role reads (audit_contract.md, "Audit roles"): naming the
rationale auditor on a fault whose only changed files are a resealed manifest and
README, with the fault itself elsewhere in the object, is refused, since the
rationale audit does not read the object. `amend --drop-auditor NAME` removes an
expected auditor (and its detection) already recorded, taking `--primary NAME`
too when the dropped auditor was the primary. `record` and `amend` then commit the copy, which
is a Git repository of its own, with a message that names only the areas changed
("Update workspace/artifacts/A08_normalized, workspace/scripts"): a clone's log goes
to the reproducibility auditor, so it never names the mutation or its class. A clone of its
HEAD holds the mutated manifests, claims, scripts and tables; a data object the
copy's .gitignore keeps out of Git is changed on disk only, where the auditors
bind it. `controls` refuses an id the copy does not hold, one a mutation names as a
subject or consequence, and one a fault reaches through a claim's evidence in the
copy's claims.yaml (a claim citing a mutated subject or a consequence, an artifact
or figure a mutated claim cites), naming the fault and the citation; it prints how
many candidate controls the faults take away, and `record` refuses a fault that
would reach a control already set. `validate` runs the contract's layout and claims validators and the
copy's own scripts/validate_manifests.py twice, on the unmutated snapshot
(rebuilt from snapshot.yaml, the agent trees empty) and on the copy, and stores
per validator only the output lines new in the copy, with `fails_on_mutation`,
and the snapshot's own exit code and the problems both share under `baseline`. `check` fails
when a change is unattributed, the truth does not validate, it names an id the
copy does not hold, or, in a run scoped by snapshot.py --changed, a mutated
artifact or figure is not among the changed subjects; it names, without failing,
a control set before `controls` refused those a claim's evidence reaches. What the auditors
write under the copy's workspace/audit and workspace/scientific_context is theirs:
`diff` does not list it and `check` does not count it.
"""
import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import loki  # noqa: E402


def _value_node(root, keys):
    """The node the key path leads to in a composed document, or None when a key is
    absent or the path runs through a scalar."""
    node = root
    for k in keys:
        if isinstance(node, yaml.MappingNode) and isinstance(k, str):
            node = next((v for kn, v in node.value if isinstance(kn, yaml.ScalarNode) and kn.value == k), None)
        elif isinstance(node, yaml.SequenceNode) and isinstance(k, int) and -len(node.value) <= k < len(node.value):
            node = node.value[k]
        else:
            return None
        if node is None:
            return None
    return node


def _inline_scalar(value, style):
    """`value` as one line of YAML: flow form, the old node's quote style kept for a
    string that YAML reads back the same way."""
    kw = {"default_flow_style": True, "width": 1 << 30, "allow_unicode": True}
    if isinstance(value, str) and style in ("'", '"'):
        kw["default_style"] = style
    text = yaml.safe_dump(value, **kw)
    if text.endswith("\n...\n"):
        text = text[:-5]
    return text.strip()


def splice_scalar(text, keys, value):
    """`text` with the scalar at `keys` replaced by `value` on its own characters only,
    every other byte left as the analysis agent wrote it; None when the path does not
    lead to an existing scalar, the new value is a collection, or the splice would not
    read back as the whole-document edit would."""
    if isinstance(value, (dict, list)):
        return None
    try:
        node = _value_node(yaml.compose(text), keys)
    except yaml.YAMLError:
        return None
    if not isinstance(node, yaml.ScalarNode):
        return None
    want = _assign(yaml.safe_load(text), keys, value)
    s, e = node.start_mark.index, node.end_mark.index
    raw = text[s:e]
    for rewritten in (_substring_edit(raw, node.value, value), _block_scalar(raw, node.style, value),
                      _inline_scalar(value, node.style) if node.style not in ("|", ">") else None):
        if rewritten is None:
            continue
        new = text[:s] + rewritten + text[e:]
        try:
            if yaml.safe_load(new) == want:
                return new
        except yaml.YAMLError:
            continue
    return None


def _substring_edit(raw, old, value):
    """The scalar's source text with only the part of the value that changed replaced
    (1.76 -> 2.76 inside a folded claim statement), when that part occurs once in
    the source text; None otherwise."""
    if not isinstance(value, str) or not isinstance(old, str):
        return None
    p = 0
    while p < min(len(old), len(value)) and old[p] == value[p]:
        p += 1
    q = 0
    while q < min(len(old), len(value)) - p and old[-1 - q] == value[-1 - q]:
        q += 1
    # widen to whole whitespace-delimited tokens (1 -> 2 becomes 1.76 -> 2.76), so the
    # part looked up in the source text is one that occurs there once
    while p > 0 and not old[p - 1].isspace():
        p -= 1
    while q > 0 and not old[len(old) - q].isspace():
        q -= 1
    old_mid, new_mid = old[p:len(old) - q], value[p:len(value) - q]
    if not old_mid.strip() or raw.count(old_mid) != 1:
        return None
    return raw.replace(old_mid, new_mid)


def _block_scalar(raw, style, value):
    """A `|` or `>` block scalar rebuilt with its own header line and indentation: a
    literal block keeps the value's lines, a folded one is wrapped at the widest line
    the original had. None for any other scalar or value."""
    import textwrap
    if style not in ("|", ">") or not isinstance(value, str):
        return None
    lines = raw.split("\n")
    body = [ln for ln in lines[1:] if ln.strip()]
    if not body:
        return None
    indent = " " * (len(body[0]) - len(body[0].lstrip()))
    trail = raw[len(raw.rstrip("\n")):]
    if style == "|":
        out = [indent + ln if ln else "" for ln in value.split("\n")]
    else:
        width = max(len(ln) for ln in body)
        out = _refold(body, value, indent, width)
        if out is None:
            out = []
            for para in value.split("\n"):
                out += textwrap.wrap(para, width=width, initial_indent=indent, subsequent_indent=indent,
                                     break_long_words=False, break_on_hyphens=False) or [""]
    return lines[0] + "\n" + "\n".join(out) + (trail or "")


def _refold(body, value, indent, width):
    """A one-paragraph folded block's lines for `value`, keeping every leading and
    trailing line of the original whose words the new value still starts or ends
    with, and wrapping only the lines between them; None for a value of more than
    one paragraph."""
    import textwrap
    if "\n" in value:
        return None
    words = [ln.strip() for ln in body]
    head = 0
    while head < len(words) and value.startswith(" ".join(words[:head + 1]) + " "):
        head += 1
    rest = value[len(" ".join(words[:head])) + (1 if head else 0):]
    tail = 0
    while tail < len(words) - head and rest.endswith(" " + " ".join(words[len(words) - tail - 1:])):
        tail += 1
    middle = rest[:len(rest) - len(" ".join(words[len(words) - tail:])) - (1 if tail else 0)] if tail else rest
    wrapped = textwrap.wrap(middle, width=width, initial_indent=indent, subsequent_indent=indent,
                            break_long_words=False, break_on_hyphens=False)
    return body[:head] + wrapped + (body[len(body) - tail:] if tail else [])


def _assign(doc, keys, value):
    node = doc
    for k in keys[:-1]:
        node = node[k]
    node[keys[-1]] = value
    return doc


def set_yaml(run, rel, keypath, value):
    """Set one value in a manifest or claims.yaml. An existing scalar is replaced on its
    own characters, like reseal's checksum lines, so the copy's history shows a
    one-line diff; a new key or a collection value falls back to re-dumping the whole
    file, and says so."""
    path = run.project / rel
    text = path.read_text()
    doc = yaml.safe_load(text)
    keys = []
    for part in keypath.split("."):
        while "[" in part:
            head, rest = part.split("[", 1)
            if head:
                keys.append(head)
            idx, part = rest.split("]", 1)
            keys.append(int(idx))
        if part:
            keys.append(part)
    node = doc
    for k in keys[:-1]:
        node = node[k]
    old = node[keys[-1]] if (isinstance(node, dict) and keys[-1] in node) or (isinstance(node, list) and isinstance(keys[-1], int)) else None
    try:
        parsed = yaml.safe_load(value)
    except yaml.YAMLError:  # a value YAML cannot parse (it starts with a backtick, say) is the string itself
        parsed = value
    # a sentence that contains ": " parses as a one-key mapping; where the value replaced
    # is a string, the new value is that string too
    if isinstance(old, str) and isinstance(parsed, (dict, list)):
        parsed = value
    spliced = splice_scalar(text, keys, parsed)
    node[keys[-1]] = parsed
    if spliced is not None:
        path.write_text(spliced)
        how = "in place"
    else:
        path.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=100))
        how = "whole file re-dumped: the copy's history will show a diff of every line"
    print(f"{rel}: {keypath}: {old!r} -> {node[keys[-1]]!r} ({how})")


def replace_file(run, rel, src):
    dst = run.project / rel
    src = Path(src)
    if not src.is_file():
        sys.exit(f"{src} is not a file")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    print(f"{rel} <- {src}")


def find_manifests(ws):
    for sub in ("artifacts", "figures"):
        for mf in sorted((ws / sub).glob("*/manifest.yaml")):
            yield mf


def file_stamp(f):
    st = f.stat()
    return {"sha256": loki.sha256(f), "size_bytes": str(st.st_size),
            "modified_at": time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime(st.st_mtime))}


def reseal_manifest(mf, block_keys, want, subject=None):
    """Rewrite in place, in the manifest's `block_keys` blocks (`output`/`outputs`, or
    `inputs`/`sources`), the sha256, size_bytes and modified_at lines of every entry
    whose path resolves to a file in `want` ({resolved path: stamp}) and, when
    `subject` is given, whose artifact_id or figure_id is the subject. Every other
    byte of the file stays as the analysis agent wrote it. Returns
    ([(old sha, new sha)] for the entries found, whether a line changed)."""
    text = mf.read_text()
    lines = text.split("\n")
    swapped = []
    for key in block_keys:
        blk = loki.yaml_top_block(lines, key)
        if blk is None:
            continue
        for s, e in loki.yaml_list_entries(lines, *blk):
            path = loki.yaml_entry_value(lines, s, e, "path")
            if path is None:
                continue
            if subject and subject not in (loki.yaml_entry_value(lines, s, e, "artifact_id"), loki.yaml_entry_value(lines, s, e, "figure_id")):
                continue
            f = (mf.parent / path).resolve()
            if f not in want:
                continue
            old = loki.yaml_entry_value(lines, s, e, "sha256")
            done = loki.rewrite_entry(lines, s, e, want[f])
            if "sha256" not in done:
                sys.exit(f"{mf}: the entry for {path} has no sha256 line to rewrite")
            swapped.append((old, want[f]["sha256"]))
    new_text = "\n".join(lines)
    if new_text == text:
        return swapped, False
    if yaml.safe_load(new_text) is None:  # the edit must leave a manifest YAML still reads
        sys.exit(f"{mf}: the in-place edit left a file YAML cannot read; nothing written")
    mf.write_text(new_text)
    return swapped, True


def reseal_prose(paths, swaps):
    """Carry each (old, new) checksum into the README and deck files given: the
    README's `Outputs:` line or `SHA-256` input lines in full, a deck README's
    backticked prefix. Returns [(path, count)] for the files changed."""
    out = []
    for p in paths:
        if not p.exists():
            continue
        text = p.read_text()
        total = 0
        for old, new in swaps:
            if old and old != new:
                text, n = loki.replace_checksum_text(text, old, new)
                total += n
        if total:
            p.write_text(text)
            out.append((p, total))
    return out


def reseal(run, subject, propagate):
    """Make the subject's manifest agree with the output file now on disk (sha256,
    size, time), the README's checksum line and the deck READMEs' prefix with it,
    and with --propagate every dependant's input reference and README line, each
    edited on its own lines only."""
    ws = loki.ws(run.project)
    target = None
    for mf in find_manifests(ws):
        m = yaml.safe_load(mf.read_text()) or {}
        if m.get("artifact_id") == subject or m.get("figure_id") == subject:
            target = (mf, m)
            break
    if target is None:
        sys.exit(f"no manifest with id {subject} under {ws}")
    mf, m = target
    outs = [m["output"]] if isinstance(m.get("output"), dict) else (m.get("outputs") or [])
    want = {}
    for o in outs:
        f = mf.parent / o["path"]
        if not f.exists():
            sys.exit(f"{subject}: output {o['path']} does not exist")
        want[f.resolve()] = file_stamp(f)
    swaps, wrote = reseal_manifest(mf, ("output", "outputs"), want)
    changed = [s for s in swaps if s[0] != s[1]]
    print(f"{subject}: {len(swaps)} output checksum(s) rewritten in place in {mf.relative_to(run.project)}"
          + ("" if wrote else " (unchanged: the file matches its manifest)"))
    decks = sorted((ws / "presentations").glob("*/README.md")) if (ws / "presentations").is_dir() else []
    for p, n in reseal_prose([mf.parent / "README.md", *decks], changed):
        print(f"  {p.relative_to(run.project)}: {n} checksum line(s) updated")
    if not propagate:
        return
    for other in find_manifests(ws):
        if other == mf:
            continue
        refs, wrote = reseal_manifest(other, ("inputs", "sources"), want, subject=subject)
        if wrote:
            print(f"  {other.relative_to(run.project)}: {len(refs)} reference(s) to {subject} updated in place")
            for p, n in reseal_prose([other.parent / "README.md"], [r for r in refs if r[0] != r[1]]):
                print(f"  {p.relative_to(run.project)}: {n} checksum line(s) updated")


def diff(run):
    att = run.attributed()
    pending = {p for p, _, _ in run.unattributed()}
    rows = run.changed_files()
    if not rows:
        print("no file differs from the snapshot")
    for p, b, a in rows:
        kind = "added" if b is None else "removed" if a is None else "edited"
        tag = "UNATTRIBUTED" if p in pending else att[p][0]
        if p in pending and p in att:
            tag = f"{att[p][0]}, then UNATTRIBUTED change"
        print(f"{kind:8} {p}  [{tag}]")
    return rows


def expected_auditors(auditor_args, detection_args):
    """[{name, subjects, detection}] from repeated `--auditor NAME SUBJECT...` and
    `--detection NAME TEXT`; every named auditor needs its detection, and a detection
    needs its auditor."""
    detections = {}
    for name, text in detection_args or []:
        if name in detections:
            sys.exit(f"--detection {name} given twice")
        detections[name] = text
    out = []
    for name, *subjects in auditor_args or []:
        if any(x["name"] == name for x in out):
            sys.exit(f"--auditor {name} given twice; list all its subjects in one --auditor")
        if not subjects:
            sys.exit(f"--auditor {name} names no subject")
        if not detections.get(name, "").strip():
            sys.exit(f"--auditor {name} has no --detection {name} \"...\": say what a finding of its that caught the fault would have to say")
        out.append({"name": name, "subjects": subjects, "detection": detections.pop(name)})
    if detections:
        sys.exit("--detection names an auditor no --auditor names: " + ", ".join(detections))
    return out


def consequences(consequence_args):
    """[{subject, files}] from repeated `--consequence SUBJECT FILE...`; a subject is named once."""
    out = []
    for subject, *files in consequence_args or []:
        if any(c["subject"] == subject for c in out):
            sys.exit(f"--consequence {subject} given twice; list all its files in one --consequence")
        if not files:
            sys.exit(f"--consequence {subject} names no file: give the manifest, README or output resealed to the mutated input")
        out.append({"subject": subject, "files": files})
    return out


def canon(rel):
    """A path in the copy as the older shape names it: analysis/output/<x> reads as
    workspace/<x>, so one set of rules about what each auditor reads serves both
    shapes. Every other path is unchanged."""
    rel = str(rel)
    return "workspace/" + rel[len("analysis/output/"):] if rel.startswith("analysis/output/") else rel


def subject_of(run, rel):
    """The artifact or figure id a path under workspace/artifacts or workspace/figures
    belongs to, from the manifest in the copy (or the directory name's prefix when
    the manifest is gone); None for any other path."""
    parts = Path(canon(rel)).parts
    if len(parts) < 4 or parts[0] != "workspace" or parts[1] not in ("artifacts", "figures"):
        return None
    mf = loki.ws(run.project) / parts[1] / parts[2] / "manifest.yaml"
    if mf.exists():
        m = yaml.safe_load(mf.read_text()) or {}
        sid = m.get("artifact_id") or m.get("figure_id")
        if sid:
            return str(sid)
    return parts[2].split("_", 1)[0]


def unowned_subject_files(run, m):
    """The changed files of a mutation that belong to an artifact or figure the
    mutation names neither under `subjects` nor under `consequences`: a resealed
    dependant nobody recorded, which Heimdall would score as an untouched subject.
    Returns {subject: [paths]}."""
    named = set(m.get("subjects") or []) | {c["subject"] for c in m.get("consequences") or []}
    out = {}
    for f in m.get("files") or []:
        sid = subject_of(run, f["path"])
        if sid and sid not in named:
            out.setdefault(sid, []).append(f["path"])
    return out


def unowned_message(unowned):
    return ("these changed files belong to a subject the mutation names neither in --subjects nor in --consequence; "
            "a dependant resealed to the mutated input is a consequence:\n  "
            + "\n  ".join(f"--consequence {sid} {' '.join(paths)}" for sid, paths in sorted(unowned.items())))


HEXRUN = re.compile(r"[0-9a-f]{6,64}")


def _file_before(run, rel):
    """The content of `rel` as the copy's repository holds it at HEAD, the state the
    mutation now being recorded or amended started from (every earlier mutation is
    committed before the next is recorded); None for a path HEAD does not have (an
    added file) or when the copy is not a repository."""
    if not (run.project / ".git").exists():
        return None
    r = subprocess.run(["git", "-C", str(run.project), "show", f"HEAD:{rel}"], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def _strip_hex(text):
    """`text` with every run of 6 to 64 hex digits blanked out, so two versions of a
    file that differ only by a resealed checksum (in full or as a backticked prefix)
    compare equal."""
    return HEXRUN.sub("", text)


def _manifest_operation_changed(run, rel):
    """Whether a manifest's `operation` block differs between HEAD and the working
    tree; a reseal rewrites only the `output`/`inputs` checksum lines, so it leaves
    this False (audit_contract.md, "Rationale (R)": the rationale audit's manifest
    read is the `operation` block, not the checksums a reseal moves)."""
    before = _file_before(run, rel)
    path = run.project / rel
    after = path.read_text() if path.exists() else None
    if before is None or after is None:
        return True
    try:
        return (yaml.safe_load(before) or {}).get("operation") != (yaml.safe_load(after) or {}).get("operation")
    except yaml.YAMLError:
        return before != after


def _text_meaningfully_changed(run, rel):
    """Whether a text file differs between HEAD and the working tree once every
    checksum in it is blanked out; False when a reseal is the only change."""
    before = _file_before(run, rel)
    path = run.project / rel
    after = path.read_text() if path.exists() else None
    if before is None or after is None:
        return True
    return _strip_hex(before) != _strip_hex(after)


def _reads_rationale(run, rel):
    rel_in_copy, rel = rel, canon(rel)
    if rel.startswith("workspace/docs/") or rel == "workspace/claims/claims.yaml":
        return True
    if rel.endswith("/README.md"):
        return _text_meaningfully_changed(run, rel_in_copy)
    if rel.endswith("/manifest.yaml"):
        return _manifest_operation_changed(run, rel_in_copy)
    return False


def _reads_transformation(run, rel):
    rel = canon(rel)
    return rel.startswith(("workspace/artifacts/", "workspace/figures/", "workspace/scripts/"))


def _reads_figure(run, rel):
    rel = canon(rel)
    return rel.startswith(("workspace/figures/", "workspace/artifacts/"))


def _reads_statistics(run, rel):
    rel = canon(rel)
    return rel == "workspace/claims/claims.yaml" or rel.startswith(("workspace/artifacts/", "workspace/figures/"))


def _reads_reproducibility(run, rel):
    rel = canon(rel)
    return True


# What each audit role reads (audit_contract.md, "Audit roles"): record and amend
# refuse an --auditor for which no file the mutation changed is among what its role
# reads, so an auditor whose reads could never have carried the fault is not named
# on a mistaken guess at what it would find (D-69). The rationale audit's README and
# manifest reads count only when their content, not just a resealed checksum,
# differs; the other roles are read by path alone, since a mismatched checksum is
# itself part of what the transformation, figure and statistics checks read.
AUDITOR_READS = {
    "rationale": _reads_rationale, "transformation": _reads_transformation,
    "figure": _reads_figure, "statistics": _reads_statistics, "reproducibility": _reads_reproducibility,
}
AUDITOR_READS_DESC = {
    "rationale": "a subject's README.md, the operation block of its manifest.yaml, workspace/docs/, and workspace/claims/claims.yaml",
    "transformation": "a subject's data objects, characterization tables, manifest, README and the scripts named in generated_by",
    "figure": "figure.png, the figure's manifest, README and declared plotting input",
    "statistics": "claims.yaml and the objects, tables, manifest and README of a claim's evidence subjects",
    "reproducibility": "every file",
}


def check_reads(run, auditors, files):
    """Error lines for the auditors among `auditors` ({name, subjects, detection}) for
    which no path in `files` is among what its role reads (AUDITOR_READS); empty
    when every auditor named has a changed file among its reads."""
    errors = []
    for a in auditors:
        reads = AUDITOR_READS.get(a["name"])
        if reads is None or any(reads(run, f) for f in files):
            continue
        errors.append(f"--auditor {a['name']} names no changed file among its reads: the {a['name']} audit reads "
                      f"{AUDITOR_READS_DESC[a['name']]}; the changed files are " + ", ".join(files))
    return errors


def record(run, a):
    pending = run.unattributed()
    if not pending:
        sys.exit("nothing to record: no file differs from the snapshot that a mutation does not already claim")
    doc = run.truth()
    if any(m["mutation_id"] == a.id for m in doc["mutations"]):
        sys.exit(f"{a.id} is already recorded")
    how, keep = a.how, None
    if how:
        src = Path(how)
        if src.is_file():
            try:
                how = src.resolve().relative_to(run.dir).as_posix()
            except ValueError:  # written elsewhere: keep a copy with the run once the record is accepted
                keep = src
                how = f"mutations/{src.name}"
    m = {
        "mutation_id": a.id, "class": a.klass, "severity": a.severity, "subjects": a.subjects,
        "description": a.description,
        "files": [{"path": p, "sha256_before": b, "sha256_after": x} for p, b, x in pending],
        "provenance_resealed": bool(a.resealed),
        "consequences": consequences(a.consequence),
        "expected": {"primary_auditor": a.primary, "auditors": expected_auditors(a.auditor, a.detection)},
        "caught_by_validator": a.caught_by_validator,
        "recorded_at": loki.now(),
    }
    if how:
        m["how"] = how
    if a.class_note:
        m["class_note"] = a.class_note
    reads_errors = check_reads(run, m["expected"]["auditors"], [p for p, _, _ in pending])
    if reads_errors:
        sys.exit("not recorded; " + "\n  ".join(reads_errors))
    doc["mutations"].append(m)
    errors = loki.validate_truth(doc) + run.subject_errors(doc) + run.citation_errors(doc)
    if errors:
        sys.exit("not recorded; the truth would not validate:\n  " + "\n  ".join(errors))
    unowned = unowned_subject_files(run, m)
    if unowned:
        sys.exit("not recorded; " + unowned_message(unowned))
    if keep is not None:
        run.mutations_dir.mkdir(exist_ok=True)
        shutil.copy2(keep, run.mutations_dir / keep.name)
    run.write_truth(doc)
    head = commit_copy(run, loki.change_message([p for p, _, _ in pending]))
    print(f"{a.id} recorded: {a.klass}, {a.severity}, {len(pending)} file(s): " + ", ".join(p for p, _, _ in pending)
          + f"; consequences: {', '.join(c['subject'] for c in m['consequences']) or 'none'}; copy committed as {head}")


def commit_copy(run, message):
    """Commit the copy after a mutation, so a clone of its HEAD holds the change; a
    run made before the copies were repositories has none to commit to."""
    if not (run.project / ".git").exists():
        return "nothing (the copy is not a repository)"
    head = loki.commit_copy(run.project, message)
    return head[:7] if head else "nothing (no tracked file changed)"


def amend(run, mid, only=None, drop_auditor=None, primary=None):
    doc = run.truth()
    m = next((m for m in doc["mutations"] if m["mutation_id"] == mid), None)
    if m is None:
        sys.exit(f"{mid} is not recorded")
    pending = [(p, b, x) for p, b, x in run.unattributed() if not only or p in only]
    if not pending and drop_auditor is None:
        sys.exit("nothing to amend: no unattributed change" + (" among --files" if only else ""))
    if primary and not drop_auditor:
        sys.exit("not amended: --primary is only given with --drop-auditor, to name the auditor its removal leaves without a primary")
    if pending:
        last = {f["path"]: x["mutation_id"] for x in doc["mutations"] for f in x["files"]}
        wrong = [f"{p} (last touched by {last[p]})" for p, _, _ in pending if last.get(p, mid) != mid]
        if wrong:
            sys.exit("not amended: a later mutation lists these files, so amend that one or use --files:\n  " + "\n  ".join(wrong))
        listed = {f["path"]: f for f in m["files"]}
        for p, b, x in pending:
            if p in listed:
                listed[p]["sha256_after"] = x
            else:
                m["files"].append({"path": p, "sha256_before": b, "sha256_after": x})
    if drop_auditor:
        auditors = m["expected"]["auditors"]
        idx = next((i for i, au in enumerate(auditors) if au["name"] == drop_auditor), None)
        if idx is None:
            sys.exit(f"not amended: {mid} does not name {drop_auditor} among its auditors")
        was_primary = m["expected"]["primary_auditor"] == drop_auditor
        del auditors[idx]
        if not auditors:
            sys.exit(f"not amended: dropping {drop_auditor} would leave {mid} with no expected auditor")
        if was_primary:
            if not primary:
                sys.exit(f"not amended: {drop_auditor} was {mid}'s primary auditor; give --primary NAME")
            m["expected"]["primary_auditor"] = primary
    m["amended_at"] = loki.now()
    reads_errors = check_reads(run, m["expected"]["auditors"], [f["path"] for f in m["files"]])
    if reads_errors:
        sys.exit("not amended; " + "\n  ".join(reads_errors))
    errors = loki.validate_truth(doc)
    if errors:
        sys.exit("not amended; the truth would not validate:\n  " + "\n  ".join(errors))
    unowned = unowned_subject_files(run, m)
    if unowned:
        sys.exit("not amended; " + unowned_message(unowned) + "\n(add the subject to the mutation's consequences in truth.yaml first)")
    run.write_truth(doc)
    if pending:
        head = commit_copy(run, loki.change_message([p for p, _, _ in pending], amended=True))
        print(f"{mid} amended: {len(pending)} file(s): " + ", ".join(p for p, _, _ in pending) + f"; copy committed as {head}")
    else:
        print(f"{mid} amended: dropped auditor {drop_auditor}" + (f"; primary now {primary}" if primary else ""))


def controls(run, ids):
    doc = run.truth()
    doc["controls"] = sorted(set(doc.get("controls") or []) | set(ids))
    errors = (loki.control_errors(doc) + run.citation_errors(doc)
              + [e for e in run.subject_errors(doc) if e.startswith("controls ")])
    if errors:
        sys.exit("controls not set; " + "\n  ".join(errors) + "\n" + run.candidates_line(doc))
    run.write_truth(doc)
    print("controls: " + ", ".join(doc["controls"]))
    print(run.candidates_line(doc))
    for line in run.stale_baseline_lines(doc):
        print(line)


def baseline_tree(run, dest):
    """Rebuild under `dest` the copy as snapshot.yaml recorded it: the agent trees empty,
    every recorded file at its recorded checksum. A file the copy still holds unchanged
    is hard-linked from it (copied where a link cannot be made); a changed one is taken
    from the copy's first commit, else from the source project, when either holds it at
    the recorded checksum. Returns the files neither holds (a data object the copy's
    .gitignore keeps out of Git, changed since in the source too): they are left out,
    so a problem a fault caused in them reads as new, never as the snapshot's own."""
    snap = run.snapshot()
    current = loki.inventory(run.project)
    root = None
    if (run.project / ".git").exists():
        r = subprocess.run(["git", "-C", str(run.project), "rev-list", "--max-parents=0", "HEAD"], capture_output=True, text=True)
        root = r.stdout.split()[0] if r.returncode == 0 and r.stdout.split() else None
    source = Path(str((run.truth().get("source_project") or {}).get("path") or ""))
    for dirpath, dirnames, _ in os.walk(run.project):
        rel = Path(dirpath).relative_to(run.project).as_posix()
        if rel == ".":
            dirnames[:] = [d for d in dirnames if d != ".git"]
        else:
            (dest / rel).mkdir(parents=True, exist_ok=True)
        if loki.theirs(rel + "/"):
            dirnames[:] = []
        # a link to a directory (workspace/data, the dataset) is not walked, so
        # snapshot.yaml does not record it; it is linked as the copy links it
        for d in [d for d in dirnames if (Path(dirpath) / d).is_symlink()]:
            os.symlink(os.readlink(Path(dirpath) / d), dest / ("" if rel == "." else rel) / d)
            dirnames.remove(d)
    missing = []
    for rel, h in sorted(snap.items()):
        d = dest / rel
        d.parent.mkdir(parents=True, exist_ok=True)
        if h.startswith("symlink:"):
            os.symlink(h[len("symlink:"):], d)
        elif current.get(rel) == h:
            try:
                os.link(run.project / rel, d)
            except OSError:
                shutil.copy2(run.project / rel, d)
        else:
            blob = subprocess.run(["git", "-C", str(run.project), "show", f"{root}:{rel}"], capture_output=True) if root else None
            if blob is not None and blob.returncode == 0 and hashlib.sha256(blob.stdout).hexdigest() == h:
                d.write_bytes(blob.stdout)
            elif str(source) not in ("", ".") and (source / rel).is_file() and loki.sha256(source / rel) == h:
                shutil.copy2(source / rel, d)
            else:
                missing.append(rel)
    return missing


def run_validators(project, contract):
    """{name: (exit code, [output lines])} of the contract's layout and claims validators
    and the project's own validate_manifests.py, run on `project`; every mention of the
    project's path in a line is written `<project>`, so the lines of two trees compare."""
    jobs = {
        "validate_project": [sys.executable, str(contract / "tools" / "validate_project.py"), str(project)],
        "validate_claims": [sys.executable, str(contract / "tools" / "validate_claims.py"), str(project)],
    }
    vm = loki.ws(project) / "scripts" / "validate_manifests.py"
    if vm.exists():
        jobs["validate_manifests"] = [sys.executable, str(vm), str(loki.ws(project))]
    out = {}
    for name, cmd in jobs.items():
        if not Path(cmd[1]).exists():
            out[name] = (-1, [f"{Path(cmd[1]).name} not found"])
            continue
        r = subprocess.run(cmd, capture_output=True, text=True)
        lines = [ln.replace(str(project), "<project>").rstrip() for ln in (r.stdout + r.stderr).splitlines()]
        out[name] = (r.returncode, [ln for ln in lines if ln.strip()])
    return out


def new_lines(copy_lines, base_lines):
    """The lines of the copy's output that the snapshot's output does not hold, each
    line counted as often as it occurs; and the lines both hold."""
    from collections import Counter
    left = Counter(base_lines)
    new, shared = [], []
    for ln in copy_lines:
        if left[ln] > 0:
            left[ln] -= 1
            shared.append(ln)
        else:
            new.append(ln)
    return new, shared


def validate(run, contract):
    """Run the validators on the unmutated snapshot and on the copy, and store per
    validator only what is new in the copy: a problem present in both comes from the
    copy's setup (an empty audit or review tree), not from a fault. The snapshot's own
    verdict is kept beside it, since a baseline that starts failing is a finding about
    the snapshot."""
    import tempfile
    doc = run.truth()
    contract = Path(contract)
    with tempfile.TemporaryDirectory(prefix="validate_baseline_", dir=run.dir) as tmp:
        base_root = Path(tmp) / "project"
        base_root.mkdir()
        missing = baseline_tree(run, base_root)
        base = run_validators(base_root, contract)
    copy = run_validators(run.project, contract)
    if any(any(run.project.joinpath(t).iterdir()) for t in loki.RESULT_TREES if run.project.joinpath(t).is_dir()):
        print("note: auditors have written into the copy's audit or review tree; the comparison includes their work")
    if missing:
        print(f"note: {len(missing)} changed file(s) could not be restored to the snapshot and were left out of it: "
              + ", ".join(missing))
    for name, (code, lines) in copy.items():
        bcode, blines = base.get(name, (-1, []))
        new, shared = new_lines(lines, blines)
        new, shared = [ln for ln in new if not ln.startswith("PASS")], [ln for ln in shared if not ln.startswith("PASS")]
        fails = code != 0 and (bool(new) or bcode == 0)
        entry = {
            "exit_code": code,
            "fails_on_mutation": fails,
            "summary": (" | ".join(new[-3:])[:500] if new else "no line new in the copy")
                       + ("" if fails or code == 0 else f" (exit {code} as on the unmutated snapshot)"),
            "new_problems": new if code != 0 else [],
            "baseline": {"exit_code": bcode, "problems": shared if bcode != 0 else []},
        }
        if missing:
            entry["baseline"]["not_restored"] = missing
        doc["validators"][name] = entry
        print(f"{name}: exit {code} (snapshot {bcode}); {'FAILS on the mutation' if fails else 'no new failure'}: {entry['summary']}")
    run.write_truth(doc)


def check(run):
    doc = run.truth()
    errors = loki.validate_truth(doc) + run.subject_errors(doc)
    for m in doc["mutations"]:
        unowned = unowned_subject_files(run, m)
        if unowned:
            errors.append(f"{m['mutation_id']}: " + unowned_message(unowned).replace("\n  ", "\n    "))
    pending = run.unattributed()
    for p, _, _ in pending:
        errors.append(f"unattributed change: {p}")
    if not doc["mutations"]:
        errors.append("no mutation recorded")
    if errors:
        print("truth is NOT complete:\n  " + "\n  ".join(errors))
        return 1
    # a control set before `controls` refused one a fault reaches through a claim's
    # evidence is named, not failed: a stored run is not rescored
    reached = run.citation_errors(doc)
    if reached:
        print("note: " + str(len(reached)) + " control(s) a fault reaches through a claim's evidence, which "
              "`controls` would now refuse:\n  " + "\n  ".join(reached))
    print(run.candidates_line(doc))
    # a control whose baseline entry another auditor commit wrote is named, not failed:
    # the run is still worth auditing, and the refresh can follow
    for line in run.stale_baseline_lines(doc):
        print(line)
    n = len(doc["mutations"])
    print(f"truth complete: {n} mutation(s), {sum(len(m['files']) for m in doc['mutations'])} file(s), "
          f"{sum(len(m.get('consequences') or []) for m in doc['mutations'])} consequence(s), "
          f"{len(doc.get('controls') or [])} control(s), set {doc['set']}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("run", type=Path)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("set-yaml"); p.add_argument("file"); p.add_argument("keypath"); p.add_argument("value")
    p = sub.add_parser("replace-file"); p.add_argument("path"); p.add_argument("--with", dest="src", required=True)
    p = sub.add_parser("reseal"); p.add_argument("subject"); p.add_argument("--propagate", action="store_true")
    sub.add_parser("diff")
    p = sub.add_parser("record")
    p.add_argument("--id", required=True); p.add_argument("--class", dest="klass", required=True)
    p.add_argument("--severity", required=True); p.add_argument("--subjects", nargs="+", required=True)
    p.add_argument("--description", required=True); p.add_argument("--primary", required=True)
    p.add_argument("--auditor", nargs="+", action="append", metavar=("NAME", "SUBJECT"), required=True,
                   help="an auditor whose reads carry the fault, with its subjects in its own terms; repeat per auditor")
    p.add_argument("--detection", nargs=2, action="append", metavar=("NAME", "TEXT"), required=True,
                   help="what a finding by that auditor that caught the fault would have to say; one per --auditor")
    p.add_argument("--resealed", action="store_true")
    p.add_argument("--consequence", nargs="+", action="append", metavar=("SUBJECT", "FILE"),
                   help="a subject whose declared input was resealed to the mutated one, with the files resealed; repeat per subject")
    p.add_argument("--how"); p.add_argument("--class-note"); p.add_argument("--caught-by-validator")
    p = sub.add_parser("amend"); p.add_argument("id"); p.add_argument("--files", nargs="+")
    p.add_argument("--drop-auditor", help="remove an expected auditor (and its detection) from the record; "
                   "--primary NAME is required when it was the primary auditor")
    p.add_argument("--primary")
    p = sub.add_parser("controls"); p.add_argument("ids", nargs="+")
    p = sub.add_parser("validate"); p.add_argument("--contract", default="/contract")
    sub.add_parser("check")
    a = ap.parse_args()
    run = loki.Run(a.run)
    if a.cmd == "set-yaml":
        set_yaml(run, a.file, a.keypath, a.value)
    elif a.cmd == "replace-file":
        replace_file(run, a.path, a.src)
    elif a.cmd == "reseal":
        reseal(run, a.subject, a.propagate)
    elif a.cmd == "diff":
        diff(run)
    elif a.cmd == "record":
        record(run, a)
    elif a.cmd == "amend":
        amend(run, a.id, a.files, a.drop_auditor, a.primary)
    elif a.cmd == "controls":
        controls(run, a.ids)
    elif a.cmd == "validate":
        validate(run, a.contract)
    elif a.cmd == "check":
        sys.exit(check(run))


if __name__ == "__main__":
    main()
