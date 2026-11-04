#!/usr/bin/env python3
"""Where an image version is named outside a project's lock, and how to move it.

A lock's `image` block is not the only place a version appears. Each agent that
does not read a project's lock names one in its run command, and a run command
names it in one of two forms:

    IMAGE_VERSION=v0.1.13       with "$IMAGE_VERSION/agent_base.sif" below it
    images/versions/v0.1.13/agent_base.sif        the version inside the path

Both forms occur, in a setup's `DSB_README.md` and in a run script beside it
(this agent's own run command moved into `run_meta.sh` on 2026-10-02). pins.py
counts every mention as a pin, so a version an agent still starts from is never
reported removable, and repin_image.py rewrites every mention when it moves a
component. Both read this module, so neither can see a place the other misses:
`run_meta.sh` was read by neither, and left this agent starting from image
0.1.10 while 0.1.11, 0.1.12 and 0.1.13 were built and released (2026-10-07).

A mention belongs to the image whose `.sif` the file names beside it. A file
that names a version and no `.sif` at all is taken to run `agent_base.sif`,
which is what every agent without an R stack runs.

An agent of the one-folder-per-agent tree names its image in its registry entry
instead, `image: agent_base` with `image_version: v0.1.19` beside it, and its
folder holds neither a DSB_README.md nor a run script. `registry_mentions` reads
those entries, so the two agents that read no project lock are seen by the same
two callers: without it a repin moved every project and left this agent and the
Resource Audit on the old image, and pins.py counted neither (2026-10-31).
"""
import re
from pathlib import Path

import yaml

DEFAULT_SIF = "agent_base.sif"

# images/versions/v0.1.13/agent_base.sif
PATH_MENTION = re.compile(r"images/versions/(v[0-9][0-9.]*)/([A-Za-z0-9_]+\.sif)")
# "$IMAGE_VERSION/agent_base.sif" or "${IMAGE_VERSION}/agent_base.sif"
VAR_MENTION = re.compile(r"\$\{?IMAGE_VERSION\}?/([A-Za-z0-9_]+\.sif)")
VERSION_LINE = re.compile(r"^IMAGE_VERSION=(v[0-9][0-9.]*)", re.M)


def files_naming_a_version(setup):
    """Every file in `setup` that can name an image version, those that exist:
    its DSB_README.md and any run script beside it."""
    return [p for p in [setup / "DSB_README.md", *sorted(setup.glob("run_*.sh"))]
            if p.is_file()]


def _line_belongs_to(text, sif):
    """Whether `text`'s IMAGE_VERSION line names the version of `sif`.

    The line belongs to the image it is used for, `$IMAGE_VERSION/<sif>`. Where
    the line is used for nothing the file spells out, it belongs to the one image
    the file names in a path, or to agent_base when it names none."""
    used_for = set(VAR_MENTION.findall(text))
    if used_for:
        return sif in used_for
    in_paths = {named for _version, named in PATH_MENTION.findall(text)}
    return sif == (in_paths.pop() if len(in_paths) == 1 else DEFAULT_SIF)


def mentions(text):
    """{sif file name: the version named for it} for each image `text` names.

    A file that names two images, a run command for one and a one-off command in
    the other, gets one entry each. Where a file names a version in both forms,
    the IMAGE_VERSION line is the one reported, because that is the line the run
    command reads."""
    found = {}
    line = VERSION_LINE.search(text)
    if line:
        for sif in set(VAR_MENTION.findall(text)) or {DEFAULT_SIF}:
            if _line_belongs_to(text, sif):
                found[sif] = line.group(1)
    for version, sif in PATH_MENTION.findall(text):
        found.setdefault(sif, version)
    return found


def rewrite(text, sif, version):
    """`text` with every version it names for `sif` moved to `version`.

    Every mention is rewritten, whatever version it held, so a file whose two
    forms had drifted apart comes out consistent."""
    out = re.sub(rf"(images/versions/)v[0-9][0-9.]*(/{re.escape(sif)})",
                 rf"\g<1>{version}\g<2>", text)
    if _line_belongs_to(text, sif):
        out = VERSION_LINE.sub(f"IMAGE_VERSION={version}", out, count=1)
    return out


def registry_files(meta_root):
    """The registry files that can name an image version, those that exist. Only the
    tree's own registry does: a project's agents take their image from its lock."""
    return [p for p in [Path(meta_root) / "agent_registry.yaml"] if p.is_file()]


def registry_mentions(text):
    """{agent name: (sif file name, version)} for every entry naming a version.

    An entry's `image` is the image's name without its extension, and an entry that
    names a version and no image runs agent_base, as a run command that names none
    does."""
    found = {}
    for entry in ((yaml.safe_load(text) or {}).get("agents") or []):
        version, name = entry.get("image_version"), entry.get("name")
        if version and name:
            found[name] = (f"{entry.get('image') or DEFAULT_SIF[:-4]}.sif", str(version))
    return found


def rewrite_registry(text, agent, version):
    """`text` with `agent`'s entry naming `version`.

    The file is a commented list of entries, so the line is moved in place rather
    than the document rewritten: a round trip through YAML would drop every comment
    in it, and the comments are what say why each bind is there."""
    lines = text.splitlines(keepends=True)
    start = next((i for i, l in enumerate(lines)
                  if re.match(rf"^- name: {re.escape(agent)}\s*$", l.rstrip("\n"))), None)
    if start is None:
        raise KeyError(f"no entry for {agent}")
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("- ")), len(lines))
    here = re.compile(r"(image_version: )v[0-9][0-9.]*")
    for i in range(start + 1, end):
        if here.search(lines[i]):
            lines[i] = here.sub(rf"\g<1>{version}", lines[i])
            return "".join(lines)
    raise KeyError(f"{agent} names no image_version")
