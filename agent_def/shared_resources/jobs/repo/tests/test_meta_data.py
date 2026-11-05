#!/usr/bin/env python3
"""Checks for a project whose lock and registry have moved into its meta_data/ folder (MQ53):
its agents still join the job system, the lock is read and copied from there, and a project
that has not moved them is read as before.

    python3 tests/test_meta_data.py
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
        unmoved = reg.plan("p-worker", session=True)
        expect(unmoved.lock_source == f"{projl}/contract.lock.yaml",
               "a project that has not moved its files is read at the root, as before")

        (projl / "meta_data").mkdir()
        (projl / "agent_registry.yaml").rename(projl / "meta_data" / "agent_registry.yaml")
        (projl / "contract.lock.yaml").rename(projl / "meta_data" / "contract.lock.yaml")
        reg2 = reg_mod.Registry(Path(reg_mod.__file__).parent, jobs)
        expect("p-worker" in reg2.agents and "p-check" in reg2.agents,
               "a registry in meta_data/ adds its agents under the project's short name and theirs")
        cv, iv = reg2.lock(str(projl))
        expect((cv, iv) == ("v0.1.1", "v0.2.0"), "the lock is read from meta_data/")
        plan = reg2.plan("p-worker", session=True)
        expect(plan.lock_source == f"{projl}/meta_data/contract.lock.yaml",
               "and the broker copies the lock from there")
        expect(plan.image == f"{res}/images/versions/v0.2.0/agent_r.sif",
               "at the image version it pins")
    print(f"{failed} expectation(s) failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
