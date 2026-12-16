#!/usr/bin/env python3
"""Checks that a project whose lock pins no contract can still be planned.

The decision that a lock pins only what alters an output (MQ95) took the contract block
out of every lock on the evening of 2026-11-04, and the registry required
`contract.version`: every session of all four projects was refused from then until this
was fixed, and no manager could commission its way out (the Dotti manager, 2026-11-05).
A session now reads the newest release in the folder site.yaml's paths.contracts names,
which is what every project reads (ARC-LK32).

    python3 tests/test_lock_without_contract.py
"""
import sys
import tempfile
import yaml
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "tests"))
import test_agent_registry as T  # noqa: E402

failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


def contract_at(where, version):
    (where / version / "tools").mkdir(parents=True)
    (where / version / "VERSION").write_text(version.lstrip("v") + "\n")


def main():
    with tempfile.TemporaryDirectory() as td:
        releases = Path(td) / "domain_contracts" / "versions"
        for v in ("v0.1.9", "v0.1.10"):
            contract_at(releases, v)
        reg_mod, reg, jobs, projl, root, res = T.build(
            Path(td), site_edit=lambda s: s["paths"].update({"contracts": str(releases)}))

        lock = projl / "contract.lock.yaml"
        doc = yaml.safe_load(lock.read_text())
        doc.pop("contract", None)
        lock.write_text(yaml.safe_dump(doc, sort_keys=False))
        reg2 = reg_mod.Registry(Path(reg_mod.__file__).parent, jobs)

        cv, iv = reg2.lock(str(projl))
        expect((cv, iv) == ("", "v0.2.0"),
               "a lock with no contract block reads as no contract version and the image it pins")
        plan = reg2.plan("p-worker", session=True)
        expect(plan is not None, "a session for that project is planned, not refused")
        bound = [(frm, at) for frm, at, _ in plan.binds if at == "/contract"]
        expect(bound == [(str(releases / "v0.1.10"), "/contract")],
               "and the newest release is bound at /contract, not the one that sorts first as text")

        # A copy made for an adversarial run may still pin one, and is read by what it names.
        doc["contract"] = {"path": str(releases / "v0.1.9")}
        lock.write_text(yaml.safe_dump(doc, sort_keys=False))
        reg3 = reg_mod.Registry(Path(reg_mod.__file__).parent, jobs)
        plan = reg3.plan("p-worker", session=True)
        bound = [(frm, at) for frm, at, _ in plan.binds if at == "/contract"]
        expect(bound == [(str(releases / "v0.1.9"), "/contract")],
               "a lock that still names a contract path is read by that path")

        # A copy that pins a version is bound to that release, wherever the releases are.
        doc["contract"] = {"version": "v0.1.9"}
        lock.write_text(yaml.safe_dump(doc, sort_keys=False))
        reg5 = reg_mod.Registry(Path(reg_mod.__file__).parent, jobs)
        plan = reg5.plan("p-worker", session=True)
        bound = [(frm, at) for frm, at, _ in plan.binds if at == "/contract"]
        expect(bound == [(str(releases / "v0.1.9"), "/contract")],
               "a lock that pins a version is bound to that release in the contracts folder")

        # Inside an agent's container the releases folder is a host path that nothing
        # binds, and a manager asking for one of its own agents' sessions needs no
        # contract at all: what session.py reads is the project path and the Claude home
        # (the Hess manager, 2026-11-12).
        doc.pop("contract")
        lock.write_text(yaml.safe_dump(doc, sort_keys=False))
        reg6 = reg_mod.Registry(Path(reg_mod.__file__).parent, jobs)
        reg6.paths["contracts"] = str(Path(td) / "not_bound_here" / "versions")
        expect(reg6.home_path("p-worker") == f"{root}/system/homes/worker_P",
               "a row that names no contract is filled where the releases folder cannot be read")
        try:
            reg6.plan("p-worker", session=True)
            expect(False, "a plan that binds /contract is refused there")
        except (SystemExit, reg_mod.RegistryError) as e:
            expect("not_bound_here" in str(e) and "cannot read" in str(e),
                   "a plan that binds /contract is refused there, naming the folder it could not read")

        # Nothing to resolve: the message says what is missing rather than binding a folder
        # that is not there.
        lock.write_text(yaml.safe_dump(doc, sort_keys=False))
        reg4 = reg_mod.Registry(Path(reg_mod.__file__).parent, jobs)
        reg4.paths.pop("contracts", None)
        try:
            reg4.plan("p-worker", session=True)
            expect(False, "a lock with no contract and no contracts folder is refused")
        except (SystemExit, reg_mod.RegistryError) as e:
            expect("paths.contracts" in str(e),
                   "a lock with no contract and no contracts folder is refused, naming what is missing")
    print(f"{failed} expectation(s) failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
