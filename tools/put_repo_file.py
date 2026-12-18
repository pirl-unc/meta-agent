#!/usr/bin/env python3
"""Write one file into a GitHub repository, without cloning it.

No agent image carries ssh, so no session clones or pushes a project
repository. The one route is the contents API over HTTPS: read the file's
current blob hash, send the new content with that hash, and GitHub refuses the
write where the file has moved since rather than taking it. That refusal is what
lets two writers share a repository with no lock, so it is reported and never
worked around.

It reads nothing but the standard library and calls `curl`, so it runs on the
Mac as well as in a session, and it prints no part of the token.

    python3 /workspace/tools/put_repo_file.py --repository OWNER/NAME \\
        --path MAIL.md --file ./MAIL.md --message "..."
"""

import argparse
import base64
import json
import os
import pathlib
import subprocess
import sys
import tempfile

MAC_TOKEN_FILE = "~/Documents/Personal/agent_work/system/secrets/github_token"


def default_token_file():
    """Where the token sits: under the machine's tree where one is named, else the Mac's."""
    tree = os.environ.get("AGENT_TREE")
    if tree:
        return pathlib.Path(tree) / "system" / "secrets" / "github_token"
    return pathlib.Path(MAC_TOKEN_FILE).expanduser()


def read_token(path):
    """The token from the environment, or from the file, or None."""
    for name in ("GITHUB_TOKEN", "GH_TOKEN"):
        if os.environ.get(name):
            return os.environ[name].strip()
    if path and path.is_file():
        return path.read_text().strip()
    return None


def call(url, token, method="GET", body_file=None):
    """One API call: (status, parsed body or None)."""
    command = ["curl", "-s", "-w", "\n%{http_code}", "-X", method,
               "-H", "Accept: application/vnd.github+json",
               "-H", f"Authorization: Bearer {token}"]
    if body_file:
        command += ["-H", "Content-Type: application/json", "--data", f"@{body_file}"]
    command.append(url)
    result = subprocess.run(command, capture_output=True, text=True, timeout=300)
    text = result.stdout.rsplit("\n", 1)
    if len(text) != 2:
        return 0, None
    payload, status = text
    try:
        return int(status.strip()), json.loads(payload)
    except (ValueError, json.JSONDecodeError):
        return (int(status.strip()) if status.strip().isdigit() else 0), None


def current_sha(repository, path, branch, token):
    """The file's blob hash, or None where the repository has no such file yet."""
    url = (f"https://api.github.com/repos/{repository}/contents/{path}"
           f"?ref={branch}")
    status, body = call(url, token)
    if status == 200 and isinstance(body, dict):
        return body.get("sha")
    return None


def request_body(content, message, branch, sha):
    """What the write sends, as the API wants it."""
    body = {"message": message, "branch": branch,
            "content": base64.b64encode(content).decode("ascii")}
    if sha:
        body["sha"] = sha
    return body


def report(status, body, repository, path):
    """One line for what GitHub did, and whether the write landed."""
    if status in (200, 201) and isinstance(body, dict):
        commit = (body.get("commit") or {}).get("sha", "")[:7]
        return f"wrote {repository}/{path} as commit {commit}", True
    if status == 409:
        return (f"{repository}/{path} moved since it was read, so nothing was "
                "written: read it again and reapply"), False
    if status == 404:
        return (f"{repository}/{path}: 404, which is both a repository this token "
                "cannot write and one that is not there"), False
    message = (body or {}).get("message", "") if isinstance(body, dict) else ""
    return f"{repository}/{path}: {status} {message}".rstrip(), False


def put(repository, path, content, message, branch, token):
    """Write the file, carrying the hash it was read at. Returns (line, landed)."""
    sha = current_sha(repository, path, branch, token)
    body = request_body(content, message, branch, sha)
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as handle:
        json.dump(body, handle)
        body_file = handle.name
    try:
        url = f"https://api.github.com/repos/{repository}/contents/{path}"
        status, answer = call(url, token, "PUT", body_file)
    finally:
        os.unlink(body_file)
    return report(status, answer, repository, path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", required=True, help="OWNER/NAME")
    parser.add_argument("--path", required=True, help="the path inside the repository")
    parser.add_argument("--file", required=True, type=pathlib.Path,
                        help="the local file to send")
    parser.add_argument("--message", required=True, help="the commit message")
    parser.add_argument("--branch", default="master")
    parser.add_argument("--token-file", type=pathlib.Path, default=default_token_file())
    parser.add_argument("--dry-run", action="store_true",
                        help="say what would be sent and send nothing")
    args = parser.parse_args()

    if not args.file.is_file():
        print(f"no file at {args.file}")
        return 1
    content = args.file.read_bytes()
    token = read_token(args.token_file)
    if not token:
        print(f"no token at {args.token_file}: write one there, or set GITHUB_TOKEN")
        return 1

    if args.dry_run:
        sha = current_sha(args.repository, args.path, args.branch, token)
        state = f"replacing the file at {sha[:7]}" if sha else "creating the file"
        print(f"would write {len(content)} bytes to {args.repository}/{args.path} "
              f"on {args.branch}, {state}")
        return 0

    line, landed = put(args.repository, args.path, content, args.message,
                       args.branch, token)
    print(line)
    return 0 if landed else 1


if __name__ == "__main__":
    sys.exit(main())
