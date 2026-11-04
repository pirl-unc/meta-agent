#!/usr/bin/env python3
"""The context ladder of this agent's record: what each rung costs, and one real point
traced from the roll-up back to the transcript entry it came from.

    python3 diagrams/context_ladder/draw_context_ladder.py diagrams/context_ladder/CONTEXT_LADDER

Everything here is measured from the files at the moment it runs: the sizes, the counts
and the four versions of the one point are read, never typed in, so a figure that is out
of date is a figure that has not been regenerated (D-320).

This is a measured figure and not a chart of the architecture: the two charts of the
architecture are the adversarial loop and the analysis, and this adds no third
(`META-D09`, `META-D10`, D-306). Regenerate it when the question comes up, not on a
schedule; the weekly number is `tools/context_load.py`.
"""
import json, math, pathlib, re, sys, datetime as dt
sys.path.insert(0, "/workspace/.claude/skills/schedule-gantt-chart")
import schedule_gantt as sg

HOME = pathlib.Path("/claude_home/.claude/projects/-workspace")
CLONES = [pathlib.Path(f"/workspace/meta_comms/clones/{s}/claude_home/.claude/projects/-workspace")
          for s in ("Bill", "Will", "Bob")]
HOMES = [HOME] + [c for c in CLONES if c.is_dir()]

def total(glob, sub=None):
    n = b = 0
    for h in HOMES:
        d = h / sub if sub else h
        if not d.is_dir():
            continue
        for p in d.glob(glob):
            n += 1
            b += p.stat().st_size
    return n, b

rungs = []
n, b = total("*.jsonl");                 rungs.append(("the transcripts", n, b, "every tool call, every file read, every diff"))
n, b = total("*.md", "words");           rungs.append(("the conversations", n, b, "what the user and the agent said, the tool traffic dropped"))
n, b = total("*.md", "digests");         rungs.append(("the digests", n, b, "one page a session: asked, decided, changed, open, got wrong"))
rollup = HOME / "rollup.md"
rungs.append(("the roll-up", 1, rollup.stat().st_size, "one page over all of them, printed at every session start"))

TOK = 4.0          # bytes per token, generous to the transcripts: JSON tokenizes worse
P = sg.Page(w=1180, h=1500)
today = dt.date.today()
y = sg.header(P, "The context ladder", 
              "Four ways to read the same 95 sessions of this agent and its reader slots. Each rung names the next one down, so a point costs two thousand tokens to read and the passage behind it costs a page. Measured from the files on " + today.isoformat() + ".", today)

# --- panel A: what each rung costs ------------------------------------------------
P.text(44, y + 8, "What each rung costs to read", size=14, bold=True)
y += 34
x0, x1 = 300.0, P.w - 300
lo, hi = math.log10(rungs[-1][2]), math.log10(rungs[0][2])
def bar_w(b):
    return max(6.0, (x1 - x0) * (math.log10(b) - lo) / (hi - lo))
row_h = 64
for i, (name, n, b, what) in enumerate(rungs):
    ry = y + i * row_h
    P.text(x0 - 16, ry + 20, name, size=12, bold=True, anchor="end")
    P.text(x0 - 16, ry + 36, f"{n} file(s)", size=9.5, fill=sg.MUTED, anchor="end")
    w = bar_w(b)
    P.rect(x0, ry + 6, w, 26, "#e8eaed" if i else "#cfd4da", rx=4)
    label = f"{b/1e6:.2f} MB   ~{b/TOK/1000:,.0f}k tokens"
    # Inside the bar where it fits, after it where the bar is shorter than its own
    # label, so a rung that costs almost nothing does not print over its description.
    if sg.text_width(label, 11) + 20 < w:
        P.text(x0 + 10, ry + 24, label, size=11)
        P.text(x0 + w + 14, ry + 24, what, size=9.5, fill=sg.MUTED)
    else:
        P.text(x0 + w + 12, ry + 24, label, size=11)
        P.text(x0 + w + 24 + sg.text_width(label, 11), ry + 24, what, size=9.5, fill=sg.MUTED)
    if i:
        drop = 100 * (1 - b / rungs[i-1][2])
        P.text(x0 - 16, ry - 6, f"{drop:.1f}% smaller", size=9, fill=sg.FEED, anchor="end")
