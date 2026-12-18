#!/usr/bin/env python3
"""Checks for tools/check_github_access.py: what each of GitHub's answers is read as.

What this pins:

* a 404 is reported as both possibilities, never as "the repository is gone",
  because GitHub gives that code for a private repository the token cannot see;
* a repository the token can read but not push to is not counted as ready;
* a public repository is not counted as ready, and the word PUBLIC is in its
  line, since every exported message goes into these files;
* a private repository the token may push to is the one case counted as ready;
* a refused token is reported as refused rather than as a missing repository;
* the mapping reads the same without PyYAML as with it, because the Mac's own
  python carries none and this check runs there.

    python3 /workspace/tools/test_check_github_access.py
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_github_access as g  # noqa: E402

FAILED = 0


def expect(name, got, want):
    global FAILED
    if got == want:
        print(f"ok   {name}")
    else:
        FAILED += 1
        print(f"FAIL {name}: got {got!r}, want {want!r}")


PRIVATE_WRITABLE = {"private": True, "default_branch": "master",
                    "permissions": {"push": True}}
PRIVATE_READ_ONLY = {"private": True, "default_branch": "master",
                     "permissions": {"push": False}}
PUBLIC_WRITABLE = {"private": False, "default_branch": "main",
                   "permissions": {"push": True}}

line, ready = g.describe("Hess", "pirl-unc/Hess", 404, None)
expect("a 404 is not read as a missing repository", ready, False)
expect("and the line gives both readings", "both a private" in line, True)

line, ready = g.describe("Hess", "pirl-unc/Hess", 401, {})
expect("a refused token is reported as refused", "refuses the token" in line, True)
expect("and is not ready", ready, False)

line, ready = g.describe("Hess", "pirl-unc/Hess", 200, PRIVATE_READ_ONLY)
expect("a repository the token cannot push to is not ready", ready, False)
expect("and the line says it cannot write", "cannot write" in line, True)

line, ready = g.describe("Hess", "pirl-unc/Hess", 200, PUBLIC_WRITABLE)
expect("a public repository is not ready", ready, False)
expect("and the line says PUBLIC", "PUBLIC" in line, True)

line, ready = g.describe("Hess", "pirl-unc/Hess", 200, PRIVATE_WRITABLE)
expect("a private repository the token may write is ready", ready, True)
expect("and the line names the default branch", "default branch master" in line, True)

expect("a body GitHub did not send is reported by its status",
       g.describe("Hess", "pirl-unc/Hess", 500, None)[0].endswith("answers 500"), True)

MAPPING = pathlib.Path(__file__).resolve().parent.parent / "docs" / "project_repositories.yaml"
mapping = g.load_mapping(MAPPING)
expect("every project in the mapping names a repository",
       all("repository" in entry for entry in mapping["projects"].values()), True)
try:
    import yaml
    loaded = yaml.safe_load(MAPPING.read_text())
    expect("the hand reader agrees with PyYAML on the projects",
           mapping["projects"], loaded["projects"])
    expect("and on the projects with no repository",
           mapping["unmapped"], loaded["unmapped"])
except ImportError:
    print("ok   PyYAML is absent here, which is the case the hand reader is for")

print(f"{FAILED} expectation(s) failed")
sys.exit(1 if FAILED else 0)
