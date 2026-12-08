#!/usr/bin/env python3
"""Which kept downloads carry no record of where they came from.

ARC-E28 to ARC-E34: a file an agent retrieves from outside the system and keeps
lives in a directory of its own with a `README.md` stating where it came from, why
it was needed, when it arrived, and the commands that would fetch it again. The
`download-provenance` skill is the procedure; this reports where it was not
followed.

What is checkable and what is not. That a record exists, that it names a source or
a retrieval command, and that it carries a date are read from the files. *Why* the
download was needed is prose a reader judges, so a directory can pass here and still
have a record that says nothing useful. The reason is reported as unchecked rather
than guessed at.

A directory whose record says in those words that it holds "not a download" is taken
at its word and its facts are not checked: a curated record, a request, or any
document the project wrote rather than fetched (DLP-R09). A loose file at a root is
likewise passed over when the root's README names it and carries that phrase.

A store with its own machine-readable record satisfies ARC-E33: `BUILD.yaml` in the
lab reference store, `provenance.yaml` in a project's reference folder. Either one
counts, and its keys are read instead of the README's prose.

    python3 tools/download_records.py                  # every root below
    python3 tools/download_records.py --root /references
    python3 tools/download_records.py --quiet          # only what is wrong

Exit status 1 when a kept download has no record or an incomplete one, 0 when every
directory checked carries one, 2 when no root could be read.
"""
import argparse
import datetime
import pathlib
import re
import sys

import yaml
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
from work_area import read_yaml  # noqa: E402  '{root}' filled from system/config.yaml

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import project_paths  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
RECORDS = ("BUILD.yaml", "provenance.yaml", "README.md")
# Not payload: the record itself, a generated index, and version control.
NOT_PAYLOAD = {"README.md", "BUILD.yaml", "provenance.yaml", "index.tsv", ".gitignore"}
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "bin", "tools", "tests", ".ipynb_checkpoints"}
# A source or a way back to it.
# A record may declare that the directory holds material this project wrote rather
# than fetched. The phrase is the convention DLP-R09 asks for.
NOT_A_DOWNLOAD = re.compile(r"not a download|not downloads|not a kept download", re.I)
SOURCE = re.compile(r"https?://|ftp://|git clone|git@|wget |curl |rsync |aws s3|scp |"
                    r"\bdoi\b|accession|msigdbr|BiocFileCache|download\.file|GET /", re.I)
DATE = re.compile(r"\b(19|20)\d{2}-\d{2}-\d{2}\b|\b(19|20)\d{2}\b")
# Keys a machine-readable record uses for each fact.
RANK = {True: 2, None: 1, False: 0}
KEYS = {"source": ("source", "url", "urls", "command", "commands", "fetched_by", "from"),
        "date": ("date", "fetched_at", "downloaded_at", "imported_at"),
        "reason": ("why", "reason", "requested_by", "needed_for", "what", "asked_by")}


def _text(path):
    """A record's text, or empty when it cannot be read."""
    try:
        return path.read_text(errors="replace")
    except OSError:
        return ""


def payload(directory):
    """The files in this directory that are not its own record."""
    return [f for f in sorted(directory.iterdir())
            if f.is_file() and f.name not in NOT_PAYLOAD and not f.name.startswith(".")]


def record_of(directory):
    """(the record files present, which facts they state between them).

    Several records may sit together, a README.md beside a provenance.yaml. A fact
    stated in any of them is stated: the reader has it either way.
    """
    present, facts = [], {}
    for name in RECORDS:
        path = directory / name
        if not path.exists():
            continue
        present.append(path)
        if NOT_A_DOWNLOAD.search(_text(path)):
            return present, "declared"
        if name.endswith(".yaml"):
            try:
                doc = yaml.safe_load(path.read_text()) or {}
            except (OSError, yaml.YAMLError):
                doc = {}
            if not isinstance(doc, dict):
                doc = {}
            found = {fact: any(str(doc.get(key, "")).strip() for key in keys)
                     for fact, keys in KEYS.items()}
        else:
            try:
                text = path.read_text(errors="replace")
            except OSError:
                text = ""
            # Prose: a source or a command and a date can be read; the reason cannot.
            found = {"source": bool(SOURCE.search(text)), "date": bool(DATE.search(text)),
                     "reason": None}
        # Stated beats unreadable beats absent: a fact in any record is stated, and a
        # fact only prose could carry is never counted absent because a key is missing.
        for fact, ok in found.items():
            if fact not in facts or RANK[ok] > RANK[facts[fact]]:
                facts[fact] = ok
    return present, facts


