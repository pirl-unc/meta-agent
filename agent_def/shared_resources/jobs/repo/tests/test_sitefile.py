#!/usr/bin/env python3
"""Checks for sitefile.py: site.yaml's paths come from system/config.yaml's root."""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import sitefile  # noqa: E402

FAILED = 0


def expect(name, got, want):
    global FAILED
    ok = got == want
    FAILED += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else f": got {got!r}, wanted {want!r}"))


os.environ.pop("AGENT_TREE", None)
os.environ.pop("AGENT_WORK_TREE", None)
with tempfile.TemporaryDirectory() as tmp:
    tree = Path(tmp) / "users" / "me" / "agent_work"
    code = tree / "meta" / "jobs" / "versions" / "v1"
    code.mkdir(parents=True)
    (tree / "system").mkdir()
    (tree / "system" / "config.yaml").write_text(
        f"root: {tree}\n"
        "outside:\n  references: /lab/references\n"
        "projects:\n  P1:\n    data: /lab/datasets/P1\n    inputs:\n      prior: /lab/old\n")
    site = code / "site.yaml"
    site.write_text(
        "paths:\n  resources: '{root}/meta/shared'\n  rerun_root: '{root}/../scratch/reruns'\n"
        "projects:\n  P1:\n    path: '{root}/../archive/P1'\n"
        "layout_projects:\n  P1:\n    path: '{root}/analyses/P1'\n    data: /elsewhere/P1\n"
        "agents:\n  a: {role: r, setup: '{root}/meta/a'}\n")
    doc = sitefile.read_site(site)
    expect("a path inside the work area is filled from root",
           doc["paths"]["resources"], f"{tree}/meta/shared")
    expect("a sibling of the work area is filled and normalized",
           doc["paths"]["rerun_root"], f"{tree.parent}/scratch/reruns")
    expect("an agent's setup inside a flow mapping is filled",
           doc["agents"]["a"]["setup"], f"{tree}/meta/a")
    expect("a project's data left out is taken from config.yaml",
           doc["projects"]["P1"]["data"], "/lab/datasets/P1")
    expect("a project's inputs left out are taken from config.yaml",
           doc["projects"]["P1"]["inputs"], {"prior": "/lab/old"})
    expect("a project's data written out is kept",
           doc["layout_projects"]["P1"]["data"], "/elsewhere/P1")
    expect("references left out are taken from config.yaml",
           doc["paths"]["references"], "/lab/references")
    expect("no {root} survives the read", "{root}" in str(doc), False)

    (tree / "system" / "config.yaml").write_text("root: /moved/agent_work\n")
    expect("moving root in config.yaml moves every path",
           sitefile.read_site(site)["paths"]["resources"], "/moved/agent_work/meta/shared")

    os.environ["AGENT_TREE"] = str(tree)
    (tree / "system" / "config.yaml").write_text("root: /via/env\n")
    expect("AGENT_TREE names the config.yaml to read",
           sitefile.read_site(site)["agents"]["a"]["setup"], "/via/env/meta/a")
    os.environ.pop("AGENT_TREE")

    plain = Path(tmp) / "plain.yaml"
    plain.write_text("# a comment may name {root}\npaths:\n  resources: /abs/res\nprojects:\n  P1: {path: /a, data: /d}\n")
    expect("a site.yaml with no {root} is read as it is",
           sitefile.read_site(plain)["paths"], {"resources": "/abs/res"})

    lost = Path(tmp) / "elsewhere" / "site.yaml"
    lost.parent.mkdir()
    lost.write_text("paths:\n  resources: '{root}/x'\n")
    try:
        sitefile.read_site(lost)
        expect("{root} with no config.yaml above is refused", "read", "refused")
    except sitefile.SiteError:
        expect("{root} with no config.yaml above is refused", "refused", "refused")

    # A release container binds meta/ alone: root comes from the layout.
    bare = Path(tmp) / "bare" / "agent_work"
    vdir = bare / "meta" / "agent_def" / "shared_resources" / "jobs" / "versions" / "v2"
    vdir.mkdir(parents=True)
    (vdir / "site.yaml").write_text("paths:\n  resources: '{root}/meta/agent_def/shared_resources'\n")
    expect("with no config.yaml, root is the folder that holds meta/agent_def",
           sitefile.read_site(vdir / "site.yaml")["paths"]["resources"],
           f"{bare}/meta/agent_def/shared_resources")

print(f"{FAILED} expectation(s) failed")
sys.exit(1 if FAILED else 0)