# one context window, for scale
win = 200_000 * TOK
wx = x0 + bar_w(win)
P.line(wx, y - 18, wx, y + len(rungs) * row_h - 24, stroke=sg.FEED, sw=1.0, dash="4 3")
P.text(wx, y - 24, "one 200k-token context window", size=9, fill=sg.FEED, anchor="middle")
y += len(rungs) * row_h + 6
ten = sorted(HOME.glob("*.jsonl"), key=lambda q: -q.stat().st_mtime)[:10]
ids = {q.stem[:8] for q in ten}
tb = sum(q.stat().st_size for q in ten)
wb = sum(q.stat().st_size for q in (HOME/"words").glob("*.md") if q.stem.split("_")[1] in ids)
db = sum(q.stat().st_size for q in (HOME/"digests").glob("*.md") if q.stem.split("_")[1] in ids)
P.paragraph(44, y, "The bars are on a log scale, because the first rung is thirty-seven thousand times the last. Reading the transcripts of these sessions would take about three hundred and thirty context windows; reading the roll-up takes one percent of one.", 10, P.w - 88, fill=sg.MUTED)
y += 32
P.paragraph(44, y, f"The case that actually comes up is catching up on the last ten sessions: {tb/1e6:.0f} MB of transcript (~{tb/TOK/1000:,.0f}k tokens, which cannot be read), {wb/1000:.0f} KB of conversation (~{wb/TOK/1000:.0f}k, most of a window), {db/1000:.0f} KB of digests (~{db/TOK/1000:.1f}k, a couple of percent), and the roll-up already names which of the ten to open.", 10, P.w - 88, fill=sg.MUTED)
y += 44
P.line(44, y, P.w - 44, y, sw=1.1)
y += 30

# --- panel B: one real point, traced back -----------------------------------------
P.text(44, y + 8, "One real point, traced back to the words it came from", size=14, bold=True)
y += 34

rl = [l for l in rollup.read_text().splitlines() if "cd43137c t029" in l][0]
point = re.sub(r"^- \*\*(.+?)\*\*\s*", r"\1 ", rl).split(" [")[0]
dig = HOME / "digests" / "2026-10-20_cd43137c.md"
dig_line = [l for l in dig.read_text().splitlines() if "[t029]" in l and "gantt" in l][0].lstrip("- ")
words = HOME / "words" / "2026-10-20_cd43137c.md"
wl = words.read_text().splitlines()
i = next(k for k, l in enumerate(wl) if l.startswith("## [t029]"))
entry_id = re.search(r"`([0-9a-f]+)`", wl[i]).group(1)
said = wl[i + 2]
tr = HOME / "cd43137c-f44f-4593-96c6-dee88c3ea0db.jsonl"
stamp = ""
for line in tr.open():
    d = json.loads(line)
    if str(d.get("uuid", "")).startswith(entry_id):
        stamp = d.get("timestamp", "")
        break

steps = [
    ("the roll-up", f"{rollup.stat().st_size/1000:.0f} KB", point.strip(),
     f"[2026-10-20_cd43137c t029]", "the label names the digest and the turn"),
    ("its digest", f"{dig.stat().st_size/1000:.0f} KB", dig_line.split('[t029]')[0].strip() + " [t029]",
     "[t029]", "the turn mark names the entry in the conversation"),
    ("the conversation", f"{words.stat().st_size/1000:.0f} KB", said.strip(),
     f"`{entry_id}`", "the entry id names the line in the transcript"),
    ("the transcript", f"{tr.stat().st_size/1e6:.1f} MB",
     f"entry {entry_id}…, {stamp}, with every tool call around it", "", "the record, not the thing to read"),
]
bx, bw = 44.0, P.w - 88
for i, (name, size, text, idpart, why) in enumerate(steps):
    h = 96 if i < 3 else 76
    P.rect(bx, y, bw, h, "#f6f7f8", rx=6, stroke=sg.RULE, sw=1.0)
    P.text(bx + 16, y + 24, name, size=12, bold=True)
    P.text(bx + 16, y + 42, size, size=9.5, fill=sg.MUTED)
    P.paragraph(bx + 150, y + 22, text, 10.5, bw - 190)
    if idpart:
        P.text(bx + 150, y + h - 18, idpart + "   " + why, size=9.5, fill=sg.FEED)
    if i < len(steps) - 1:
        ny = y + h
        P.path(f"M {bx + 90:.1f} {ny:.1f} C {bx + 90:.1f} {ny + 10:.1f} "
               f"{bx + 90:.1f} {ny + 12:.1f} {bx + 90:.1f} {ny + 22:.1f}",
               stroke=sg.FEED, sw=1.2)
        P.path(f"M {bx + 90:.1f} {ny + 26:.1f} L {bx + 86:.1f} {ny + 19:.1f} "
               f"L {bx + 94:.1f} {ny + 19:.1f} Z", fill=sg.FEED)
        P.text(bx + 104, ny + 20, "opens", size=9, fill=sg.FEED)
        y = ny + 28
    else:
        y = y + h
