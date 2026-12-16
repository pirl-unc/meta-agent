#!/usr/bin/env python3
"""Regenerate the shared tool store's index.tsv from its BUILD.yaml files.

The store is `system/tools/`, and each tool in it is its own versioned
resource: `<tool>/v<version>.sh` is that tool's recipe for one version and
`<tool>/versions/<version>/` holds the built tree and its `BUILD.yaml`. The store's README says
index.tsv is generated and never edited, and this is the generator, so the column
set is fixed here rather than chosen again by whoever installs the next tool.

    tool_index.py                      # rewrite <root>/index.tsv
    tool_index.py --check              # exit 1 if it is stale
    tool_index.py --root DIR           # another copy of the store

It validates each record and refuses to write an index while any tool version is
invalid, because an index that lists a malformed record asserts that the record is
usable.

A size is a YAML integer, never a quoted string. R's yaml package turns a value
above its integer range into NA with a coercion warning, so R that reads these
records passes handlers = list(int = function(x) x).
"""
import argparse
import sys
from pathlib import Path

import yaml

ROOT = "/proj/bgvincentlab/users/dbortone/agent_work/system/tools"      # the store at its own host path; --root reads another copy

COLUMNS = ["path", "kind", "tool", "version", "files", "total_size_bytes", "date",
           "project", "requested_by", "built_in", "source"]

REQUIRED = ["tool", "version", "date", "requested_by", "requested_for", "source",
            "files", "total_size_bytes"]
REQUIRED_FILE = ["name", "sha256", "size_bytes"]

# A release of data a tool downloads is not a tool version: nothing here runs it,
# no lock pins it, and it is kept because a question turned on what the release
# contains. It is recorded under <tool>/data/<release>/ and is listed here too,
# because a resource no generated record names is state nobody can see.
DATA_REQUIRED = ["tool", "release", "date", "requested_by", "requested_for",
                 "source", "contents", "total_size_bytes"]


def data_problems(rec, rel):
    """The same question for a data release: what would stop a later reader using it."""
    out = []
    if not isinstance(rec, dict):
        return [f"{rel}: not a YAML mapping"]
    for key in DATA_REQUIRED:
        if rec.get(key) in (None, "", [], {}):
            out.append(f"{rel}: no {key}")
    parts = rel.split("/")[:-1]
    tool, release = parts[0], parts[2]
    for key, want in (("tool", tool), ("release", release)):
        if rec.get(key) and str(rec[key]) != want:
            out.append(f"{rel}: {key} '{rec[key]}' disagrees with the directory '{want}'")
    src = rec.get("source")
    if isinstance(src, dict):
        for key in ("url", "sha256"):
            if not src.get(key):
                out.append(f"{rel}: source has no {key}")
    elif src is not None:
        out.append(f"{rel}: source is not a mapping")
    items = rec.get("contents")
    if isinstance(items, list):
        for i, f in enumerate(items):
            if not isinstance(f, dict):
                out.append(f"{rel}: contents[{i}] is not a mapping")
                continue
            for key in REQUIRED_FILE:
                if f.get(key) in (None, ""):
                    out.append(f"{rel}: contents[{i}] ({f.get('name', '?')}) has no {key}")
        total = sum(f.get("size_bytes") or 0 for f in items if isinstance(f, dict))
        if isinstance(rec.get("total_size_bytes"), int) and total != rec["total_size_bytes"]:
            out.append(f"{rel}: total_size_bytes {rec['total_size_bytes']} is not the sum of "
                       f"the contents' sizes ({total})")
    elif items is not None:
        out.append(f"{rel}: contents is not a list")
    rf = rec.get("requested_for")
    if isinstance(rf, dict):
        for key in ("project", "step"):
            if not rf.get(key):
                out.append(f"{rel}: requested_for has no {key}")
    elif rf is not None:
        out.append(f"{rel}: requested_for is not a mapping")
    return out


