#!/usr/bin/env python3
"""Say whether a token reaches each project's repository, and whether it may write it.

Run this before any session is asked to write a project's mail files. GitHub
answers a caller with no rights to a private repository exactly as it answers a
caller asking about a repository that does not exist: 404 either way. So a
session that cannot read a repository learns nothing about why, and a write
attempted on that guess fails with the same code.

For each repository in `docs/project_repositories.yaml` it reports whether the
token reaches it, whether GitHub calls it private, whether the token may push to
it, and the default branch GitHub names. The token is read from a file or the
environment and is never printed.

    python3 /workspace/tools/check_github_access.py
    python3 /workspace/tools/check_github_access.py --token-file PATH
"""

import argparse
import json
import os
import pathlib
import subprocess
import sys

MAPPING = pathlib.Path(__file__).resolve().parent.parent / "docs" / "project_repositories.yaml"
MAC_TOKEN_FILE = "~/Documents/Personal/agent_work/system/secrets/github_token"


def default_token_file():
    """Where the token sits: under the machine's tree where one is named, else the Mac's.

    A session reaches it only where a bind brings it in, so a container passes
    `--token-file` or sets `GITHUB_TOKEN` instead.
    """
    tree = os.environ.get("AGENT_TREE")
    if tree:
        return pathlib.Path(tree) / "system" / "secrets" / "github_token"
    return pathlib.Path(MAC_TOKEN_FILE).expanduser()


def load_mapping(path):
    """The project-to-repository mapping, read without PyYAML.

    The Mac's own python carries no PyYAML and this check runs there, so the
    file is read by hand. It holds one shape: `projects:` with an entry per
    project, each entry a few `key: value` lines, and `unmapped:` as a list.
    """
    projects = {}
    unmapped = []
    section = None
    project = None
    for raw in path.read_text().splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip())
        stripped = line.strip()
        if indent == 0:
            section = stripped.rstrip(":") if stripped.endswith(":") else None
            project = None
            continue
        if section == "unmapped" and stripped.startswith("- "):
            unmapped.append(stripped[2:].strip())
            continue
        if section == "projects":
            if indent == 2 and stripped.endswith(":"):
                project = stripped.rstrip(":")
                projects[project] = {}
            elif project and ":" in stripped:
                key, value = stripped.split(":", 1)
                projects[project][key.strip()] = value.strip()
    return {"projects": projects, "unmapped": unmapped}


def fetch(repository, token):
    """GitHub's answer about one repository: (status, parsed body or None)."""
    command = ["curl", "-s", "-w", "\n%{http_code}",
               "-H", "Accept: application/vnd.github+json"]
    if token:
        command += ["-H", f"Authorization: Bearer {token}"]
    command.append(f"https://api.github.com/repos/{repository}")
    result = subprocess.run(command, capture_output=True, text=True, timeout=60)
    text = result.stdout.rsplit("\n", 1)
    if len(text) != 2:
        return 0, None
    body, status = text
    try:
        return int(status.strip()), json.loads(body)
    except (ValueError, json.JSONDecodeError):
        return (int(status.strip()) if status.strip().isdigit() else 0), None


def describe(project, repository, status, body):
    """One line for a repository, and whether it is ready to be written."""
    if status == 404:
        return (f"{project}: {repository} answers 404, which is both a private "
                "repository this token cannot see and a repository that is not "
                "there"), False
    if status == 401:
        return f"{project}: {repository} refuses the token (401)", False
    if status != 200 or not isinstance(body, dict):
        return f"{project}: {repository} answers {status}", False
    private = "private" if body.get("private") else "PUBLIC"
    branch = body.get("default_branch", "?")
    may_write = bool((body.get("permissions") or {}).get("push"))
    wording = "may write" if may_write else "cannot write"
    return (f"{project}: {repository} is {private}, default branch {branch}, "
            f"this token {wording}"), (may_write and bool(body.get("private")))


def read_token(path):
    """The token from the file, or from the environment, or None."""
    for name in ("GITHUB_TOKEN", "GH_TOKEN"):
        if os.environ.get(name):
            return os.environ[name].strip()
    if path and path.is_file():
        return path.read_text().strip()
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--token-file", type=pathlib.Path, default=default_token_file(),
                        help=f"default: $AGENT_TREE/system/secrets/github_token, "
                             f"else {MAC_TOKEN_FILE}")
    parser.add_argument("--mapping", type=pathlib.Path, default=MAPPING,
                        help="the file naming each project's repository")
    args = parser.parse_args()

    mapping = load_mapping(args.mapping)
    token = read_token(args.token_file)
    if not token:
        print(f"no token at {args.token_file}: write one there, or set "
              "GITHUB_TOKEN, or pass --token-file. Inside a session that file "
              "is reachable only where a bind brings it in.")
        return 1

    ready = 0
    projects = mapping.get("projects") or {}
    for project, entry in sorted(projects.items()):
        repository = entry["repository"]
        status, body = fetch(repository, token)
        line, good = describe(project, repository, status, body)
        print(line)
        ready += 1 if good else 0
    for project in mapping.get("unmapped") or []:
        print(f"{project}: no repository stated, so nothing can be written there")
    print(f"{ready} of {len(projects)} repositories are private and writable "
          "with this token")
    return 0 if ready == len(projects) and projects else 1


if __name__ == "__main__":
    sys.exit(main())