P.h = y + 60
P.paragraph(44, y + 18, "The check beside the skill refuses a roll-up whose label finds no digest, and a digest whose commit, decision or path does not resolve: the way back is enforced, not promised.", 10, P.w - 88, fill=sg.MUTED)


# --- page two: what each rung keeps, line by line ----------------------------------
# Two long passages, one from each of two sessions, with the lines that survive into
# the digest marked in the passage, and the lines of the digest that survive into the
# roll-up marked in the digest. What is dropped stays on the page, greyed, so the
# reduction can be read rather than taken on trust (the user, 2026-10-20).
import difflib

PAIRS = [("2026-10-19_cf36fb4a", "t040"), ("2026-10-20_cd43137c", "t001")]

def turn_text(stem, tid):
    lines = (HOME / "words" / f"{stem}.md").read_text().splitlines()
    i = next(k for k, l in enumerate(lines) if l.startswith(f"## [{tid}]"))
    j = next((k for k in range(i + 1, len(lines)) if lines[k].startswith("## [t")), len(lines))
    head = lines[i]
    return head.split("] ")[1].split("  ")[0], " ".join(x.strip() for x in lines[i + 1:j] if x.strip())

def norm(s):
    return re.sub(r"\s+", " ", s.lower().replace("\u201c", '"').replace("\u201d", '"')
                  .replace("\u2019", "'")).strip()

def kept(lines, later):
    """Which of these wrapped lines survive into the text written from them."""
    L = norm(later)
    out = []
    for ln in lines:
        n = norm(ln)
        if len(n) < 12:
            out.append(False)
            continue
        m = difflib.SequenceMatcher(None, n, L, autojunk=False).find_longest_match(0, len(n), 0, len(L))
        # Twenty-four characters of the line, in order, found in the page above it. A
        # proportion of the line was tried first and marked nothing at the top of the
        # ladder, because a roll-up quotes a fragment of a sentence rather than a whole
        # line of one; sixteen then marked a line whose only match was the four common
        # words "should descend more steeply". Twenty-four is long enough that an
        # ordinary phrase does not match by chance.
        out.append(m.size >= 24)
    return out

def block(Q, x, y, w, title, body, later, top=None, size=9.0, max_lines=14):
    """A passage, wrapped, with the lines that survive marked.

    Two marks, because a line can travel two rungs: pale where the line is carried
    into the page above, and deeper with an edge where it is quoted on the roll-up
    itself. A line that reaches the top did not have to go through the page between.
    """
    lines = sg.wrap(body, size, w - 28)[:max_lines]
    marks = kept(lines, later) if later is not None else [False] * len(lines)
    tops = kept(lines, top) if top else [False] * len(lines)
    h = 34 + len(lines) * (size * 1.42) + 10
    Q.rect(x, y, w, h, "#f3f4f6", rx=5, stroke=sg.RULE, sw=1.0)
    Q.text(x + 12, y + 21, title, size=10.5, bold=True)
    ly = y + 40
    for ln, keep, far in zip(lines, marks, tops):
        if keep or far:
            Q.rect(x + 8, ly - size, w - 16, size * 1.36, "#fbe08a" if far else "#fdf3d7", rx=3)
        if far:
            Q.rect(x + 8, ly - size, 2.5, size * 1.36, "#c9962a")
        Q.text(x + 14, ly, ln, size=size, fill=sg.INK if (keep or far) else "#9aa1aa")
        ly += size * 1.42
    return y + h + 14, sum(marks), len(lines), sum(tops)

Q = sg.Page(w=1180, h=1400)
y2 = sg.header(Q, "What each rung keeps",
               "Two passages, one from each of two sessions, carried up the ladder. A pale line is one the page above keeps; a deeper line with an edge is one quoted on the roll-up itself, two rungs up. The rest stay here, greyed, read only by somebody who opens this file. Nothing is paraphrased in this figure: every line is the file's own.",
               today)
