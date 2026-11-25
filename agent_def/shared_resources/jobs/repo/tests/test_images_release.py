#!/usr/bin/env python3
"""The image release, whose definitions are one folder of the repository that holds them
since the fold of the nested repositories (MQ96): nothing is built or run before the user
has seen every changed line, a definition's host-side sections are pointed out, an
uncommitted definition is refused rather than released absent, and the builds use the
build script of the version just released (D-106).

Builds one repository holding a jobs folder and an images folder in a temporary
directory, with a fake `apptainer` that runs the script it is given and a fake `sbatch`
that records its arguments."""
import hashlib, os, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
FAILED = []


def expect(ok, what):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILED.append(what)


def git(repo, *a):
    return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, check=True).stdout.strip()


def main():
    tmp = Path(tempfile.mkdtemp())
    try:
        # One repository, with the job system and the image definitions as two folders of
        # it, which is the layout the fold leaves.
        top = tmp / "top"; res = top / "agent_def" / "shared_resources"
        jobs = res / "jobs"; images = res / "images"; repo = images / "repo"
        (jobs / "repo" / "tools").mkdir(parents=True); (jobs / "versions").mkdir()
        for f in ("images_release_host.sh", "images_release.sh"):
            shutil.copy2(HERE / "tools" / f, jobs / "repo" / "tools" / f)
        trusted = images / "versions" / "v0.0.0" / "agent_base.sif"
        trusted.parent.mkdir(parents=True); trusted.write_text("a stand-in image\n")
        (jobs / "repo" / "release_image.yaml").write_text(
            f"version: v0.0.0\nfile: agent_base.sif\nsha256: {hashlib.sha256(trusted.read_bytes()).hexdigest()}\n")

        (repo / "tools").mkdir(parents=True)
        (repo / "VERSION").write_text("0.0.1\n")
        (repo / "agent_base.def").write_text("Bootstrap: docker\n%post\n  echo base\n")
        (repo / "agent_r.def").write_text("Bootstrap: docker\n%post\n  echo r\n")
        (repo / "tools" / "build.sbatch").write_text("#!/bin/bash\necho build\n")
        # The first version is a released copy on disk, as it would be after one release,
        # so the review has something to compare against.
        first = images / "versions" / "v0.0.1"
        shutil.copytree(repo, first)
        git(tmp, "init", "-q", str(top)); git(top, "config", "user.email", "t@t"); git(top, "config", "user.name", "t")
        git(top, "add", "-A"); git(top, "commit", "-qm", "the job system and the images as two folders")
        (first / "RELEASE_COMMIT").write_text(git(top, "rev-parse", "HEAD") + "\n")
        os.symlink("../jobs/repo/tools/images_release_host.sh", images / "release")

        fakebin = tmp / "bin"; fakebin.mkdir()
        # The fake refuses a script outside every --bind path, which is the one property
        # of a container that matters here: images_release_host.sh bound only the images
        # folder while running a script under jobs/, and the real apptainer answered
        # "No such file or directory" (2026-10-02).
        (fakebin / "apptainer").write_text(
            "#!/usr/bin/env bash\n"
            "shift\n"                      # 'exec'
            "binds=()\n"
            "while [ \"${1:-}\" = --bind ]; do binds+=(\"$2\"); shift 2; done\n"
            "shift\n"                      # the image
            "script=\"$2\"\n"              # 'bash <script> ...'
            "ok=no\n"
            "for b in \"${binds[@]}\"; do case \"$script\" in \"$b\"/*) ok=yes;; esac; done\n"
            "if [ \"$ok\" != yes ]; then\n"
            "  echo \"/usr/bin/bash: $script: No such file or directory\" >&2\n"
            "  exit 127\n"
            "fi\n"
            'exec "$@"\n')
        calls = tmp / "sbatch_calls"
        (fakebin / "sbatch").write_text(f'#!/usr/bin/env bash\necho "$@" >> {calls}\necho "Submitted batch job 1"\n')
        for f in fakebin.iterdir():
            f.chmod(0o755)
        env = {**os.environ, "PATH": f"{fakebin}:{os.environ['PATH']}"}

        def release(*a, answer=None):
            return subprocess.run(["bash", "release", *a], cwd=images, env=env, input=answer,
                                  capture_output=True, text=True)

        def submitted():
            return calls.read_text().splitlines() if calls.exists() else []

        # --- a change that is written and not committed is refused ---------------------------
        (repo / "agent_base.def").write_text("Bootstrap: docker\n%setup\n  echo HOST-SIDE-MARKER\n%post\n  echo base\n")
        (repo / "tools" / "build.sbatch").write_text("#!/bin/bash\necho BUILD-SCRIPT-MARKER\n")
        (repo / "VERSION").write_text("0.0.2\n")
        r = release("--yes")
        expect(r.returncode != 0 and "uncommitted" in r.stderr and not (images / "versions" / "v0.0.2").exists(),
               "a definition written and not committed is refused, not released absent")
        expect("agent_base.def" in r.stderr, "and the refusal names the file")

        # --- the review, and an answer of no ------------------------------------------------
        git(top, "add", "-A"); git(top, "commit", "-qm", "a host-side section and a new build script")
        before = git(top, "rev-parse", "HEAD")
        r = release(answer="n\n")
        expect(r.returncode != 0 and not (images / "versions" / "v0.0.2").exists() and not submitted(),
               "answering no releases nothing and builds nothing")
        expect("BUILD-SCRIPT-MARKER" in r.stdout, "the review shows every changed line, including the build script")
        head = r.stdout.split("== Commits")[0]
        expect("agent_base.def:   echo HOST-SIDE-MARKER" in head, "a %setup section is pointed out before the diff")

        r = release(answer="y\nn\n")
        expect(r.returncode == 0 and (images / "versions" / "v0.0.2" / "agent_base.def").exists()
               and git(top, "rev-parse", "HEAD") == before and not submitted(),
               "on yes the version is exported and tagged, and declining the build submits nothing"
               + ("" if r.returncode == 0 else ": " + r.stderr))
        expect(git(top, "tag", "--list", "images-v0.0.2") == "images-v0.0.2",
               "and the tag names the resource and the version together")

        r = release("--build", "v0.0.2")
        s = submitted()
        expect(r.returncode == 0 and len(s) == 2 and all(f"{images}/versions/v0.0.2/tools/build.sbatch" in c for c in s)
               and s[0].endswith("agent_base") and s[1].endswith("agent_r"),
               "a build is one job per image, from the released version's build script")
        r = release("--build", "v9.9.9")
        expect(r.returncode != 0 and len(submitted()) == 2, "a version that was never released is not built")

        # --- refusals ------------------------------------------------------------------------
        r = release("--yes")
        expect(r.returncode != 0 and "already" in r.stderr,
               "a version already released is refused, naming the folder to raise")

        (repo / "VERSION").write_text("0.0.3\n")
        git(top, "commit", "-qam", "next")
        with open(trusted, "a") as f:
            f.write("changed\n")
        r = release("--yes")
        expect(r.returncode != 0 and "checksum" in r.stderr and not (images / "versions" / "v0.0.3").exists(),
               "an image whose checksum is not the released one's is refused before anything runs in it")
        trusted.write_text("a stand-in image\n")

        r = release("--remove", "v0.0.2", answer="n\n")
        expect(r.returncode != 0 and (images / "versions" / "v0.0.2").exists(), "a removal answered no removes nothing")
        r = release("--remove", "v0.0.2", "--yes")
        expect(r.returncode == 0 and not (images / "versions" / "v0.0.2").exists(), "a removal answered yes removes the version")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    flat_layout()
    print(f"{len(FAILED)} expectation(s) failed")
    return 1 if FAILED else 0


