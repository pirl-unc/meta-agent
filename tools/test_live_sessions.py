#!/usr/bin/env python3
"""live_sessions.py must see every agent setup, not only the ones under /managed.

D-189: three setups are bound outside that root (the Presenter, the RAFT assistant and
the Gamer Agent), so globbing the root alone reported "nothing live" while one of them
was running, and this agent relies on the answer before replacing anything a container
binds (META-V03).
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import live_sessions  # noqa: E402

import yaml  # noqa: E402

bad = 0


def check(label, ok):
    print(("ok   " if ok else "FAIL ") + label)
    return 0 if ok else 1


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    root = tmp / "managed"
    (root / "auditing_agents" / "rationale" / "claude_home").mkdir(parents=True)
    (root / "projects" / "P1" / "claude_home").mkdir(parents=True)
    outside = tmp / "presenter_agent"
    (outside / "claude_home").mkdir(parents=True)
    bare = tmp / "no_home_agent"
    bare.mkdir()
    components = tmp / "components.yaml"
    components.write_text(yaml.safe_dump({"components": [
        {"name": "Rationale Audit", "setup": "auditing_agents/rationale"},
        {"name": "Project Analysis Agent", "setup": "projects"},
        {"name": "Scientific Presenter Agent", "setup": str(outside)},
        {"name": "Nothing Here", "setup": str(bare)},
    ]}))

    found = [str(p) for p in live_sessions.find_setups(root, components)]
    bad += check("a setup under the root is found", str(root / "auditing_agents" / "rationale") in found)
    bad += check("one setup per project under the projects directory is found",
                 str(root / "projects" / "P1") in found)
    bad += check("a setup bound outside the root, named by components.yaml, is found",
                 str(outside) in found)
    bad += check("a named setup with no Claude home is not reported",
                 str(bare) not in found)
    bad += check("no setup is listed twice", len(found) == len(set(found)))

    found_without = [str(p) for p in live_sessions.find_setups(root, tmp / "missing.yaml")]
    bad += check("a missing components.yaml still returns the setups under the root",
                 str(root / "projects" / "P1") in found_without)

    # A tree in the one-folder-per-agent layout keeps every home in its machine folder,
    # so no setup holds one and globbing for claude_home/ finds none of them.
    homes = tmp / "agent_work" / "system" / "homes"
    (homes / "analysis_P2" / ".claude" / "sessions").mkdir(parents=True)
    (homes / "analysis_P2" / ".claude" / "sessions" / "13.json").write_text(
        '{"sessionId": "abcdef12", "pid": 13, "status": "busy", "updatedAt": 1}')
    projects = tmp / "projects.yaml"
    projects.write_text(yaml.safe_dump({"projects": [], "layout_homes": [str(homes)]}))
    pairs = live_sessions.find_homes(root, components, projects)
    bad += check("a home in the layout's machine folder is found",
                 (homes / "analysis_P2", homes / "analysis_P2") in pairs)
    bad += check("a setup of the older layout still pairs with its claude_home/",
                 (outside, outside / "claude_home") in pairs)
    found_sessions = list(live_sessions.sessions(homes / "analysis_P2", homes / "analysis_P2"))
    bad += check("its session file is read where the home is",
                 len(found_sessions) == 1 and found_sessions[0]["pid"] == 13)
    bad += check("a missing projects.yaml leaves every setup found",
                 any(setup == outside for setup, _ in
                     live_sessions.find_homes(root, components, tmp / "missing.yaml")))

    # A session that is not its agent's primary keeps its Claude home in its slot folder
    # rather than the machine folder (ARC-CM19). A reader holds the shared resources and a
    # project open read-only, and a change to anything it holds is one META-V03 refuses,
    # so this tool has to list it.
    project = tmp / "agent_work" / "analyses" / "P3_2026"
    slot = project / "project_manager" / "comms" / "clones" / "Bill" / "claude_home"
    slot.mkdir(parents=True)
    beside = tmp / "agent_work" / "meta" / "comms" / "clones" / "Will" / "claude_home"
    beside.mkdir(parents=True)
    projects.write_text(yaml.safe_dump({"projects": [{"name": "P3_2026", "mount": str(project)}],
                                        "layout_homes": [str(homes)]}))
    pairs = live_sessions.find_homes(root, components, projects)
    bad += check("a reader session's own Claude home is found under the agent's folder",
                 (slot.parent, slot) in pairs)
    bad += check("and so is one of an agent that belongs to no project, beside the projects",
                 (beside.parent, beside) in pairs)
    # What the measured rows file a session under. The slot folder's own name is the
    # slot, which every agent reuses, and the home's folder is `claude_home` for all of
    # them, so a reader is named for its agent and its slot.
    bad += check("and a reader is labelled for its agent and its slot",
                 sorted(live_sessions.label(s) for s, h in pairs if "clones" in str(h))
                 == ["meta (Will)", "project_manager (Bill)"])
    bad += check("while any other setup is labelled by its own folder",
                 live_sessions.label(root / "agent_x") == "agent_x")

print("all cases pass" if not bad else f"{bad} case(s) failed")
sys.exit(1 if bad else 0)
