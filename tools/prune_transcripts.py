#!/usr/bin/env python3
"""Shrink old session transcripts without losing what happened in them.

Every session of an agent is written to disk as it runs, one file per session
under `claude_home/.claude/projects/<slug>/`. They are the only record of a
conversation, and a clone reads them to catch up, so they are kept. They are
also mostly bytes nobody will read again: a screenshot the session looked at
once, the full text of every file it opened, the structured copy of each tool
result that sits beside the one in the message.

This removes those and keeps the conversation: what the user said, what the
agent said and thought, and what each tool call asked for. A tool's answer is
kept to its first lines, with a marker saying how much went.

    prune_transcripts.py DIR                 what it would save, per session
    prune_transcripts.py DIR --prune         rewrite the old ones
    prune_transcripts.py DIR --prune --days 30 --keep 2000

Nothing is deleted. Each original is moved into `pruned_originals/` beside the
transcripts, for the user to empty once the pruned files have been read. The
newest sessions are left alone (`--days`, 14 by default), because a session
that may still be resumed is one whose file Claude Code still reads.
"""
import argparse
import gzip
import hashlib
import json
import pathlib
import re
import shutil
import sys
import time

# Written beside each message by the client, and a duplicate of what the
# message already carries, or state only the live session used.
DROP_KEYS = ("toolUseResult", "wireToolInputs", "attachment",
             "serverClassifierContext", "rendered")


def prune_blocks(content, keep: int) -> tuple:
    """A message's content with the bulk taken out. Returns (content, bytes saved)."""
    if not isinstance(content, list):
        return content, 0
    saved = 0
    out = []
    for b in content:
        if not isinstance(b, dict):
            out.append(b)
            continue
        if b.get("type") == "image" or (
                b.get("type") == "tool_result"
                and isinstance(b.get("content"), list)
                and any(isinstance(x, dict) and x.get("type") == "image"
                        for x in b["content"])):
            before = len(json.dumps(b))
            kept = {"type": b.get("type", "image"), "pruned": "an image this "
                    "session looked at, removed to save space"}
            for k in ("tool_use_id", "is_error"):
                if k in b:
                    kept[k] = b[k]
            saved += before - len(json.dumps(kept))
            out.append(kept)
            continue
        if b.get("type") == "tool_result":
            text = b.get("content")
            if isinstance(text, list):
                text = "".join(x.get("text", "") for x in text
                               if isinstance(x, dict))
            if isinstance(text, str) and len(text) > keep:
                before = len(json.dumps(b))
                b = dict(b)
                b["content"] = (text[:keep]
                                + f"\n\n[{len(text) - keep} more characters "
                                  "removed when this transcript was pruned]")
                saved += before - len(json.dumps(b))
            out.append(b)
            continue
        out.append(b)
    return out, saved


def prune_line(entry: dict, keep: int) -> tuple:
    saved = 0
    for k in DROP_KEYS:
        if k in entry:
            saved += len(json.dumps(entry[k]))
            del entry[k]
    msg = entry.get("message")
    if isinstance(msg, dict):
        content, s = prune_blocks(msg.get("content"), keep)
        msg["content"] = content
        saved += s
    return entry, saved


def session_of(path: pathlib.Path) -> str:
    return path.stem


SMALL = 8192          # a line this size or under is left out of the estimate


def summarise(path: pathlib.Path, keep: int) -> dict:
    """What this transcript holds, and what pruning it would save.

    The saving is measured on the lines that carry it. A transcript is read
    whole at a megabyte a line in places, and parsing every short line to find
    that it saves a few hundred bytes made a sweep of every agent take minutes;
    the lines under `SMALL` are counted and not parsed, so the figure is a
    little under what pruning actually takes out.
    """
    turns = user = assistant = 0
    saved = 0
    for line in open(path, errors="replace"):
        turns += 1
        if len(line) <= SMALL:
            # Cheap enough to classify without building the object.
            if '"type":"assistant"' in line or '"type": "assistant"' in line:
                assistant += 1
            elif ('"type":"user"' in line or '"type": "user"' in line) \
                    and '"tool_result"' not in line:
                user += 1
            continue
        try:
            e = json.loads(line)
        except Exception:
            continue
        t = e.get("type")
        if t == "user":
            c = (e.get("message") or {}).get("content")
            blocks = c if isinstance(c, list) else []
            if isinstance(c, str) or not any(
                    isinstance(b, dict) and b.get("type") == "tool_result"
                    for b in blocks):
                user += 1
        elif t == "assistant":
            assistant += 1
        _, s = prune_line(e, keep)
        saved += s
    size = path.stat().st_size
    return {"path": path, "size": size, "turns": turns, "user": user,
            "assistant": assistant, "saved": saved,
            "age_days": (time.time() - path.stat().st_mtime) / 86400}