def check(root, skip_dirs=SKIP_DIRS):
    """[(directory, what is missing)] for the downloads a reader cannot trace.

    The root is a container, not a download: a project's `references/`, the lab
    store. It is never asked for a record of its own, and its README, which states
    the convention, does not stand as the record of anything below it. A file kept
    loose in the root is reported, because a download needs a directory (ARC-E28).

    Below the root, a record covers the directory it sits in and everything under it:
    a download of many files is one download (ARC-E32), recorded at its top rather
    than at every level. A directory with kept files, no record, and no recorded
    directory above it is reported once and its subtree is not walked further,
    because the fix is one record at the top.
    """
    root = pathlib.Path(root)
    if not root.exists():
        return None
    out, covered = [], []
    # A loose file the root's own record names and declares project-authored is not a
    # kept download, and is not reported; anything else at the root needs a directory.
    readme = _text(root / "README.md")
    declared = NOT_A_DOWNLOAD.search(readme)
    loose = [f for f in payload(root) if not (declared and f.name in readme)]
    if loose:
        out.append((root, [f"{len(loose)} file(s) kept here with no directory of their "
                           f"own: {', '.join(f.name for f in loose[:4])}"
                           + (f", and {len(loose) - 4} more" if len(loose) > 4 else "")]))

    def inside(directory):
        return any(str(directory).startswith(str(c) + "/") for c in covered)

    for directory in sorted(p for p in root.rglob("*") if p.is_dir()):
        if set(directory.relative_to(root).parts) & skip_dirs or inside(directory):
            continue
        present, facts = record_of(directory)
        if present:
            covered.append(directory)
            if facts == "declared":
                continue
            missing = [f"{fact} not stated in {', '.join(f.name for f in present)}"
                       for fact, ok in sorted(facts.items()) if ok is False]
            if missing:
                out.append((directory, missing))
            continue
        if payload(directory):
            out.append((directory, ["no record: no README.md, BUILD.yaml or provenance.yaml"]))
            covered.append(directory)
    return out


def roots(projects_file):
    """The download roots: the lab reference store, and each project's own.

    A project's own store is `references/` in its analysis workspace, wherever the
    project's shape puts that folder (tools/project_paths.py).
    """
    found = [pathlib.Path("/references")]
    doc = read_yaml(projects_file)
    for project in doc.get("projects") or []:
        found.append(project_paths.for_project(project["mount"])["workspace"] / "references")
    return [r for r in found if r.exists()]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", action="append", help="one root to check, repeatable")
    ap.add_argument("--projects", default=str(ROOT / "docs" / "projects.yaml"))
    ap.add_argument("--quiet", action="store_true", help="print only what is wrong")
    args = ap.parse_args()

    checked = [pathlib.Path(r) for r in args.root] if args.root else roots(args.projects)
    if not checked:
        print("no download root could be read")
        return 2
    bad = 0
    for root in checked:
        found = check(root)
        if found is None:
            print(f"{root}: not readable here")
            continue
        if not found:
            if not args.quiet:
                print(f"{root}: every kept download carries a record")
            continue
        bad += len(found)
        print(f"{root}: {len(found)} director(ies) to fix")
        for directory, missing in found:
            print(f"  - {directory}: {'; '.join(missing)}")
    if not args.quiet:
        print("(why a download was needed is prose, not read here: ARC-E29, DLP-R03)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
