#!/usr/bin/env python3
"""Checks for tools/put_repo_file.py: what is sent, and what each answer means.

What this pins:

* the content sent decodes back to the file's own bytes, byte for byte;
* the blob hash is sent where the file is being replaced and left out where it
  is being created, since GitHub refuses a replacement that carries none;
* a refused write is reported as the file having moved, and never as success;
* a 404 is reported as both possibilities, because a repository this token
  cannot write answers the same as one that is not there;
* a write that landed names the commit.

    python3 /workspace/tools/test_put_repo_file.py
"""
import base64
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import put_repo_file as p  # noqa: E402

FAILED = 0


def expect(name, got, want):
    global FAILED
    if got == want:
        print(f"ok   {name}")
    else:
        FAILED += 1
        print(f"FAIL {name}: got {got!r}, want {want!r}")


CONTENT = "one line\nand a second, with an accent: é\n".encode()

body = p.request_body(CONTENT, "a message", "master", "abc123")
expect("the content decodes back to the file's own bytes",
       base64.b64decode(body["content"]), CONTENT)
expect("the commit message is sent", body["message"], "a message")
expect("the branch is sent", body["branch"], "master")
expect("the blob hash is sent when the file is being replaced", body["sha"], "abc123")

body = p.request_body(CONTENT, "a message", "master", None)
expect("and left out when the file is being created", "sha" in body, False)

line, landed = p.report(201, {"commit": {"sha": "0123456789"}}, "o/r", "MAIL.md")
expect("a write that landed names the commit", "commit 0123456" in line, True)
expect("and is reported as landed", landed, True)

line, landed = p.report(409, {}, "o/r", "MAIL.md")
expect("a refused write says the file moved", "moved since it was read" in line, True)
expect("and is not reported as landed", landed, False)

line, landed = p.report(404, {}, "o/r", "MAIL.md")
expect("a 404 gives both readings", "cannot write" in line and "not there" in line, True)

line, landed = p.report(422, {"message": "Invalid request"}, "o/r", "MAIL.md")
expect("another answer carries GitHub's own words", "Invalid request" in line, True)
expect("and is not reported as landed", landed, False)

print(f"{FAILED} expectation(s) failed")
sys.exit(1 if FAILED else 0)
