#!/usr/bin/env python3
"""Checks for asks.py: writing an ask, the page, and an answer reaching the agent.

    python3 test_asks.py

It builds a tree of two agents in a temporary folder, points the tool at it with
ASKS_COMPONENTS and ASKS_PAGE, and exercises every command. Nothing outside that
folder is read or written.
"""
from __future__ import annotations

import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, "/workspace/tools")

FAILED = []


def expect(ok: bool, what: str) -> None:
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        FAILED.append(what)


def build(root: pathlib.Path) -> dict:
    """Two agents of one project, and one that belongs to none."""
    agents = {}
    for project, agent in (("Binder_Selection_Model", "project_manager"),
                           ("Binder_Selection_Model", "analysis")):
        ws = root / "tree" / "analyses" / project / agent
        (ws / "comms" / "inbox").mkdir(parents=True)
        agents[f"{project}/{agent}"] = ws
    lone = root / "managed" / "resource_audit"
    (lone / "comms" / "inbox").mkdir(parents=True)
    agents["resource_audit"] = lone
    (root / "components.yaml").write_text(
        "components:\n"
        "  - name: Resource Audit\n"
        f"    setup: {lone}\n"
        "layout_roots:\n"
        f"  - {root / 'tree'}\n", encoding="utf-8")
    return agents


