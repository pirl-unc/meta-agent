#!/usr/bin/env python3
"""Checks that the general and domain definition folders are found under either name.

The repository is `meta-agent` on GitHub, so a clone keeps that name unless it is
renamed, and the registry resolved the general definitions as `{root}/meta/agent_def`
alone: on the user's Mac, where the clone is `meta-agent` and the story domain's folder
is written with hyphens, every agent's rules and image resolved to a path that does not
exist. The registry now tries both separators for a domain and both folder names for the
general definitions, and `paths.general_def` names the folder where it is neither.

    python3 tests/test_definition_folder_names.py
"""
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "tests"))
import test_agent_registry as T  # noqa: E402

failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def main():
    with tempfile.TemporaryDirectory() as td:
        reg_mod, reg, jobs, projl, root, res = T.build(Path(td))

        mac = Path(td) / "mac"
        (mac / "meta-agent" / "agent_def" / "project_manager").mkdir(parents=True)
        (mac / "story-writer-agent-def" / "style").mkdir(parents=True)
        cluster = Path(td) / "cluster"
        (cluster / "meta" / "agent_def" / "project_manager").mkdir(parents=True)
        (cluster / "analysis_agent_def" / "statistics").mkdir(parents=True)

        expect(reg._general_folder(str(mac)) == f"{mac}/meta-agent/agent_def",
               "a clone left under its GitHub name holds the general definitions")
        expect(reg._general_folder(str(cluster)) == f"{cluster}/meta/agent_def",
               "a clone renamed to meta holds them, which is the cluster")
        expect(reg._general_folder(str(Path(td) / "neither")) == f"{td}/neither/meta/agent_def",
               "with neither folder present the path is the one the cluster uses")

        expect(reg._domain_folder(str(mac), "story-writer")
               == f"{mac}/story-writer-agent-def",
               "a domain folder written with hyphens is found")
        expect(reg._domain_folder(str(cluster), "analysis")
               == f"{cluster}/analysis_agent_def",
               "a domain folder written with underscores is found")

        reg.paths["general_def"] = f"{mac}/elsewhere/agent_def"
        expect(reg._general_folder(str(mac)) == f"{mac}/elsewhere/agent_def",
               "paths.general_def wins over both names, for a folder called neither")

        expect(reg._type_folder(str(mac), "story-writer", "style")
               == f"{mac}/story-writer-agent-def/style",
               "a type the domain refines resolves inside the domain's folder")
        expect(reg._type_folder(str(mac), "story-writer", "project_manager")
               == f"{mac}/elsewhere/agent_def/project_manager",
               "a type the domain does not refine resolves in the general definitions")

    print(f"\n{failed} expectation(s) failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