def session_name(path: pathlib.Path) -> str:
    """What a session's files are called: its date and the head of its id.

    A digest and the conversation it was written from carry the same name, so
    the two line up in a listing (the reader, 2026-10-17). The date comes from
    the first timestamp in the transcript, and from the file's own time when it
    carries none.
    """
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
    """The conversation alone: what the user said, what the agent said, what it
    was thinking, in order, with no tool traffic at all.

    This is the copy a later session reads to find out what happened, because
    it is about a hundredth of the size: one real session of 5.06 MB has 29 KB
    of conversation in it. Nothing here is written by a model; the text is
    copied, not restated.
    """
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    turn = 0
    for line in open(path, errors="replace"):
        try:
            e = json.loads(line)
        except Exception:
            continue
        who = e.get("type")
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
            # Every turn carries a mark of its own, `[t007]`, and the id of the
            # entry it came from. A digest cites the marks it was written from,
            # so a reader goes to the passage rather than reading the session
            # again, and the same id finds it in the transcript (the reader,
            # 2026-10-17).
            turn += 1
            head = f"## [t{turn:03d}] {who}" + (" (thinking)" if kind == "thinking" else "")
            lines.append(f"{head}" + (f"  `{uuid}`" if uuid else "")
                         + f"\n\n{body.strip()}\n")
    out.write_text(
        f"# {path.stem}\n\nThe conversation of this session, copied from its "
        "transcript: every word as it was written, with the tool traffic left "
        "out. Each turn carries a mark, `[t007]`, which a digest cites, and the "
        "id of the transcript entry it came from, which finds the same place in "
        "the `.jsonl`.\n\n" + "\n".join(lines))
    return out.stat().st_size


def prune(path: pathlib.Path, keep: int, archive: pathlib.Path,
          words: pathlib.Path | None = None) -> dict:
    """Rewrite one transcript, keeping the whole of it elsewhere.

    Three copies come out of one: the original, compressed, in `archive/`; the
    transcript itself with the payload taken out, in place; and, when asked,
    the conversation alone in `words/`.
    """
    tmp = path.with_suffix(".jsonl.pruning")
    before = path.stat().st_size
    with open(path, errors="replace") as src, open(tmp, "w") as dst:
        for line in src:
            try:
                e = json.loads(line)
            except Exception:
                dst.write(line)
                continue
            e, _ = prune_line(e, keep)
            dst.write(json.dumps(e) + "\n")
    words_size = (write_words(path, words / (session_name(path) + ".md"))
                  if words else 0)
    archive.mkdir(parents=True, exist_ok=True)
    # The whole of it, compressed, before anything is replaced: a pruned
    # transcript cannot be unpruned, and this is the only record of what was
    # said. Nothing is deleted here, ever.
    gz = archive / (path.name + ".gz")
    digest = hashlib.sha256()
    with open(path, "rb") as src, gzip.open(gz, "wb", compresslevel=9) as dst:
        while chunk := src.read(1 << 20):
            digest.update(chunk)
            dst.write(chunk)
    # Read the archive back before anything is replaced. A compressed copy that
    # cannot be read is not a copy, and this is the only record of what was said.
    check = hashlib.sha256()
    with gzip.open(gz, "rb") as fh:
        while chunk := fh.read(1 << 20):
            check.update(chunk)
    if check.digest() != digest.digest():
        tmp.unlink(missing_ok=True)
        raise OSError(f"the archive of {path.name} does not read back the same; "
                      "nothing was replaced")
    # The original, kept until the user empties the folder, because nothing in
    # this tool deletes anything.
    replaced = archive / "replaced_originals"
    replaced.mkdir(parents=True, exist_ok=True)
    path.replace(replaced / path.name)
    tmp.replace(path)
    return {"before": before, "after": path.stat().st_size,
            "archived": gz.stat().st_size, "words": words_size}


def transcript_dirs(root: pathlib.Path) -> list:
    """Every folder of transcripts under `root`: each agent's own Claude home,
    and the home of each session slot inside it.

    One command covers every agent because this agent mounts them all. An agent
    cannot be expected to prune its own: the file being written is the session
    doing the pruning.
    """
    out = []
    for home in sorted(root.glob("*/claude_home")) + sorted(
            root.glob("*/*/claude_home")) + sorted(
            root.glob("*/*/comms/clones/*/claude_home")) + sorted(
            root.glob("*/*/*/comms/clones/*/claude_home")):
        out += [p for p in sorted((home / ".claude" / "projects").glob("*"))
                if p.is_dir()]
    return out


