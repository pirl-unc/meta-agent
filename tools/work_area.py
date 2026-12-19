#!/usr/bin/env python3
"""Where this machine's agent_work is, read from its system/config.yaml.

    from work_area import read_yaml, root
    doc = read_yaml("docs/projects.yaml")     # every '{root}' filled in

system/config.yaml's `root:` is the one place the work area's location is written.
A file this repository keeps writes a path inside or beside it as '{root}/...' or
'{root}/../...', and read_yaml fills it, so moving agent_work is one line there. The
job system's site.yaml is read the same way by its own sitefile.py.

config.yaml is found under $AGENT_TREE (a host shell's, from bashrc_agents.sh) or
$AGENT_WORK_TREE (a container's, from the launcher), and otherwise two folders above
this file, which is <root>/meta/tools on the host.
"""
import os
from pathlib import Path

import yaml

FIELD = "{root}"


def config_path():
    for var in ("AGENT_TREE", "AGENT_WORK_TREE"):
        tree = os.environ.get(var)
        if tree and (Path(tree) / "system" / "config.yaml").is_file():
            return Path(tree) / "system" / "config.yaml"
    here = Path(__file__).resolve().parents[2] / "system" / "config.yaml"
    return here if here.is_file() else None


def mac_without_config():
    """Mac Docker sessions normally have no mount for the host settings."""
    return os.environ.get("AGENT_MACHINE") == "mac" and config_path() is None


def root():
    """The work area's host path, or None where no config.yaml can be found."""
    p = config_path()
    r = str((yaml.safe_load(p.read_text()) or {}).get("root") or "") if p else ""
    return r.rstrip("/") or None


def fill(value, at=None):
    """Fill {root} in every string of a nested value, normalizing the result."""
    if isinstance(value, dict):
        return {k: fill(v, at) for k, v in value.items()}
    if isinstance(value, list):
        return [fill(v, at) for v in value]
    if isinstance(value, str) and FIELD in value:
        at = at or root()
        if not at:
            raise RuntimeError(f"{value!r} names {FIELD} but no system/config.yaml is "
                               f"found; set AGENT_TREE")
        return os.path.normpath(value.replace(FIELD, at))
    return value


def read_yaml(path):
    """A YAML file with every '{root}' in its values filled from config.yaml."""
    return fill(yaml.safe_load(Path(path).read_text()) or {})