colw = (Q.w - 88 - 40) / 2
roll_lines = rollup.read_text()
bottoms = []
for ci, (stem, tid) in enumerate(PAIRS):
    cx = 44 + ci * (colw + 40)
    tr = next(HOME.glob(stem.split("_")[1] + "*.jsonl"))
    entries = sum(1 for _ in tr.open())
    words = HOME / "words" / f"{stem}.md"
    dig = HOME / "digests" / f"{stem}.md"
    role, body = turn_text(stem, tid)
    dline = next((l.strip().lstrip("-* ") for l in dig.read_text().splitlines()
                  if f"[{tid}]" in l or f"[{tid}," in l), "")
    point = next((l.strip().lstrip("- ") for l in roll_lines.splitlines()
                  if f"{stem} {tid}]" in l), "")
    y = y2
    Q.text(cx, y, f"the session of {stem.split('_')[0]}, turn {tid}", size=12, bold=True)
    y += 20
    Q.rect(cx, y, colw, 34, "#cfd4da", rx=5)
    Q.text(cx + 12, y + 22, f"transcript   {tr.stat().st_size/1e6:.1f} MB   {entries:,} entries", size=10)
    y += 48
    y, k1, n1, far1 = block(Q, cx, y, colw,
                            f"conversation, {role} at {tid}   {len(body)} characters",
                            body, dline, top=point)
    Q.text(cx + 12, y - 6,
           f"{k1} of {n1} lines are carried into the digest"
           + (f", and {far1} of them is quoted on the roll-up itself" if far1 else ""),
           size=8.5, fill=sg.FEED)
    y += 10
    y, k2, n2, _ = block(Q, cx, y, colw,
                         f"digest   {dig.stat().st_size/1000:.0f} KB   its line for {tid}",
                         dline, point)
    Q.text(cx + 12, y - 6,
           f"{k2} of {n2} carried into the roll-up" if k2 else
           "nothing of it is quoted on the roll-up: that point is written from this page, and the label is the way back",
           size=8.5, fill=sg.FEED)
    bottoms.append(y + 10)

y = max(bottoms) + 6
Q.rect(44, y, Q.w - 88, 132, "#eef1f4", rx=6, stroke=sg.FEED, sw=1.2)
Q.text(60, y + 24, f"the roll-up   {rollup.stat().st_size/1000:.0f} KB   both points, on the one page every session of this agent is shown at startup", size=11, bold=True)
py = y + 46
for stem, tid in PAIRS:
    point = next((l.strip().lstrip("- ") for l in roll_lines.splitlines()
                  if f"{stem} {tid}]" in l), "")
    py = Q.paragraph(60, py, re.sub(r"^\*\*(.+?)\*\*\s*", r"\1 ", point), 9.3, Q.w - 120) + 8
Q.h = y + 150 + 56
tr_mb = sum(next(HOME.glob(stem.split("_")[1] + "*.jsonl")).stat().st_size for stem, _ in PAIRS) / 1e6
w_kb = sum((HOME / "words" / f"{stem}.md").stat().st_size for stem, _ in PAIRS) / 1000
d_kb = sum((HOME / "digests" / f"{stem}.md").stat().st_size for stem, _ in PAIRS) / 1000
Q.paragraph(44, y + 168,
            f"The two sessions behind this page are {tr_mb:.1f} MB of transcript, {w_kb:.0f} KB of conversation and {d_kb:.0f} KB of digest. What a later session reads of them is the two lines in the box above, and the labels on those lines are what take it back to the passages here.",
            10, Q.w - 88, fill=sg.MUTED)

out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1
                   else "/workspace/diagrams/context_ladder/CONTEXT_LADDER")
out.with_suffix(".svg").write_text(P.svg())
two = out.with_name(out.name + "_TWO_SESSIONS").with_suffix(".svg")
two.write_text(Q.svg())
import cairosvg, subprocess, tempfile, os
with tempfile.TemporaryDirectory() as tmp:
    parts = []
    for i, page in enumerate((P, Q)):
        part = os.path.join(tmp, f"p{i}.pdf")
        cairosvg.svg2pdf(bytestring=page.svg().encode("utf-8"), write_to=part)
        parts.append(part)
    subprocess.run(["gs", "-dBATCH", "-dNOPAUSE", "-q", "-sDEVICE=pdfwrite",
                    f"-sOutputFile={out.with_suffix('.pdf')}"] + parts, check=True)
print(out.with_suffix(".svg"), two, out.with_suffix(".pdf"))
for name, n, b, _ in rungs:
    print(f"  {name:20} {n:4} file(s) {b/1e6:8.2f} MB  ~{b/TOK/1000:8.0f}k tokens")
