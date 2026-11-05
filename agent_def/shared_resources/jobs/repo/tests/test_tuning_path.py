#!/usr/bin/env python3
"""Where the tuning files are read from, once they sit outside the job system's own
folder. The fold of the nested repositories moved policy.yaml and settings/<agent>.yaml
into the Resource Audit's own output folder (MQ96), which site.yaml's paths.tuning names;
without that key, or while the folder it names is not there, they are tuning/ beside
spool/, where they were, because the broker reads the policy on every pass and a path
that has not been moved yet must not stop the loop.

Builds a jobs folder in a temporary directory, resolves the folder four ways, runs one
broker pass against a tuning folder outside the jobs folder, and checks that report.py
finds spool/ when the policy file it is given is nowhere near it."""
import os, subprocess, sys, tempfile
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import registry  # noqa: E402

FAILED = []


def expect(ok, what):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILED.append(what)


def main():
    tmp = Path(tempfile.mkdtemp())
    code = tmp / "code"; jobs = tmp / "jobs"; outside = tmp / "resource_audit" / "output" / "tuning"
    for d in (code, jobs / "spool" / "agent", jobs / "tuning" / "settings",
              jobs / "control", jobs / "state", outside / "settings"):
        d.mkdir(parents=True)

    # --- the resolver ----------------------------------------------------------------
    expect(registry.tuning_dir(code, jobs) == jobs / "tuning",
           "with no site.yaml the tuning folder is tuning/ beside spool/")

    def site(**paths):
        (code / "site.yaml").write_text(yaml.safe_dump({"paths": paths}))

    site(tuning=str(outside))
    expect(registry.tuning_dir(code, jobs) == outside,
           "paths.tuning names the folder, and that is what is read")

    site(tuning=str(tmp / "never_moved"))
    expect(registry.tuning_dir(code, jobs) == jobs / "tuning",
           "a paths.tuning folder that is not there falls back to tuning/ beside spool/")

    site(resources=str(tmp))
    expect(registry.tuning_dir(code, jobs) == jobs / "tuning",
           "a site.yaml with no paths.tuning falls back the same way")

    # --- one broker pass, with the tuning folder outside the jobs folder --------------
    # The policy and the per-agent settings are read from the named folder, and the shape
    # check that keeps tuning from becoming authority reports that folder's own path.
    site(tuning=str(outside))
    (outside / "policy.yaml").write_text(yaml.safe_dump(
        {"partition": "debugq", "defaults": {"default": {"cpus": 1, "mem": "1G", "time": "00:10:00"}}}))
    (outside / "settings" / "agent.yaml").write_text(yaml.safe_dump(
        {"jobs": {"x": {"binds": ["/:/host:rw"]}}}))
    (jobs / "tuning" / "policy.yaml").write_text(yaml.safe_dump({"partition": "the_old_folder"}))
    # The whole of this repository's tracked code, because broker.py imports from
    # tools/ and report.py imports broker.py; site.yaml is written after, since it is
    # location content and is never tracked.
    tracked = subprocess.run(["git", "-C", str(HERE), "ls-files", "--cached"],
                             capture_output=True, text=True, check=True).stdout.split()
    for f in tracked:
        if (HERE / f).is_file():
            (code / f).parent.mkdir(parents=True, exist_ok=True)
            (code / f).write_bytes((HERE / f).read_bytes())
    site(tuning=str(outside))
    fakebin = tmp / "bin"; fakebin.mkdir()
    for tool in ("sbatch", "squeue", "sacct", "scancel"):
        (fakebin / tool).write_text("#!/usr/bin/env bash\nexit 0\n")
        (fakebin / tool).chmod(0o755)
    r = subprocess.run([sys.executable, str(code / "broker.py"), str(jobs), "--once"],
                       capture_output=True, text=True,
                       env={**os.environ, "PATH": f"{fakebin}:{os.environ['PATH']}"})
    expect(f"{outside}/settings/agent.yaml: jobs.x.binds is authority, not tuning" in r.stdout,
           "the broker checks the shape of the settings in the named folder, and says where they are")
    expect("the_old_folder" not in r.stdout,
           "and it reads nothing from the tuning folder beside spool/ while paths.tuning resolves")

    # A folder that has not been moved yet is said once and the pass carries on, which is
    # what lets one release cover both the path change and the move.
    site(tuning=str(tmp / "never_moved"))
    (jobs / "tuning" / "policy.yaml").write_text(yaml.safe_dump({"partition": "debugq"}))
    r = subprocess.run([sys.executable, str(code / "broker.py"), str(jobs), "--once"],
                       capture_output=True, text=True,
                       env={**os.environ, "PATH": f"{fakebin}:{os.environ['PATH']}"})
    expect(f"site.yaml names {tmp / 'never_moved'}, which is not a folder" in r.stdout
           and "error:" not in r.stdout,
           "a paths.tuning folder that is not there is said, and the pass carries on")

    # --- report.py, whose jobs folder is no longer the policy file's parent ------------
    r = subprocess.run([sys.executable, str(code / "tools" / "report.py"), str(outside / "policy.yaml")],
                       capture_output=True, text=True, env={**os.environ, "JOBS_DIR": str(jobs)})
    expect(r.returncode == 0 and "no jobs in the window" in r.stdout,
           "report.py reads a policy file outside the jobs folder and still finds spool/")
    r = subprocess.run([sys.executable, str(code / "tools" / "report.py"),
                        str(outside / "policy.yaml"), "--jobs", str(jobs)],
                       capture_output=True, text=True)
    expect(r.returncode == 0 and "no jobs in the window" in r.stdout,
           "and --jobs names that folder where no JOBS_DIR is set")

    print(f"\n{9 - len(FAILED)} passed, {len(FAILED)} failed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
