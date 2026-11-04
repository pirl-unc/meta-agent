#!/usr/bin/env python3
"""Issues other agents raise for the Meta-Agent, written in their own workspaces.

The mirror of inbox.py. An agent that hits a problem outside its own remit (a
contract rule that does not fit, a missing package in the image, a skill gap, an
interface that keeps failing, an architectural cause behind a finding) writes one
Markdown file into `comms/outbox/` in its writable workspace and carries
on. It never binds to the Meta-Agent's directories. The Meta-Agent mounts every
setup, so it reads them from here; its own SessionStart hook runs `--list`.

When the Meta-Agent resolves one, it appends a `## Resolution` section and moves the
file to `comms/outbox/resolved/`.

    outbox.py --list [--root /managed]        # open issues across every setup
    outbox.py --resolve FILE < resolution      # append the resolution, move it

The agent-side directory is created by `inbox.py WORKSPACE --install`.
"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from comms import glob_patterns, outbox_dir


COMPONENTS = pathlib.Path(__file__).resolve().parents[1] / "docs" / "components.yaml"


def component_setups(root: pathlib.Path, components: pathlib.Path):
    # Setups outside the root (the Presenter at /presenter_agent) are found only here;
    # the glob below missed the Presenter's outbox for days.
    if not components.exists():
        return []
    import yaml
    out = []
    for c in (yaml.safe_load(components.read_text()) or {}).get("components", []):
        setup = c.get("setup")
        if setup and setup != "projects":
            out.append(root / setup)  # an absolute setup path replaces the root
    return out


def layout_roots(components: pathlib.Path):
    """The tops of the one-folder-per-agent trees, from components.yaml.

    An agent there keeps its channels one level deeper than a setup under the root
    (`analyses/<project>/<agent>/comms/`), and there is one folder per agent per
    project, so the component list cannot name them one at a time.
    """
    if not components.exists():
        return []
    import yaml
    doc = yaml.safe_load(components.read_text()) or {}
    return [pathlib.Path(r) for r in (doc.get("layout_roots") or [])]


def find_workspaces(root: pathlib.Path, components: pathlib.Path = COMPONENTS):
    seen = []
    dirs = []
    for pattern in glob_patterns("outbox"):
        dirs += sorted(root.glob(pattern))
    dirs += [outbox_dir(s) for s in component_setups(root, components)]
    for tree in layout_roots(components):
        if not tree.is_dir():
            continue           # a tree this session does not mount
        for pattern in glob_patterns("outbox"):
            dirs += sorted(tree.glob(pattern))
            dirs += sorted(tree.glob("*/" + pattern))
    for d in dirs:
        ws = d.parent.parent
        if d.is_dir() and ws not in seen:
            seen.append(ws)
    return seen


def header(path: pathlib.Path) -> dict:
    fields = {}
    lines = path.read_text().splitlines()
    if lines and lines[0].strip() == "---":
        for line in lines[1:]:
            if line.strip() == "---":
                break
            if ":" in line:
                k, v = line.split(":", 1)
                fields[k.strip()] = v.strip()
    return fields


def listing(root: pathlib.Path) -> int:
    total = 0
    for ws in find_workspaces(root):
        files = sorted(outbox_dir(ws).glob("*.md"))
        if not files:
            continue
        print(f"{ws}: {len(files)} open")
        for f in files:
            h = header(f)
            print(f"  {f.name}  [{h.get('kind', '?')}] {h.get('title', '')}")
        total += len(files)
    if total == 0:
        print("no open outbox items")
    else:
        print(f"{total} open outbox item(s); resolve with outbox.py --resolve FILE")
    return total


def resolve(path: pathlib.Path, text: str) -> None:
    if not path.is_file() or path.parent.name != "outbox":
        sys.exit(f"not an open outbox item: {path}")
    if not text.strip():
        sys.exit("empty resolution: pipe the text on stdin")
    body = path.read_text().rstrip() + "\n\n## Resolution\n\n" + text.strip() + "\n"
    done = path.parent / "resolved"
    done.mkdir(exist_ok=True)
    target = done / path.name
    target.write_text(body)
    path.unlink()
    print(f"resolved: {target}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--list", action="store_true")
    g.add_argument("--resolve", metavar="FILE", type=pathlib.Path)
    ap.add_argument("--root", default="/managed", type=pathlib.Path)
    a = ap.parse_args()
    if a.list:
        listing(a.root)
    else:
        resolve(a.resolve, sys.stdin.read())


if __name__ == "__main__":
    main()
