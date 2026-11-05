#!/usr/bin/env python3
"""Checks for rewrap_requirements.py. Every expectation says what it would catch."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rewrap_requirements as R

fails = []
def expect(name, got, want, catches):
    if got != want:
        fails.append(f"{name}: expected {want!r}, got {got!r}  [catches: {catches}]")

# A wrapped requirement joins into one line with single spaces.
t = "* ABC-A01: one\n  two three\n"
out, j, n = R.rewrap(t)
expect("joins a wrapped requirement", out, "* ABC-A01: one two three\n",
       "a join that drops or doubles a space, or loses the trailing newline")
expect("reports the id it joined", j, ["ABC-A01"], "a silent rewrap no report names")

# A requirement already on one line is untouched.
t = "* ABC-A01: one line only\n"
expect("leaves a one-line requirement alone", R.rewrap(t)[0], t,
       "a rewrap that rewrites lines it did not need to")

# A requirement whose continuation nests a bullet is left alone and reported.
t = "* ABC-A01: a list follows:\n  * first\n  * second\n"
out, j, n = R.rewrap(t)
expect("leaves a nested list alone", out, t, "a join that flattens a nested list into prose")
expect("reports the nested id", n, ["ABC-A01"], "nesting silently skipped with nobody told")

# A fenced block holding something that looks like a requirement stays as it is.
t = "```\n* ABC-A01: in a fence\n  continued\n```\n"
expect("leaves a fenced block alone", R.rewrap(t)[0], t,
       "a command block rewritten into one line, which changes what the reader runs")

# A bullet with no id is prose and is not joined.
t = "* a plain bullet\n  continued here\n"
expect("leaves an unidentified bullet alone", R.rewrap(t)[0], t,
       "explanatory prose joined as though it were a requirement")

# Headings, blank lines and prose between requirements survive untouched.
t = "# Title\n\nSome prose.\n\n* ABC-A01: one\n  two\n\n## Next\n"
expect("keeps everything around a requirement", R.rewrap(t)[0],
       "# Title\n\nSome prose.\n\n* ABC-A01: one two\n\n## Next\n",
       "a rewrap that eats a blank line or a heading")

# Verification catches a changed word, which is the failure that matters most.
before = "* ABC-A01: one\n  two\n"
expect("verify passes on an honest rewrap", R.verify(before, R.rewrap(before)[0]), None,
       "a verifier that refuses a correct rewrap")
expect("verify catches changed words", R.verify(before, "* ABC-A01: one three\n") is None, False,
       "a requirement whose meaning changed during a whitespace pass")
expect("verify catches a lost requirement", R.verify(before, "* ABC-A02: one two\n") is None, False,
       "a requirement id dropped or renumbered during the pass")
expect("verify catches a changed heading", R.verify("# A\n" + before, "# B\n* ABC-A01: one two\n") is None,
       False, "a change outside the requirements riding along in the whitespace commit")

# An id ending in a letter is recognised, as the rules that were inserted later carry one.
expect("reads an id with a trailing letter", R.requirements("* META-M03b: x\n")[1], ["META-M03b"],
       "a requirement whose id ends in a letter left out of the pass and out of the inventory")
expect("joins a requirement whose id ends in a letter", R.rewrap("* ANA-D04c: one\n  two\n")[0],
       "* ANA-D04c: one two\n", "the same requirement left wrapped with nobody told")

# An id with two groups, as every real prefix has, is recognised.
expect("reads a two-part id", R.requirements("* COM-L06: x\n")[1], ["COM-L06"],
       "a real id the parser does not see, leaving the requirement unrewrapped")

print(f"{len(fails)} expectation(s) failed")
for f in fails:
    print("  " + f)
sys.exit(1 if fails else 0)
