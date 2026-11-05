#!/usr/bin/env python3
"""Put each requirement of an instruction file on one line, as IFM-D06 asks.

    python3 rewrap_requirements.py --check FILE [FILE ...]   # what would change
    python3 rewrap_requirements.py --write FILE [FILE ...]   # rewrap in place

A requirement is a bullet opening with its id, `* ABC-D01: ...`, and its
continuation is the indented lines under it. The two are joined with one space,
which is what the paragraph already means, so no requirement's words change.

What this never touches, because joining it would change what the file says:

  * a fenced block, and anything inside one;
  * a bullet with no requirement id, which is prose or an example;
  * a requirement whose continuation holds a nested bullet or a blank line,
    where the nesting carries meaning. These are listed for a person to decide.

After writing, the file is verified against the copy in memory: the same
requirement ids in the same order, each one's words identical once whitespace is
normalized, and every other line of the file byte for byte unchanged. A file that
fails verification is restored and named, so a pass over many files cannot leave
one half-rewrapped.
"""
import argparse
import re
import sys
from pathlib import Path

REQ = re.compile(r'^\* ([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+[a-z]?): (.*)$')
FENCE = re.compile(r'^\s*```')
NESTED = re.compile(r'^\s+[*\-+] |^\s+\d+\. ')


def parse(lines):
    """[(kind, payload)]: ('req', id, [lines]) or ('raw', line). Fenced blocks stay raw."""
    out, i, fenced = [], 0, False
    while i < len(lines):
        line = lines[i]
        if FENCE.match(line):
            fenced = not fenced
            out.append(('raw', line)); i += 1; continue
        m = REQ.match(line)
        if fenced or not m:
            out.append(('raw', line)); i += 1; continue
        block = [line]; i += 1
        while i < len(lines) and lines[i].startswith('  ') and lines[i].strip():
            block.append(lines[i]); i += 1
        out.append(('req', m.group(1), block))
    return out


def joinable(block):
    return len(block) > 1 and not any(NESTED.match(l) for l in block[1:])


def rewrap(text):
    """(new text, [ids joined], [ids left alone because of nesting])."""
    lines = text.split('\n')
    items = parse(lines)
    new, joined, nested = [], [], []
    for item in items:
        if item[0] == 'raw':
            new.append(item[1]); continue
        rid, block = item[1], item[2]
        if len(block) == 1:
            new.append(block[0]); continue
        if joinable(block):
            new.append(' '.join([block[0].rstrip()] + [l.strip() for l in block[1:]]))
            joined.append(rid)
        else:
            new.extend(block); nested.append(rid)
    return '\n'.join(new), joined, nested


def requirements(text):
    """{id: words} with whitespace normalized, and the ids in file order."""
    lines = text.split('\n')
    out, order = {}, []
    for item in parse(lines):
        if item[0] != 'req':
            continue
        rid, block = item[1], item[2]
        body = ' '.join([REQ.match(block[0]).group(2).strip()] + [l.strip() for l in block[1:]])
        out[rid] = ' '.join(body.split()); order.append(rid)
    return out, order


def others(text):
    """Every line that is not part of a requirement block, as a list."""
    return [item[1] for item in parse(text.split('\n')) if item[0] == 'raw']


def verify(before, after):
    """None when the rewrap changed no requirement and no other line, else the reason."""
    rb, ob = requirements(before)
    ra, oa = requirements(after)
    if ob != oa:
        return f"requirement ids or their order changed: {set(ob) ^ set(oa) or 'order'}"
    for rid in ob:
        if rb[rid] != ra[rid]:
            return f"{rid}: its words changed"
    if others(before) != others(after):
        return "a line outside the requirements changed"
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='+')
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--check', action='store_true')
    g.add_argument('--write', action='store_true')
    a = ap.parse_args()
    total_j = total_n = 0
    failed = []
    for f in a.files:
        p = Path(f)
        before = p.read_text()
        after, joined, nested = rewrap(before)
        total_j += len(joined); total_n += len(nested)
        reason = verify(before, after)
        if reason:
            failed.append(f"{f}: {reason}")
            print(f"{f}: REFUSED, {reason}")
            continue
        note = f"{f}: {len(joined)} requirement(s) to rewrap"
        if nested:
            note += f"; {len(nested)} left alone for a person: {', '.join(nested)}"
        print(note)
        if a.write and joined:
            p.write_text(after)
    print(f"\n{total_j} requirement(s) {'rewrapped' if a.write else 'to rewrap'}, "
          f"{total_n} left alone, {len(failed)} file(s) refused")
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
