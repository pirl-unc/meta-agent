#!/usr/bin/env python3
"""Leave a note for an agent, to be dealt with when it is next free.

    python3 tools/note.py <agent> "<what you thought of>"
    python3 tools/note.py --list
    python3 tools/note.py <agent> --read

A note is not an inbox item. An inbox item is an instruction whose decisions are
already made, printed when the agent next starts, and the agent does it. A note
is something the user thought of while the agent was busy: its decisions are not
made, and the agent deals with it when it is free.

Nothing forwards a note and nothing waits for a restart. It lands in the agent's
own `comms/NOTES.md`, the `Stop` hook reads that file the moment the agent
would otherwise end its turn, and the `SessionStart` hook reads it for a note
left while nothing was running (D-246).

The agent moves each note it has dealt with into `comms/NOTES.done.md` with
one line saying what it did. Whatever stays in `NOTES.md` is still open.
"""
from __future__ import annotations

import argparse
import datetime as dt
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from comms import notes_path, notes_done_path

import yaml

HERE = pathlib.Path(__file__).resolve().parent
COMPONENTS = HERE.parent / "docs" / "components.yaml"


def comms_root(path: pathlib.Path) -> "pathlib.Path | None":
    """Where an agent keeps its channel folder. An agent's own setup holds it at the
    top; an analysis project holds it under `workspace/`."""
    for candidate in (path, path / "workspace"):
        if (candidate / "comms").is_dir() or (candidate / "meta_comms").is_dir():
            return candidate
    return None


def layout_agents(doc: dict) -> dict[str, pathlib.Path]:
    """Every agent of a project in a one-folder-per-agent tree, by project and folder.

    The tops of those trees are `layout_roots` in `components.yaml`. An agent there
    keeps its channels at `<root>/analyses/<project>/<agent>/comms/`, one folder per
    agent per project, which no component entry can name one at a time.
    """
    out: dict[str, pathlib.Path] = {}
    for root in (doc.get("layout_roots") or []):
        base = pathlib.Path(str(root)) / "analyses"
        if not base.is_dir():
            continue
        for project in sorted(base.iterdir()):
            if not project.is_dir():
                continue
            for agent in sorted(project.iterdir()):
                here = comms_root(agent)
                if here is not None:
                    out[f"{project.name}/{agent.name}"] = here
    return out


def tree_roots(doc: dict) -> list:
    """The tops of the one-folder-per-agent trees, as `layout_roots` names them."""
    return [pathlib.Path(r) for r in (doc.get("layout_roots") or [])]


def agents() -> dict[str, pathlib.Path]:
    """Every agent whose setup this session can see, by the name it is known by.

    Read from `components.yaml` rather than kept here, so an agent added to the
    system is reachable without this tool changing (META-D06).
    """
    out: dict[str, pathlib.Path] = {}
    try:
        doc = yaml.safe_load(COMPONENTS.read_text(encoding="utf-8")) or {}
    except OSError:
        return out
    out.update(layout_agents(doc))
    for row in (doc.get("components") or []):
        if not isinstance(row, dict):
            continue
        name, setup = row.get("name"), row.get("setup")
        if not name:
            continue
        if not setup:
            # An agent that belongs to no project keeps its channels in its own folder
            # of the tree and has no setup of the older layout: the Meta-Agent, Loki,
            # Heimdall and the Resource Audit. Without this its inbox was unreachable
            # by name and its asks never reached the user's page, because every other
            # row here is resolved from `setup` and the project agents come from
            # `layout_agents` above (2026-11-05). A type folder that holds no channels
            # resolves to nothing and adds no entry.
            for root in tree_roots(doc):
                here = comms_root(root / row["tree"]) if row.get("tree") else None
                if here is not None:
                    out[name] = here
                    break
            continue
        roots = [pathlib.Path(setup)] if str(setup).startswith("/") \
            else [pathlib.Path("/managed") / setup, pathlib.Path("/") / setup]
        for path in roots:
            here = comms_root(path)
            if here is not None:
                out[name] = here
                break
            # One setup may stand for a family, with a folder per member. The
            # family's own name goes in front, because a project and its
            # manager are both named after the project.
            if path.is_dir():
                for child in sorted(path.iterdir()):
                    deep = comms_root(child)
                    if deep is not None:
                        out[f"{path.name}/{child.name}"] = deep
    return out


def resolve(token: str, known: dict[str, pathlib.Path]) -> pathlib.Path:
    """An agent by its name, by part of its name, or by its path."""
    direct = pathlib.Path(token)
    if (direct / "comms").is_dir() or (direct / "meta_comms").is_dir():
        return direct
    if token in known:
        return known[token]
    # The name the registry gives, the folder the agent lives in, or part of
    # either: the user types whichever is in front of them.
    t = token.lower()
    hits = [n for n in known
            if t in n.lower()
            or t in known[n].name.lower()
            or t in known[n].parent.name.lower()]
    if len(hits) == 1:
        return known[hits[0]]
    if not hits:
        sys.exit(f"no agent matches {token!r}. Known: "
                 + ", ".join(sorted(known)) or "none visible from here")
    sys.exit(f"{token!r} matches several: " + ", ".join(sorted(hits)))


def add(ws: pathlib.Path, text: str) -> None:
    notes = notes_path(ws)
    notes.parent.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    with open(notes, "a", encoding="utf-8") as fh:
        fh.write(f"- [{stamp}] {text.strip()}\n")
    print(f"noted for {ws.name}: {notes}")
    print("It reaches the agent when its current turn ends, or at its next "
          "start if nothing is running.")


def read(ws: pathlib.Path) -> None:
    notes = notes_path(ws)
    done = notes_done_path(ws)
    if notes.exists() and notes.read_text(encoding="utf-8").strip():
        print(f"--- open, {notes}")
        print(notes.read_text(encoding="utf-8").rstrip())
    else:
        print(f"no open notes for {ws.name}")
    if done.exists():
        tail = done.read_text(encoding="utf-8").rstrip().split("\n")[-6:]
        print(f"\n--- last dealt with, {done}")
        print("\n".join(tail))


def listing(known: dict[str, pathlib.Path]) -> None:
    rows = []
    for name, ws in sorted(known.items()):
        notes = notes_path(ws)
        n = 0
        if notes.exists():
            n = sum(1 for ln in notes.read_text(encoding="utf-8").split("\n")
                    if ln.strip())
        rows.append((name, n))
    width = max((len(n) for n, _ in rows), default=10)
    for name, n in rows:
        print(f"{name:<{width}}  {n if n else '-':>3} open")


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("agent", nargs="?", help="the agent's name, part of it, or "
                                             "the path to its setup")
    ap.add_argument("text", nargs="?", help="the note")
    ap.add_argument("--list", action="store_true",
                    help="every agent and how many notes are open for it")
    ap.add_argument("--read", action="store_true",
                    help="the notes open for one agent")
    a = ap.parse_args()

    known = agents()
    if a.list or not a.agent:
        listing(known)
        return 0
    ws = resolve(a.agent, known)
    if a.read or not a.text:
        read(ws)
        return 0
    add(ws, a.text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