def live_setups(root: pathlib.Path, minutes: float) -> set:
    """The agents whose sessions have spoken recently; theirs are left alone."""
    try:
        from live_sessions import find_setups, sessions
    except Exception:
        return set()
    now = time.time()
    out = set()
    for setup in find_setups(root):
        for s in sessions(setup):
            last = max([x for x in (s["updated"], s["transcript_mtime"]) if x],
                       default=0)
            if last and (now - last) / 60 <= minutes:
                out.add(str(setup))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("directory", type=pathlib.Path, nargs="?",
                    help="the folder of .jsonl transcripts")
    ap.add_argument("--all", dest="root", type=pathlib.Path, nargs="?",
                    const=pathlib.Path("/managed"),
                    help="every agent under this root (/managed by default), "
                         "and every session slot inside each of them")
    ap.add_argument("--prune", action="store_true",
                    help="rewrite them; without this it only reports")
    ap.add_argument("--days", type=float, default=14,
                    help="leave anything newer than this alone (default 14)")
    ap.add_argument("--keep", type=int, default=2000,
                    help="characters of each tool result to keep (default 2000)")
    ap.add_argument("--no-words", action="store_true",
                    help="do not write the conversation-only copy")
    ap.add_argument("--words-only", action="store_true",
                    help="write the conversation-only copies and change "
                         "nothing else: no archive, no rewriting")
    ap.add_argument("--min-mb", type=float, default=0.0,
                    help="only touch files at least this big")
    a = ap.parse_args(argv)
    if not a.directory and not a.root:
        sys.exit("name a folder of transcripts, or --all for every agent")
    if a.directory and not a.directory.is_dir():
        sys.exit(f"not a directory: {a.directory}")

    if a.root:
        dirs = transcript_dirs(a.root)
        busy = live_setups(a.root, 30)
        if busy:
            print("left alone, a session spoke in the last 30 minutes: "
                  + ", ".join(sorted(pathlib.Path(b).name for b in busy)))
        dirs = [d for d in dirs
                if not any(str(d).startswith(b + "/") for b in busy)]
    else:
        dirs = [a.directory]

    rows = []
    for d in dirs:
        live = {p.stem for p in d.glob("*.jsonl")
                if (time.time() - p.stat().st_mtime) < 60 * 30}
        for p in sorted(d.glob("*.jsonl"), key=lambda x: -x.stat().st_size):
            if p.stem in live:
                continue
            s = summarise(p, a.keep)
            if s["age_days"] < a.days or s["size"] < a.min_mb * 1e6:
                continue
            rows.append(s)
    rows.sort(key=lambda r: -r["size"])

    total_before = sum(r["size"] for r in rows)
    total_saved = sum(r["saved"] for r in rows)
    print(f"{len(rows)} transcript(s) in {len(dirs)} folder(s), older than "
          f"{a.days:g} days, "
          f"{total_before/1e6:.0f} MB, about {total_saved/1e6:.0f} MB of it "
          "removable")
    for r in rows[:15]:
        print(f"  {r['size']/1e6:6.1f} MB  -{r['saved']/1e6:5.1f} MB  "
              f"{r['age_days']:5.1f}d  {r['user']:4d} from the user, "
              f"{r['assistant']:5d} from the agent  {r['path'].stem[:8]}")
    if len(rows) > 15:
        print(f"  ... and {len(rows) - 15} more")
    thin = [r for r in rows if r["user"] <= 1 and r["assistant"] <= 2]
    if thin:
        print(f"{len(thin)} of them hold one exchange or less, "
              f"{sum(r['size'] for r in thin)/1e6:.1f} MB: a session that "
              "started and stopped.")
    if a.words_only:
        total = 0
        for r in rows:
            out = (r["path"].parent / "words"
                   / (session_name(r["path"]) + ".md"))
            total += write_words(r["path"], out)
        print(f"wrote the conversation of {len(rows)} session(s) to words/, "
              f"{total/1e6:.1f} MB in all; nothing else was touched")
        return 0
    if not a.prune:
        print("nothing written; pass --prune to rewrite them")
        return 0

    trash = None
    done = after = archived = wordbytes = 0
    where = set()
    for r in rows:
        # Beside the transcripts they came from, so an agent's own record stays
        # in that agent's own folder.
        archive = r["path"].parent / "archive"
        words = None if a.no_words else r["path"].parent / "words"
        where.add(str(archive))
        res = prune(r["path"], a.keep, archive, words)
        done += 1
        after += res["after"]
        archived += res["archived"]
        wordbytes += res["words"]
    print(f"pruned {done} transcript(s): {total_before/1e6:.0f} MB -> "
          f"{after/1e6:.0f} MB, with the whole of each one kept compressed "
          f"({archived/1e6:.0f} MB) in "
          + (next(iter(where)) if len(where) == 1
             else f"{len(where)} archive/ folders, one per agent")
          + (f", and the conversation alone in words/ ({wordbytes/1e6:.1f} MB)"
             if wordbytes else "")
          + ". Each archive was read back and compared before anything was "
            "replaced; the originals are in archive/replaced_originals/, for "
            "you to empty.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
