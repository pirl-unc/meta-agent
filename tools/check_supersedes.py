#!/usr/bin/env python3
"""Report a record something now generates whose older copy is still readable.

A document that a program starts generating does not replace the hand-kept one
it was built from: both stay on disk, and the older copy says nothing about
being older. A session that opens it reads it as the record and reports what it
lacks as missing, which is how one project's correspondence was reported
incomplete while the generated archive beside it held every message.

The generated file is the only place that knows what it replaced, so it carries
the list: a `supersedes:` line in its front matter, one path per entry. This
tool reads those lists and reports

  * a superseded file that is still there and whose first line does not point at
    the generated one, which is a copy a reader will act on;
  * a generated record with no `generated:` date in its front matter, so a reader
    holding it cannot tell its age;
  * a superseded path that none of the trees searched can reach, which is not a
    pass: the copy may be live on a machine this session does not mount.

A path in `supersedes:` is resolved as an absolute path, then against the
generated file's own folder, then against each tree searched, then as a path
ending any file under those trees.

    python3 /workspace/tools/check_supersedes.py TREE [TREE ...]
"""

import argparse
import pathlib
import sys

import yaml

SUFFIXES = (".md", ".markdown")


def front_matter(path):
    """The file's YAML front matter as a mapping, or None where it has none."""
    try:
        text = path.read_text(errors="replace")
    except OSError:
        return None
    if not text.startswith("---"):
        return None
    end = text.find("\n---", 3)
    if end < 0:
        return None
    try:
        loaded = yaml.safe_load(text[3:end])
    except yaml.YAMLError:
        return None
    return loaded if isinstance(loaded, dict) else None


def first_line(path):
    """The file's first non-empty line, front matter and all."""
    try:
        for line in path.read_text(errors="replace").splitlines():
            if line.strip():
                return line.strip()
    except OSError:
        pass
    return ""


def records(trees):
    """Every file under the trees that declares itself generated or superseding."""
    found = []
    for tree in trees:
        if not tree.is_dir():
            continue
        for path in sorted(tree.rglob("*")):
            if not path.is_file() or path.suffix.lower() not in SUFFIXES:
                continue
            matter = front_matter(path)
            if not matter:
                continue
            if "generated" in matter or "generated_by" in matter or "supersedes" in matter:
                found.append((path, matter))
    return found


def superseded(matter):
    """The paths a record's `supersedes:` names, as a list of strings."""
    listed = matter.get("supersedes")
    if listed is None:
        return []
    if isinstance(listed, str):
        listed = [listed]
    return [str(entry).strip() for entry in listed if str(entry).strip()]


def resolve(named, record, trees):
    """Where a superseded path points, or None where no tree reaches it."""
    candidate = pathlib.Path(named)
    if candidate.is_absolute():
        return candidate if candidate.exists() else None
    beside = record.parent / candidate
    if beside.exists():
        return beside
    for tree in trees:
        within = tree / candidate
        if within.exists():
            return within
    for tree in trees:
        for path in sorted(tree.rglob(candidate.name)):
            if str(path).endswith(named):
                return path
    return None


def reachable(named, trees):
    """Whether a tree searched could have held this path at all."""
    candidate = pathlib.Path(named)
    if not candidate.is_absolute():
        return True
    return any(candidate == tree or tree in candidate.parents for tree in trees)


def check(trees):
    """Return one line per fault found, in the order the files were read."""
    faults = []
    for record, matter in records(trees):
        listed = superseded(matter)
        if listed and not matter.get("generated"):
            faults.append(f"{record}: no `generated:` date, so a reader cannot "
                          "tell this copy's age")
        for named in listed:
            where = resolve(named, record, trees)
            if where is None:
                if reachable(named, trees):
                    continue
                faults.append(f"{record}: supersedes `{named}`, which no tree "
                              "searched reaches, so whether that copy is still "
                              "read is unknown here")
                continue
            if record.name in first_line(where) or str(record) in first_line(where):
                continue
            faults.append(f"{where}: superseded by {record.name}, still readable "
                          "and its first line does not say so")
    return faults


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trees", nargs="+", type=pathlib.Path,
                        help="the folders to search, such as /workspace /managed")
    args = parser.parse_args()
    trees = [tree.resolve() for tree in args.trees]

    faults = check(trees)
    for fault in faults:
        print(fault)
    print(f"{len(faults)} superseded copy or copies still readable")
    return 1 if faults else 0


if __name__ == "__main__":
    sys.exit(main())
