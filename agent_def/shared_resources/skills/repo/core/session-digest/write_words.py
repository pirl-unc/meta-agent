#!/usr/bin/env python3
"""Copy the conversation out of a session's transcript, so a digest can be written from it.

A transcript is mostly machine payload: a screenshot looked at once, the text of
every file opened, the structured copy of each tool answer. The conversation
inside it is about a hundredth of the size. This writes that out, word for word,
and marks every turn so a digest can cite the passage it came from.

    write_words.py                      every transcript of this agent
    write_words.py DIR [DIR...]         the transcript folders to read
    write_words.py --days 3             only sessions at least this old

It writes `words/<date>_<id head>.md` beside each transcript and changes nothing
else. A copy already there is kept, unless its transcript has been written to
since, which is a session that was resumed: then the copy is written again, so a
digest is never written from a conversation that stops short of the session.
Run it before writing digests: `SDG-W01` says a digest is written from the
conversation, not from the transcript.
"""
import argparse
import json
import pathlib
import re
import sys
import time

DEFAULT_ROOTS = ("/workspace/claude_home/.claude/projects",
                 "/claude_home/.claude/projects")

# The two entry types that hold what was said. Every other type a transcript
# carries is machine payload.
SPOKEN = ("user", "assistant")


def session_name(path: pathlib.Path) -> str:
    """A session's files are named for its date and the head of its id, so the
    conversation and the digest written from it sort together."""
    stamp = ""
    try:
        with open(path, errors="replace") as fh:
            for line in fh:
                m = re.search(r'"timestamp"\s*:\s*"(\d{4}-\d{2}-\d{2})', line)
                if m:
                    stamp = m.group(1)
                    break
    except OSError:
        pass
    if not stamp:
        stamp = time.strftime("%Y-%m-%d", time.localtime(path.stat().st_mtime))
    return f"{stamp}_{path.stem[:8]}"


def write_words(path: pathlib.Path, out: pathlib.Path) -> int:
    """The conversation alone: every word the user and the agent wrote, in order,
    with no tool traffic, each turn marked `[t007]` and carrying the id of the
    transcript entry it came from."""
    out.parent.mkdir(parents=True, exist_ok=True)
    lines, turn = [], 0
    for line in open(path, errors="replace"):
        try:
            e = json.loads(line)
        except Exception:
            continue
        who = e.get("type")
        # A message the user sends while the agent is working is recorded as an
        # `attachment` entry of its own and as no `user` entry, so the filter
        # below drops it. Those interjections are the corrections a digest
        # exists to quote (`SDG-S02`): one of them, read back from the request
        # payload, was the only citation of a digest that could not be carried
        # across when the payload stopped being copied (2026-11-05).
        att = e.get("attachment") or {}
        if who == "attachment" and att.get("type") == "queued_command" \
                and (att.get("origin") or {}).get("kind") == "human":
            body = (att.get("prompt") or "").strip()
            if body:
                turn += 1
                sent = str(e.get("uuid") or "")[:8]
                lines.append(f"## [t{turn:03d}] user (sent mid-turn)"
                             + (f"  `{sent}`" if sent else "") + f"\n\n{body}\n")
            continue
        # An `api-request-blob` entry carries the whole request sent to the
        # model: the managed rule file, the agent's own, and every hook's
        # output. Copying those entries made the conversation of a session with
        # two user turns 136 KB, held the rule files a second time, and numbered
        # the payload among the turns a digest cites (2026-11-05).
        if who not in SPOKEN:
            continue
        uuid = str(e.get("uuid") or "")[:8]
        c = (e.get("message") or {}).get("content")
        blocks = (c if isinstance(c, list)
                  else [{"type": "text", "text": c}] if isinstance(c, str) else [])
        for b in blocks:
            if not isinstance(b, dict):
                continue
            kind = b.get("type")
            body = (b.get("text") if kind == "text"
                    else b.get("thinking") if kind == "thinking" else None)
            if not (body or "").strip():
                continue
            turn += 1
            head = f"## [t{turn:03d}] {who}" + (" (thinking)" if kind == "thinking" else "")
            lines.append(head + (f"  `{uuid}`" if uuid else "")
                         + f"\n\n{body.strip()}\n")
    out.write_text(
        f"# {path.stem}\n\nThe conversation of this session, copied from its "
        "transcript: every word as it was written, with the tool traffic left "
        "out. Each turn carries a mark, `[t007]`, which a digest cites, and the "
        "id of the transcript entry it came from, which finds the same place in "
        "the `.jsonl`.\n\n" + "\n".join(lines))
    return out.stat().st_size


def folders(given) -> list:
    if given:
        out = []
        for g in given:
            d = pathlib.Path(g)
            # A named folder that holds no transcript but whose children do is a
            # projects directory: descend rather than reporting nothing written,
            # which is what a run against three such folders did (2026-10-20).
            if d.is_dir() and not any(d.glob("*.jsonl")):
                kids = [k for k in sorted(d.glob("*")) if k.is_dir() and any(k.glob("*.jsonl"))]
                if kids:
                    out += kids
                    continue
            out.append(d)
        return out
    out = []
    for root in DEFAULT_ROOTS:
        out += [p for p in sorted(pathlib.Path(root).glob("*")) if p.is_dir()] \
            if pathlib.Path(root).is_dir() else []
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("directory", nargs="*", help="transcript folders to read")
    ap.add_argument("--days", type=float, default=0.0,
                    help="only sessions at least this many days old")
    ap.add_argument("--force", action="store_true",
                    help="rewrite a conversation that is already there")
    a = ap.parse_args(argv)
    dirs = folders(a.directory)
    if not dirs:
        sys.exit("no transcript folder found; name one")
    written = total = 0
    for d in dirs:
        for tr in sorted(d.glob("*.jsonl")):
            age = (time.time() - tr.stat().st_mtime) / 86400
            if age < a.days:
                continue
            out = d / "words" / (session_name(tr) + ".md")
            # A session resumed after its conversation was copied has turns the
            # copy does not, and a digest written from that copy ends where the
            # copy does: one session of 195 turns was digested at 43 of them,
            # with everything it decided afterwards missing (2026-10-28). A copy
            # older than its transcript is written again.
            if out.exists() and not a.force \
                    and out.stat().st_mtime >= tr.stat().st_mtime:
                continue
            total += write_words(tr, out)
            written += 1
    print(f"wrote the conversation of {written} session(s), "
          f"{total/1e6:.1f} MB in all; nothing else was touched")
    return 0


if __name__ == "__main__":
    sys.exit(main())