def flat_layout():
    """The images folder holding the definitions itself, with VERSION beside them and no
    level between: what the fold left on the machine, where the release first refused to
    read any definitions at all."""
    tmp = Path(tempfile.mkdtemp())
    try:
        top = tmp / "top"; res = top / "agent_def" / "shared_resources"
        jobs = res / "jobs"; images = res / "images"
        (jobs / "repo" / "tools").mkdir(parents=True); (jobs / "versions").mkdir()
        for f in ("images_release_host.sh", "images_release.sh"):
            shutil.copy2(HERE / "tools" / f, jobs / "repo" / "tools" / f)
        trusted = images / "versions" / "v0.0.0" / "agent_base.sif"
        trusted.parent.mkdir(parents=True); trusted.write_text("a stand-in image\n")
        (jobs / "repo" / "release_image.yaml").write_text(
            f"version: v0.0.0\nfile: agent_base.sif\nsha256: {hashlib.sha256(trusted.read_bytes()).hexdigest()}\n")

        (images / "tools").mkdir(parents=True)
        (images / "VERSION").write_text("0.0.1\n")
        (images / "agent_base.def").write_text("Bootstrap: docker\n%post\n  echo base\n")
        (images / "agent_r.def").write_text("Bootstrap: docker\n%post\n  echo r\n")
        (images / "tools" / "build.sbatch").write_text("#!/bin/bash\necho build\n")
        # The machine ignores the release symlink and the built images, so neither is in the
        # export and neither makes the folder dirty.
        (images / ".gitignore").write_text("versions/\nrelease\n*.sif\n")
        git(tmp, "init", "-q", str(top)); git(top, "config", "user.email", "t@t"); git(top, "config", "user.name", "t")
        git(top, "add", "-A"); git(top, "commit", "-qm", "the definitions in the images folder itself")
        os.symlink("../jobs/repo/tools/images_release_host.sh", images / "release")

        fakebin = tmp / "bin"; fakebin.mkdir()
        (fakebin / "apptainer").write_text(
            '#!/usr/bin/env bash\nshift\nwhile [ "${1:-}" = --bind ]; do shift 2; done\nshift\nexec "$@"\n')
        (fakebin / "sbatch").write_text('#!/usr/bin/env bash\necho "Submitted batch job 1"\n')
        for f in fakebin.iterdir():
            f.chmod(0o755)
        env = {**os.environ, "PATH": f"{fakebin}:{os.environ['PATH']}"}

        r = subprocess.run(["bash", "release", "--yes"], cwd=images, env=env,
                           input="n\n", capture_output=True, text=True)
        expect(r.returncode == 0 and (images / "versions" / "v0.0.1").is_dir(),
               "the definitions in the images folder itself are released, with no source level"
               + ("" if r.returncode == 0 else f"  [{r.stderr.strip()[:200]}]"))
        expect((images / "versions" / "v0.0.1" / "agent_r.def").is_file(),
               "and the released copy holds the definitions that folder had committed")
        expect("images-v0.0.1" in git(top, "tag", "--list"),
               "and the tag names the resource and the version together")
        expect(not (images / "versions" / "v0.0.1" / "versions").exists(),
               "while versions/, which Git does not track, stays out of the released copy")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
