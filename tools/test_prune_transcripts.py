#!/usr/bin/env python3
"""Self-test for prune_transcripts.py.

A transcript is the only record of a conversation, so what this pins is what
survives: every line, in order, with what the user said, what the agent said and
thought, and what each tool call asked for. What goes is the bulk nobody reads
again, and the original file is moved rather than removed, because a pruned
transcript cannot be unpruned.

    python3 /workspace/tools/test_prune_transcripts.py
"""
import json
import pathlib
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import prune_transcripts as pt

FAILED = []


def expect(ok, what, detail=""):
    print(("ok    " if ok else "FAIL  ") + what + (f"  [{detail}]" if not ok and detail else ""))
    if not ok:
        FAILED.append(what)


def transcript(path: pathlib.Path, days_old: float = 30) -> pathlib.Path:
    lines = [
        {"type": "user", "uuid": "1",
         "message": {"content": "do the thing, please"}},
        {"type": "assistant", "uuid": "2",
         "message": {"content": [
             {"type": "thinking", "thinking": "weighing it up"},
             {"type": "text", "text": "Here is what I found."},
             {"type": "tool_use", "name": "Bash", "id": "t1",
              "input": {"command": "grep -rn needle haystack"}}]}},
        {"type": "user", "uuid": "3",
         "toolUseResult": {"stdout": "x" * 40000},
         "message": {"content": [
             {"type": "tool_result", "tool_use_id": "t1",
              "content": "a line of output\n" + "x" * 40000}]}},
        {"type": "user", "uuid": "4",
         "message": {"content": [
             {"type": "tool_result", "tool_use_id": "t2",
              "content": [{"type": "image",
                           "source": {"type": "base64", "data": "A" * 200000}}]}]}},
        {"type": "assistant", "uuid": "5", "wireToolInputs": {"junk": "y" * 5000},
         "message": {"content": [{"type": "text", "text": "Done."}]}},
    ]
    path.write_text("\n".join(json.dumps(x) for x in lines) + "\n")
    old = time.time() - days_old * 86400
    import os
    os.utime(path, (old, old))
    return path


def main() -> int:
    tmp = pathlib.Path(tempfile.mkdtemp())
    p = transcript(tmp / "abcdef12-0000-0000-0000-000000000000.jsonl")
    before = p.stat().st_size

    s = pt.summarise(p, keep=200)
    expect(s["user"] == 1 and s["assistant"] == 2,
           f"a tool result is not counted as something the user said: {s['user']} "
           f"from the user, {s['assistant']} from the agent")
    expect(s["saved"] > before * 0.8,
           f"most of the file is removable: {s['saved']} of {before}")

    pt.main([str(tmp), "--prune", "--days", "7", "--keep", "200"])
    after = p.stat().st_size
    expect(after < before / 5, f"the file shrank: {before} -> {after}")

    kept = [json.loads(l) for l in open(p)]
    expect(len(kept) == 5, f"every line is still there, in order: {len(kept)}")
    expect(kept[0]["message"]["content"] == "do the thing, please",
           "what the user asked for is untouched")
    texts = [b["text"] for b in kept[1]["message"]["content"]
             if b.get("type") == "text"]
    thinks = [b for b in kept[1]["message"]["content"]
              if b.get("type") == "thinking"]
    tools = [b for b in kept[1]["message"]["content"]
             if b.get("type") == "tool_use"]
    expect(texts == ["Here is what I found."], "what the agent said is untouched")
    expect(bool(thinks), "and what it was thinking")
    expect(tools and tools[0]["input"]["command"] == "grep -rn needle haystack",
           "and what each tool call asked for, which is what it did")
    res = kept[2]["message"]["content"][0]["content"]
    expect(res.startswith("a line of output") and "more characters removed" in res,
           f"a long answer keeps its first lines and says what went: {res[:60]!r}")
    expect("toolUseResult" not in kept[2],
           "the duplicate copy of that answer is gone")
    expect("wireToolInputs" not in kept[4],
           "and so is the client's own bookkeeping")
    img = kept[3]["message"]["content"][0]
    expect("pruned" in img and "A" * 100 not in json.dumps(img),
           "an image is replaced by a line saying it was there")

    import gzip
    gz = tmp / "archive" / (p.name + ".gz")
    expect(gz.exists(), "the whole of the original is archived beside it")
    if gz.exists():
        whole = gzip.open(gz, "rb").read()
        expect(len(whole) == before,
               f"and the archive is the file itself, byte for byte: "
               f"{len(whole)} of {before}")
        expect(b"do the thing, please" in whole and b"A" * 1000 in whole,
               "including the image the pruned copy no longer carries")

    left = tmp / "archive" / "replaced_originals" / p.name
    expect(left.exists() and left.stat().st_size == before,
           "and the file it replaced is kept whole, for the user to empty")

    w = tmp / "words" / (pt.session_name(tmp / "archive" / "replaced_originals"
                                        / p.name) + ".md")
    expect(w.exists(), "the conversation alone is written beside it")
    if w.exists():
        said = w.read_text()
        expect("do the thing, please" in said and "Here is what I found." in said
               and "weighing it up" in said,
               "with every word of it, copied and not restated")
        expect("grep -rn needle haystack" not in said and "xxxxx" not in said,
               "and none of the tool traffic")
        expect(w.stat().st_size < before / 50,
               f"at a fraction of the size: {w.stat().st_size} of {before}")
        expect(w.name.startswith("20") and w.name.endswith(".md")
               and p.stem[:8] in w.name,
               f"named for its date and its session, as a digest is: {w.name}")

    # A session that is still being written is left alone, whatever its age.
    live = transcript(tmp / "ffffffff-0000-0000-0000-000000000000.jsonl", days_old=0)
    live_before = live.stat().st_size
    pt.main([str(tmp), "--prune", "--days", "0", "--keep", "200"])
    expect(live.stat().st_size == live_before,
           "a transcript written in the last half hour is not touched")

    print()
    if FAILED:
        print(f"{len(FAILED)} check(s) failed")
        return 1
    print("every check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