def problems(rec, rel):
    """What makes this BUILD.yaml unusable to a later reader. One string per fault."""
    out = []
    if not isinstance(rec, dict):
        return [f"{rel}: not a YAML mapping"]
    for key in REQUIRED:
        if rec.get(key) in (None, "", [], {}):
            out.append(f"{rel}: no {key}")
    parts = rel.split("/")[:-1]
    if len(parts) == 3 and parts[1] == "versions":
        tool, _, version = parts
        for key, want in (("tool", tool), ("version", version)):
            if rec.get(key) and str(rec[key]) != want:
                out.append(f"{rel}: {key} '{rec[key]}' disagrees with the directory '{want}'")
        if not version.startswith("v"):
            out.append(f"{rel}: the directory '{version}' does not start with v")
    else:
        out.append(f"{rel}: not at <tool>/versions/<version>/")
    files = rec.get("files")
    if isinstance(files, list):
        for i, f in enumerate(files):
            if not isinstance(f, dict):
                out.append(f"{rel}: files[{i}] is not a mapping")
                continue
            for key in REQUIRED_FILE:
                if f.get(key) in (None, ""):
                    out.append(f"{rel}: files[{i}] ({f.get('name', '?')}) has no {key}")
        total = sum(f.get("size_bytes") or 0 for f in files if isinstance(f, dict))
        if isinstance(rec.get("total_size_bytes"), int) and total != rec["total_size_bytes"]:
            out.append(f"{rel}: total_size_bytes {rec['total_size_bytes']} is not the sum of "
                       f"the files' sizes ({total})")
    elif files is not None:
        out.append(f"{rel}: files is not a list")
    rf = rec.get("requested_for")
    if isinstance(rf, dict):
        for key in ("project", "step"):
            if not rf.get(key):
                out.append(f"{rel}: requested_for has no {key}")
    elif rf is not None:
        out.append(f"{rel}: requested_for is not a mapping")
    return out


def data_row(rec, rel):
    rf = rec.get("requested_for") or {}
    src = rec.get("source") or {}
    items = rec.get("contents") or []
    return {
        "path": rel.rsplit("/", 1)[0],
        "kind": "data",
        "tool": rec.get("tool", ""),
        # the release stands where a version would: it is what names this entry
        "version": rec.get("release", ""),
        "files": len(items),
        "total_size_bytes": rec.get("total_size_bytes", ""),
        "date": rec.get("date", ""),
        "project": rf.get("project", ""),
        "requested_by": rec.get("requested_by", ""),
        "built_in": "",
        "source": src.get("url", "") if isinstance(src, dict) else src,
    }


def row(rec, rel):
    rf = rec.get("requested_for") or {}
    return {
        "path": rel.rsplit("/", 1)[0],
        "kind": "version",
        "tool": rec.get("tool", ""),
        "version": rec.get("version", ""),
        "files": len(rec.get("files") or []),
        "total_size_bytes": rec.get("total_size_bytes", ""),
        "date": rec.get("date", ""),
        "project": rf.get("project", ""),
        "requested_by": rec.get("requested_by", ""),
        # The image a compiled tool was built in, because it links against that
        # image's libraries. Empty for a jar or a published static binary, which
        # is why it is a column rather than a required field.
        "built_in": rec.get("built_in", ""),
        "source": rec.get("source", ""),
    }


def build(root):
    """The index text, its rows, and every fault found. A tool directory with no
    versions/ yet is not a fault: a tool is requested before it is built."""
    rows, faults = [], []
    for pattern, check, make in (
            ("*/versions/*/BUILD.yaml", problems, row),
            ("*/data/*/BUILD.yaml", data_problems, data_row)):
        for f in sorted(Path(root).glob(pattern)):
            rel = str(f.relative_to(root))
            try:
                rec = yaml.safe_load(f.read_text())
            except yaml.YAMLError as e:
                faults.append(f"{rel}: unreadable YAML: {e}")
                continue
            faults.extend(check(rec, rel))
            if isinstance(rec, dict):
                rows.append(make(rec, rel))
    text = "\t".join(COLUMNS) + "\n"
    for r in rows:
        text += "\t".join(str(r[c]) for c in COLUMNS) + "\n"
    return text, rows, faults


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=ROOT)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    root = Path(args.root)
    if not root.is_dir():
        print(f"{root} is not a directory")
        return 1
    out = root / "index.tsv"
    text, rows, faults = build(root)
    for x in faults:
        print(f"  - {x}")
    if faults:
        print(f"{len(faults)} problem(s) in {root}; index.tsv not written")
        return 1
    if args.check:
        if out.exists() and out.read_text() == text:
            print(f"{out} matches the {len(rows)} tool version(s) under {root}")
            return 0
        print(f"{out} is out of date; run tools/tool_index.py")
        return 1
    out.write_text(text)
    size = sum(int(r["total_size_bytes"] or 0) for r in rows)
    kept = sum(1 for r in rows if r["kind"] == "data")
    print(f"wrote {out}: {len(rows) - kept} tool version(s)"
          + (f" and {kept} data release(s)" if kept else "")
          + f", {size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
