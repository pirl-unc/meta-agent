#!/usr/bin/env python3
"""Read site.yaml with its paths filled in from the machine's system/config.yaml.

    from sitefile import read_site
    site = read_site(path_to_site_yaml)

system/config.yaml is the one file that says where this machine's agent_work is
(`root:`) and where each project's data lies. site.yaml writes a path inside or
beside agent_work as `{root}/...` (`{root}/../scratch/...` for a sibling folder), and
leaves out what config.yaml already says:

* a project's `data:` and `inputs:` under `projects:` and `layout_projects:`, taken
  from config.yaml's entry for that project;
* `paths.references`, taken from config.yaml's `outside.references`.

A site.yaml that writes no `{root}` and leaves out no project's data is read as it is,
which is what the self-tests' fixtures are. config.yaml is found under $AGENT_TREE (the
host shell's, from bashrc_agents.sh) or $AGENT_WORK_TREE (a container's, from the
launcher), and otherwise by walking up from site.yaml's own folder to the first one
holding system/config.yaml, which is how the broker finds it on the host.
"""
import os
from pathlib import Path

import yaml

FIELD = "{root}"


class SiteError(Exception):
    pass


def find_config(start):
    """The system/config.yaml that governs a file in folder `start`, or None."""
    for var in ("AGENT_TREE", "AGENT_WORK_TREE"):
        tree = os.environ.get(var)
        if tree and (Path(tree) / "system" / "config.yaml").is_file():
            return Path(tree) / "system" / "config.yaml"
    here = Path(start).resolve()
    for d in [here, *here.parents]:
        if (d / "system" / "config.yaml").is_file():
            return d / "system" / "config.yaml"
    return None


def _fill(value, root):
    """Fill {root} in every string of a nested value, normalizing the result."""
    if isinstance(value, dict):
        return {k: _fill(v, root) for k, v in value.items()}
    if isinstance(value, list):
        return [_fill(v, root) for v in value]
    if isinstance(value, str) and FIELD in value:
        return os.path.normpath(value.replace(FIELD, root))
    return value


def expand(site, config):
    """site.yaml's document with {root} filled and config.yaml's facts added."""
    root = str(config.get("root") or "").rstrip("/")
    if not root.startswith("/"):
        raise SiteError("system/config.yaml names no absolute root:")
    site = _fill(site, root)
    paths = site.get("paths")
    if paths is None:
        paths = site["paths"] = {}
    outside = config.get("outside") or {}
    if not paths.get("references") and outside.get("references"):
        paths["references"] = outside["references"]
    known = config.get("projects") or {}
    for section in ("projects", "layout_projects"):
        for name, entry in (site.get(section) or {}).items():
            source = known.get(name) or {}
            if not isinstance(entry, dict):
                continue
            if "data" not in entry and source.get("data"):
                entry["data"] = source["data"]
            if "inputs" not in entry and source.get("inputs"):
                entry["inputs"] = dict(source["inputs"])
    return site


def _leaves_data_out(site):
    return any(isinstance(e, dict) and "data" not in e
               for s in ("projects", "layout_projects")
               for e in (site.get(s) or {}).values())


def read_site(path):
    """site.yaml at `path`, ready to use: every path absolute."""
    path = Path(path)
    site = yaml.safe_load(path.read_text()) or {}
    writes_root = FIELD in yaml.safe_dump(site)   # values only: a comment may name {root}
    if not writes_root and not _leaves_data_out(site):
        return site
    config = find_config(path.parent)
    if config is None:
        if writes_root:
            raise SiteError(f"{path} writes {FIELD} but no system/config.yaml is above it "
                            f"and AGENT_TREE names none")
        return site
    return expand(site, yaml.safe_load(config.read_text()) or {})