def main() -> int:
    root = pathlib.Path(tempfile.mkdtemp(prefix="asks-test-"))
    try:
        agents = build(root)
        os.environ["ASKS_COMPONENTS"] = str(root / "components.yaml")
        os.environ["ASKS_PAGE"] = str(root / "ASKS.md")
        page = pathlib.Path(os.environ["ASKS_PAGE"])

        import asks

        found = asks.known_agents()
        expect(sorted(str(p) for p in found.values())
               == sorted(str(p) for p in agents.values()),
               "every agent in the tree is found: " + ", ".join(sorted(found)))

        # The analysis agent asks one question and goes on.
        manager = agents["Binder_Selection_Model/project_manager"]
        analysis = agents["Binder_Selection_Model/analysis"]
        os.environ["AGENT"] = str(analysis)
        os.environ["AGENT_SHARED"] = ""
        first = asks.main(["--ask", "--agent", "binder-analysis",
                           "--title", "Should binders below 0.6 ipSAE be dropped?",
                           "--blocks", "the candidate list for the first round",
                           "--context", "Many binders have low ipSAE.",
                           "--decision", "Whether to drop them before selection.",
                           "--option", "Drop them\n47 of 212 candidates go.",
                           "--option", "Keep every candidate\nSelection runs on 212.",
                           "--recommendation", "Drop them: the threshold is the "
                                               "one the prioritization already uses."])
        expect(first == 0, "the agent writes an ask and the command succeeds")
        written = sorted((analysis / "comms" / "asks").glob("*.md"))
        expect(len(written) == 1 and written[0].name == "binder-analysis-1.md",
               f"the ask is one file in the agent's own folder: {written}")

        # A second ask from the same agent takes the next number.
        asks.main(["--ask", "--agent", "binder-analysis", "--title", "Second",
                   "--option", "One\nnothing", "--option", "Two\nnothing"])
        expect((analysis / "comms" / "asks" / "binder-analysis-2.md").exists(),
               "a second ask from one agent takes the next number")

        # One the agent decided itself.
        os.environ["AGENT"] = str(manager)
        asks.main(["--ask", "--agent", "binder-manager", "--proceeded",
                   "--title", "Which figure format the round uses",
                   "--context", "Every earlier round used PDF.",
                   "--decision", "PDF or PNG.",
                   "--option", "PDF\nas before",
                   "--option", "PNG\nnothing reads it",
                   "--recommendation", "PDF, which is what this project has "
                                       "always used."])
        text = (manager / "comms" / "asks" / "binder-manager-1.md").read_text()
        expect("state: proceeded" in text,
               "an ask the agent decided itself records that state")

        # The user's page.
        asks.main([])
        body = page.read_text(encoding="utf-8")
        expect("Waiting on you: 2" in body, "the page counts what waits on the user")
        expect("Decided on the recommendation: 1" in body,
               "the page keeps what was decided on the recommendation apart")
        expect("Should binders below 0.6 ipSAE be dropped?" in body,
               "the page carries the ask's own question")
        expect("#### Option A: Drop them" in body,
               "the options keep their headings one level down in the page")
        expect(body.count("#### Answer") == 3,
               "every ask in the page has somewhere to type the answer")
        expect(body.rstrip().endswith("(type your answer here)"),
               "the answer heading is the last thing in an ask on the page")

        # The user types an answer into the page, under that ask's heading.
        answered = body.replace(
            "#### Answer\n\n(type your answer here)",
            "#### Answer\n\nYes, drop them, and keep the dropped list.", 1)
        page.write_text(answered, encoding="utf-8")
        asks.main(["--sync"])
        first_ask = (analysis / "comms" / "asks" / "binder-analysis-1.md"
                     ).read_text(encoding="utf-8")
        expect("state: answered" in first_ask and "keep the dropped list" in first_ask,
               "the answer typed in the page reaches the asking agent's own file")
        expect("answered_on:" in first_ask, "the answer records its date")

        # Rewriting the page drops what has been answered and keeps the rest.
        asks.main([])
        body = page.read_text(encoding="utf-8")
        expect("Waiting on you: 1" in body and "0.6 ipSAE" not in body,
               "an answered ask leaves the page")

        # The answer the user typed survives a rewrite that follows it.
        expect("keep the dropped list" in first_ask,
               "the agent's copy of the answer is not touched by the rewrite")

        # The other route: one command instead of the page.
        asks.main(["--answer", "binder-analysis-2", "Take the second option."])
        second = (analysis / "comms" / "asks" / "binder-analysis-2.md"
                  ).read_text(encoding="utf-8")
        expect("Take the second option." in second and "state: answered" in second,
               "--answer records an answer without the page")

        # What the agent reads at its next start.
        os.environ["AGENT"] = str(analysis)
        asks.main(["--mine"])

        # Acknowledging one the agent decided itself.
        asks.main(["--ok", "binder-manager-1"])
        expect((manager / "comms" / "asks" / "closed" / "binder-manager-1.md").exists(),
               "--ok moves an ask the agent decided into its closed folder")
        expect("Decided on the recommendation" not in page.read_text(encoding="utf-8"),
               "and it leaves the page")

        # An ask id given in part.
        os.environ["AGENT"] = str(manager)
        asks.main(["--ask", "--agent", "binder-manager", "--title", "Third",
                   "--option", "One\nnothing"])
        asks.main(["--answer", "binder-manager-2", "Fine."])
        expect("Fine." in (manager / "comms" / "asks" / "binder-manager-2.md"
                           ).read_text(encoding="utf-8"),
               "an ask written after the page existed can still be answered")

        # The index and the grouping, with one agent inside a project and one outside.
        os.environ["AGENT"] = str(agents["resource_audit"])
        asks.main(["--ask", "--agent", "resources",
                   "--title", "Which partition the nightly measurement runs in",
                   "--blocks", "the next measurement pass",
                   "--option", "The interactive partition\nnothing"])
        os.environ["AGENT"] = str(analysis)
        asks.main(["--ask", "--agent", "binder-analysis",
                   "--title", "Whether the second round reuses the first round's seed",
                   "--blocks", "the second round",
                   "--option", "Reuse it\nnothing"])
        asks.main([])
        body = page.read_text(encoding="utf-8")
        expect("Waiting on you: 2" in body, "the page counts both new asks")
        expect("**Which partition the nightly measurement runs in** (resources-1)"
               in body, "the index names each ask and its id")
        expect("holding up the next measurement pass" in body,
               "the index says what each ask is holding up")
        expect(body.count("\n## Binder_Selection_Model\n") == 1,
               "a project is one heading, however many of its agents asked")
        expect(body.index("## Binder_Selection_Model")
               < body.index("## Agents that belong to no project"),
               "the agents that belong to no project come last")
        expect(body.index("Waiting on you: 2")
               < body.index("Which partition the nightly measurement runs in"),
               "the index comes before the asks in full")

        # A clone's own asks: its workspace is no component, so without this the ask a
        # reader session writes reaches no page at all.
        slot = pathlib.Path(list(agents.values())[0]) / "comms" / "clones" / "Bill" / "workspace"
        (slot / "comms" / "asks").mkdir(parents=True)
        name = list(agents)[0]
        (slot / "comms" / "asks" / "meta-bill-9.md").write_text(
            "---\nid: meta-bill-9\nfrom: meta-bill\ndate: 2026-11-05\nstate: open\n"
            "blocks: nothing, this is a check\n---\n\n# A question from a slot\n\n"
            "## Decision needed\n\nnothing\n\n## Answer\n\n", encoding="utf-8")
        both = asks.with_slots(agents)
        expect(f"{name} (Bill)" in both,
               "a slot's workspace is gathered beside its agent's folder, named for both")
        slot_asks = [a for a in asks.every_ask(agents) if a.agent.endswith("(Bill)")]
        expect(len(slot_asks) == 1 and slot_asks[0].fields["id"] == "meta-bill-9",
               "and the ask a clone wrote is found")
        # The copy installed in an agent's own folder, run with neither AGENT_COMMS nor
        # AGENT set, which is what a terminal session of an agent inside a project is
        # given. The fallback was /workspace, which such a project does not bind at all,
        # so writing an ask ended in "Read-only file system" and the agent had no route
        # for a decision the user must make (the Binder Selection Model's manager,
        # 2026-11-10).
        installed = manager / ".claude" / "hooks"
        installed.mkdir(parents=True, exist_ok=True)
        shutil.copy(HERE / "asks.py", installed / "asks.py")
        bare = {k: v for k, v in os.environ.items()
                if k not in ("AGENT", "AGENT_COMMS")}
        title = "Does the installed copy find the agent it sits in?"
        r = subprocess.run([sys.executable, str(installed / "asks.py"), "--ask",
                            "--agent", "binder-manager", "--title", title,
                            "--option", "One\nnothing", "--option", "Two\nnothing"],
                           capture_output=True, text=True, env=bare)
        landed = [f for f in (manager / "comms" / "asks").glob("*.md")
                  if title in f.read_text(encoding="utf-8")]
        expect(r.returncode == 0 and len(landed) == 1,
               "a copy installed under the agent's .claude/hooks writes into that "
               "agent's own folder with neither variable set: "
               + (r.stderr.strip().splitlines() or [""])[-1][:90])

        asks.main(["--list"])
    finally:
        shutil.rmtree(root, ignore_errors=True)

    print()
    if FAILED:
        print(f"{len(FAILED)} checks failed")
        return 1

    print("every check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
