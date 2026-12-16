#!/usr/bin/env python3
"""Self-test for check_identifiers.py.

The cases that matter are real sentences. The ones that must be caught come from
a report the reader could not read: "Where the five RAF-U11 changes stand", and
"they, and requirements 7, 8, 10 and 11, still stop a complete run". The ones
that must pass come from text the reader did read without complaint, where the
words carry the meaning and the id only follows them.

A checker that flagged every id would be turned off within a day, so the
exemptions are pinned as hard as the findings: a path, a command, a table
column, a fenced block, a quoted line, a zero-padded step name, and an id in
parentheses after the words.

    python3 /skills/core/communication-style/test_check_identifiers.py
"""
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_identifiers as ci

TOOL = pathlib.Path(__file__).resolve().parent / "check_identifiers.py"
FAILED = []


def expect(ok, what):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILED.append(what)


def caught(text, what):
    expect(bool(ci.check(text)), what)


def passed(text, what):
    found = ci.check(text)
    expect(not found, what + (f"  [flagged {found[0][2]!r}]" if found else ""))


def main():
    print("text a reader cannot resolve")
    caught("## Where the five RAF-U11 changes stand",
           "an id as the subject of a heading")
    caught("They, and requirements 7, 8, 10 and 11, still stop a complete run.",
           "positions in a list of requirements")
    caught("3 and 5 are reported, not improvised.",
           "positions with the noun left somewhere else")
    caught("The `DLA-` protection (requirement 1) made in the clone.",
           "a position inside parentheses is still a position")
    caught("condition 3 fails because launching a run is the user's.",
           "a numbered condition")
    caught("The launcher specification already exists (Decision 7).",
           "a numbered decision")
    caught("D-167 says the change was named.", "a decision id as the subject")
    caught("C049 stayed WARN after the declaration changed.", "a claim id alone")
    caught("F12 shows F12c's title.", "figure ids alone")
    caught("`RAF-U11` changes 3 and 5 are not made.", "backticks do not excuse an id")
    caught("RAF-U11 (the canine changes) is the item.",
           "the words come first, not after")

    print("\ntext that must pass")
    passed("The pMHC scoring filter keeps the allele column (`RAF-U11`).",
           "the thing in words, the id in parentheses")
    passed("The provenance launcher was withdrawn (D-153, D-154).",
           "two ids in one parenthesis")
    passed("Five changes were asked for and one was made.",
           "a count in words is not a position")
    passed("Any edit to `scripts/08_structure.R` makes step 08 stale.",
           "a zero-padded step is a script's name")
    passed("Run `python3 tools/pins.py --project A08` to list the pins.",
           "an id inside a command")
    passed("The figure is written to `figures/F12c_contrast.png`.",
           "an id inside a path")
    passed("| C049 | WARN | the declaration changed |",
           "a table row of ids is the content itself")
    passed("> ## Where the five RAF-U11 changes stand",
           "a quoted line is someone else's text")
    passed("```\nRAF-U11: canine changes\n```",
           "a fenced block is the content itself")
    passed("Step 3: install the reference bundle.",
           "a label whose content follows it")
    passed("The DH82-L11 allele test ran nothing.",
           "a sample name is not an id with a number")
    passed("Job system 0.2.21 is committed and not released.",
           "a version is not an id")
    passed("The clone and workspace test suites pass (8 and 158 checks).",
           "counts in parentheses")
    passed("Meta " + "=" * 64, "the agent's own separator line")
    passed("The pMHC filter now keeps DLA-88 and DLA-12 rows.",
           "an allele name is vocabulary, not a locator")
    passed("LINE-1 anchors are counted in the reference bundle.",
           "a transposon family is not an id")
    passed("IL-2 and IFN-1 levels are reported per animal.",
           "a cytokine name is not an id")
    passed("The manifest records a SHA-256 digest of every input, in UTF-8.",
           "an algorithm and an encoding are named, not located")

    print("\nthings called a tree")
    caught("The four projects live in the tree.", "a folder layout called a tree")
    caught("Every agent of this tree reads its own rule file.", "the same, nearer")
    passed("The four projects live in `agent_work/analyses.`",
           "the folder named by its path")
    passed("A project with one folder per agent keeps the lock in `meta_data/.`",
           "the layout named by what it is")
    passed("The Git working tree is clean and the directory tree under output/ holds them.",
           "Git's own tree and a named directory tree")
    passed("The lineage tree of clonotype 14 roots on the naive sample.",
           "a tree in the science, with its subject")

    print("\nformulaic phrases")
    caught("At its core, the layout keeps one folder per agent.",
           "a phrase that announces significance")
    caught("It is worth noting that three steps failed.", "scaffolding")
    caught("Here's the thing: the lock moved before the run.", "more scaffolding")
    caught("This underscores the importance of the audit round.",
           "significance announced instead of measured")
    caught("The release was a testament to the design.", "praise in place of a result")
    caught("The chain now runs seamlessly.", "an inflated word for what happened")
    caught("We delve into the per-clone counts.", "an inflated verb")
    caught("In this rapidly evolving landscape, the tools change.",
           "a phrase that could open any document on any subject")
    caught("A pivotal trial of the construct.", "significance asserted, not shown")
    passed("The chain runs with no manual step.",
           "what happened, in place of the word it replaces")
    passed("> At its core, the design is sound.",
           "the same phrase in a quotation of someone else")
    passed("The report said `at its core` and gave no number.",
           "the phrase named as the thing being discussed")
    passed("| a testament to | praise in place of a result |",
           "a table row listing the phrase")
    passed("```\nAt its core, the run is fine.\n```",
           "the phrase inside a fenced block")
    passed("Three steps failed and the chain stopped.",
           "a sentence that says what happened")

    print("\ncode the reader is asked to run")
    caught("Please run `python3 /workspace/tools/pins.py` on the host.",
           "a command to run, scattered in a sentence")
    caught("The fix is in `tools/inbox.py`; you should run "
           "`python3 tools/test_style_hook.py` after.",
           "a command to run, with its path in another clause")
    passed("**On a login node:** run this.\n\n```bash\npython3 /proj/agents/meta/tools/pins.py\n```\n",
           "the same command in a block to paste")
    caught("**On a login node:** run the request:\n\n```bash\n"
           "python3 /managed/agent_resources/jobs/tools/session.py binder-pm\n```\n",
           "a mount only the session has, in a block the reader pastes")
    passed("**On a login node:** run the request:\n\n```bash\n"
           "J=/proj/agents/meta/agent_def/shared_resources/jobs\n"
           "python3 $J/tools/session.py binder-pm\n```\n",
           "the same request written by its host path")
    passed("**In an agent session:** run the check on the draft:\n\n```bash\n"
           "python3 /skills/core/communication-style/check_identifiers.py d.md\n```\n",
           "the agent's own mount in a block typed into an agent session")
    passed("I ran `python3 tools/pins.py` and every project resolved.",
           "a command this session ran itself")

    print("\nlines wider than the terminal")
    wide = ("srun --pty -p interact -t 8:00:00 --job-name=Brudno_Analyst "
            "--cpus-per-task=2 --mem=16g bash")
    caught("**In an interactive session:** start the allocation:\n\n```bash\n" + wide + "\n```\n",
           "a command line of %d columns" % len(wide))
    caught("**In an interactive session:** start the allocation:\n\n```bash\n"
           "srun --pty -p interact -t 8:00:00 --job-name=Brudno_Analyst \\\n"
           "    --cpus-per-task=2 --mem=16g bash\n```\n",
           "the same command broken with a continuation, which a paste does not survive")
    passed("**In an interactive session:** start the allocation:\n\n```bash\n"
           "J=Brudno_Analyst\n"
           "srun --pty -p interact -t 8:00:00 --job-name=$J -c 2 --mem=16g bash\n```\n",
           "the same command shortened with a variable and a short flag")
    _doc = ci.check("**On a login node:** run the release:\n\n```bash\n"
                    "apptainer exec --bind /jobs --bind /res image.sif \\\n"
                    "    bash release.sh --jobs /jobs\n```\n", message=False)
    expect(not [f for f in _doc if f[1].startswith("a continuation")],
           "a continuation in a document, where the block may be a script the reader saves, passes")
    passed("Read the plan:\n\n```bash\ncat /proj/bgvincentlab/users/dbortone/"
           "agent_work/analyses/Brudno_InVivoCART_2026/analysis/docs/ANALYSIS.md\n```\n",
           "a line one unbreakable path fills")
    passed("```bash\n# This comment runs past eighty columns on purpose, and a "
           "backslash at its end would swallow the line below it.\nls\n```\n",
           "a long comment inside a block")
    passed("```bash\ncat > /tmp/note.md <<'EOF'\nThis line of the file is long "
           "on purpose, and a continuation here would write the backslash into "
           "the file itself.\nEOF\n```\n",
           "a long line inside a heredoc")
    passed("```yaml\nbinds: [the project read-only, the agent's own folder "
           "read-write, its rules read-only above it, the pinned contract]\n```\n",
           "a long line in a block that is not a shell")

    print("\nwhere the block sits in the message")
    block = "```bash\nbash release\n```\n"
    caught("**As a batch job:** run the release:\n\n" + block + "\nThe build takes two jobs.\n"
           "It writes both images.\nThe log ends in Done.\n"
           "Then the lock is repinned.\n",
           "a block to run with four lines of message after it")
    passed("**As a batch job:** run the release, which tags and builds:\n\n" + block,
           "the block as the last thing in the message")
    passed("**As a batch job:** run the release, which tags and builds:\n\n" + block
           + "\nIt prints Done when it worked.\n",
           "one closing line after the block")
    passed("**As a batch job:** run the release first:\n\n" + block
           + "\n**In an interactive session:** then, once both logs end in Done, "
           "run the session:\n\n"
           "```bash\nbash shared_resources/analysis/run.sh Brudno_InVivoCART_2026\n```\n",
           "a recipe whose last block is last")
    passed("Usage, from any directory:\n\n" + block
           + "\nIt reads the lock, the registry and every image file.\n"
           "The versions it finds are listed in the order they were cut.\n"
           "A version nothing pins is named at the end.\n",
           "a block shown as an illustration, with the document going on")

    print("\na title that says nothing about its subject")
    def title_caught(line, what):
        found = [f for f in ci.check(line) if "title" in f[1]]
        expect(bool(found), what)

    def title_passed(line, what):
        found = [f for f in ci.check(line) if "title" in f[1]]
        expect(not found, what + (f"  [flagged {found[0][1]!r}]" if found else ""))

    title_caught("* **Why you are right.** The table restated the layout.\n",
                 "a title opening with why")
    title_caught("* **What I did.** I moved the file.\n",
                 "a title that announces that something was done")
    title_caught("* **A side effect worth having.** Nothing parses YAML now.\n",
                 "a title that calls its subject a side effect")
    title_caught("* **Next steps.** Run the round again.\n",
                 "a title that is a heading from a template")
    title_caught("* **The audit sweep.** Two projects were never evaluated.\n",
                 "a title of three words, which cannot carry a finding")
    title_caught("* **The reader knowledge source document.** It is still blank.\n",
                 "a longer title that is still only a noun phrase")
    title_passed("* **Two projects have never been audited.** Neither has a manager.\n",
                 "a title that states what is true of its subject")
    title_passed("* **The registry is out, and the layout replaces it.** One sentence.\n",
                 "a title with its finding and the reason")
    title_passed("* **Nothing in a round parses YAML any more.** No package is needed.\n",
                 "a title that starts with nothing and still says something")
    title_passed("**On a login node:** to read the command before running it.\n",
                 "the bold words that say where a block runs are not a title")
    title_passed("## Where the five changes stand\n\nA heading is not a bullet.\n",
                 "a heading is not checked as a title")
    title_passed("* **The fix I would make is a check, not a promise.** It runs on the "
                 "draft.\n",
                 "a title opening with the words of a label and going on to say something")
    title_passed("* **What I have already done is weaker, and I say so.** It is a memory "
                 "file.\n",
                 "a title that opens with what I and carries its finding")

    print("\na title the reader cannot read on its own")
    title_caught("* **The fault was mine rather than the rules'.** One clause.\n",
                 "a title whose subject is a thing named by its kind")
    title_caught("* **The writing skill now carries the rule, so agents follow.** x.\n",
                 "a thing named by its kind in the object of the title")
    title_caught("* **What I cannot do from here is deliver it.** One clause.\n",
                 "a pronoun with nothing in the title to stand for")
    title_caught("* **It now reports the runaway bullets.** One clause.\n",
                 "a title that opens with a pronoun")
    title_passed("* **The registry is out, and the layout replaces it.** One sentence.\n",
                 "a pronoun whose antecedent is in the title")
    title_passed("* **The job system runs again after two commands.** One clause.\n",
                 "a class word modifying the noun that names the thing")
    title_passed("* **The spelling sweep reaches the SITC and CDR3 projects.** x.\n",
                 "a kind word naming which ones right after it")

    print("\na top-level bullet that keeps what the reader may skip on its own line")
    def runs_on_caught(line, what):
        found = [f for f in ci.check(line, message=True) if "runs on" in f[1]]
        expect(bool(found), what)

    def runs_on_passed(line, what):
        found = [f for f in ci.check(line, message=True) if "runs on" in f[1]]
        expect(not found, what)

    runs_on_caught("* **The job system runs again.** " + "word " * 40 + "\n",
                   "a bullet with forty words of evidence after its title")
    runs_on_passed("* **The job system runs again.** Its first pass was at 12:46 pm.\n",
                   "a bullet whose title is followed by one clause")
    runs_on_passed("* **The job system runs again.**\n  * Its first pass was at 12:46 pm, "
                   + "and " + "word " * 30 + "\n",
                   "the same evidence nested beneath the title")
    runs_on_passed("**On a login node:** " + "word " * 40 + "\n",
                   "the line that says what a block does is not a bullet")

    print("\nnames that cannot tell one thing from another")
    def names(rows):
        return ci.check_names(rows)

    def named_badly(rows, what):
        expect(bool(names(rows)), what)

    def named_well(rows, what):
        found = names(rows)
        expect(not found, what + (f"  [flagged {found[0][3]!r}]" if found else ""))

    named_badly([("blocker", "B7", "the fix")],
                "a blocker called the fix")
    named_badly([("question", "Q8", "the requirement")],
                "a question called the requirement")
    named_badly([("task", "T1", "a small update")],
                "a name of class words and empty words only")
    named_badly([("artifact", "A001", "Reference manifest"),
                 ("artifact", "A002", "Reference manifest: genome and annotation")],
                "one name inside another of the same kind")
    named_badly([("figure", "F01", "contrast figure"),
                 ("figure", "F02", "the contrast figure")],
                "two things of one kind under one name")
    named_well([("blocker", "B7", "the pMHC filter drops every canine allele")],
               "a name that says what the thing is about")
    named_well([("artifact", "A001", "Reference manifest"),
                ("figure", "F01", "Reference manifest")],
               "two kinds may share a name, because the kind separates them")
    named_well([("claim", "C049", "")], "a thing with no stored name is another rule's")
    named_well([("step", "s1", "Figure audit: every figure"),
                ("step", "s2", "Rationale audit: every artifact and figure")],
               "two names of class words that differ by which class word")
    named_well([("blocker", "B11", "Third proteome"),
                ("blocker", "B25", "CanFam3.1 proteome")],
               "two names that share their class word and differ in the rest")
    named_well([("step", "a", "Rationale Audit"),
                ("step", "b", "Rationale Audit, on the copy")],
               "a name plus a clause after a comma names the other instance")
    named_badly([("artifact", "A001", "Reference manifest"),
                 ("artifact", "A002", "Reference manifest: genome and annotation")],
                "a name elaborated after a colon is still ambiguous")
    named_badly([("figure", "F08", "Uncorrected UMAP of all cells"),
                 ("figure", "F36", "Uncorrected UMAP of all cells by arm and by UMIs")],
                "a name that reads as the start of another")
    rows = ci.read_name_rows("blocker\tB7\tthe fix\n# a comment\n\nQ8\tthe answer\n")
    expect(len(rows) == 2 and rows[1][0] == "", "rows read with and without a kind")

    print("\nthe command")
    r = subprocess.run([sys.executable, str(TOOL), "-"], input="D-167 says so.",
                       capture_output=True, text=True)
    expect(r.returncode == 1, "exit status 1 when something is found")
    expect("line 1" in r.stdout, "the line number is printed")
    r = subprocess.run([sys.executable, str(TOOL), "-"],
                       input="The decision on the lock (D-167) says so.",
                       capture_output=True, text=True)
    expect(r.returncode == 0, "exit status 0 when nothing is found")
    expect(r.stdout.strip() == "", "nothing printed when nothing is found")
    r = subprocess.run([sys.executable, str(TOOL), "-", "--quiet"],
                       input="D-167 and C049 and F12.", capture_output=True, text=True)
    expect(r.stdout.strip() == "3", "--quiet prints the count")
    r = subprocess.run([sys.executable, str(TOOL), "-", "--names"],
                       input="blocker\tB7\tthe fix\n", capture_output=True, text=True)
    expect(r.returncode == 1 and "the fix" in r.stdout,
           "--names reads rows and reports the name")

    if FAILED:
        print(f"\n{len(FAILED)} failed")
        return 1
    print("\nall passed")
    return 0



# The shape the reader asked for when taking one item out of a numbered list:
# the number is a label and the thing is named right beside it (`COM-O08`). A
# check written against "requirement 7" must not refuse it (2026-10-17).
expect(not ci.check("- **Item 1: how the counterpart is derived.** Two ways forward.\n"),
       "an item label with its name beside it passes")
expect(not ci.check("## Item 2: the job system release\n"),
       "and so does one as a heading")
expect(ci.check("- The fix for requirement 7 is in.\n"),
       "while a bare position in a list is still refused")
expect(ci.check("- Item 3 is the one that matters.\n"),
       "and so is an item number with no name after it")

# Every time the reader is given is US Eastern with am/pm (`COM-T01`), and a
# timestamp quoted as a record writes it keeps that record's form (`COM-T03`).
def _times(text):
    return [f for f in ci.check(text) if f[1] == "a time the reader has to convert"]

expect(_times("the chain started at 14:15 UTC\n"),
       "a clock time in UTC is refused")
expect(_times("the session ended 2026-10-20T21:44:35+0000\n"),
       "and so is a bare timestamp in a sentence")
expect(_times("the round is due by 16:30\n"),
       "and so is a 24-hour time with no am or pm")
expect(not _times("the chain started at 10:15 am Eastern\n"),
       "an Eastern time with am passes")
expect(not _times("it ran at 9:59 and 10:00 am Eastern today\n"),
       "and so does a pair of times sharing one am and the zone")
expect(not _times("its log line `2026-10-20T21:44:35+0000 trust loop ended` is the record\n"),
       "a timestamp quoted in inline code is the record's own form, not a time given to the reader")
expect(not _times("the job ended 2026-10-20T21:44:35+0000, which is 5:44 pm Eastern\n"),
       "and a quoted stamp with the Eastern time beside it passes")
expect(not _times("about 2 hours 45 minutes of wall clock, 03:51:35 elapsed in its record\n"),
       "a duration is not a time of day")

# Where a block runs is written in fixed words, in bold, on the line above it
# (`COM-C13`, `COM-C14`). The reader said the place reads as random: a command
# that computes belongs in an interactive session, and one that waits in a queue
# on a login node, and neither can be told from the command alone.
def _place(text):
    return [f for f in ci.check(text) if f[1] == "a block to run with no place named"]

RUN = "```bash\npython3 tools/system_state.py\n```\n"

expect(_place("Run this to rebuild the generated state:\n\n" + RUN),
       "a block handed over with no place named is refused")
expect(_place("Run this on a login node to rebuild the state:\n\n" + RUN),
       "and so is the place written in prose instead of in bold")
expect(not _place("**On a login node:** run this to rebuild the state.\n\n" + RUN),
       "a login node in bold above the block passes")
expect(not _place("**In an interactive session:** run this, which prints each path.\n\n" + RUN),
       "and so does an interactive session")
expect(not _place("**As a batch job:** submit this; it prints the job id.\n\n" + RUN),
       "and so does a batch job")
expect(not _place("**In the Dotti analysis agent's session:** run this.\n\n" + RUN),
       "and so does a named agent's session")
expect(not _place("**On your Mac:** run this, which builds the image locally.\n\n" + RUN),
       "and so does a place off the cluster")
expect(not _place("The generator reads the repositories it is given.\n\n" + RUN),
       "a block nothing hands over is an illustration and is not held to a place")
expect(_place("**On a login node:** run this.\n\n" + RUN + "\nThen run this:\n\n" + RUN),
       "a second block in another place needs its own label")
expect(not _place("**On a login node:** run this, which prints each path it writes.\n\n\n" + RUN),
       "a blank line between the label and the block is still the label above it")


# An allocation the reader has to hold, for work that could be submitted
# (`COM-C21`). Their interactive CPUs are a small fixed pool, shared with every
# agent session they are running, so work handed over as `srun` takes one of
# them for as long as it runs. A block that only opens a shell, or starts an
# agent session in one, is the case `COM-C18` leaves interactive.
def _alloc(text):
    return [f for f in ci.check(text)
            if f[1] == "work inside an allocation the reader has to hold"]

expect(_alloc("**In an interactive session:** run this, which rebuilds the image.\n\n"
              "```bash\nsrun --pty -c 4 --mem=16G bash\n"
              "apptainer build agent_r.sif agent_r.def\n```\n"),
       "work run in a shell the reader opens with srun is refused")
expect(_alloc("**In an interactive session:** run this, which runs the tests.\n\n"
              "```bash\nsrun -c 4 --mem=16G python3 -m pytest -q\n```\n"),
       "and so is work run under srun directly")
expect(_alloc("**In an interactive session:** run this.\n\n"
              "```bash\nsalloc -c 2 --mem=8G\nbash tools/release.sh\n```\n"),
       "and so is work inside an allocation the reader holds with salloc")
expect(not _alloc("**As a batch job:** submit this; it prints the job id.\n\n"
                  "```bash\nsbatch build_image.sbatch\n```\n"),
       "the same work submitted with sbatch passes")
expect(not _alloc("**In an interactive session:** run this to open a session of the agent.\n\n"
                  "```bash\ntmux new -s meta\n"
                  "srun --pty -c 1 --mem=8G tools/agent_host.sh meta --new\n```\n"),
       "and so does a block whose allocation only starts an agent session")
expect(not _alloc("**On a login node:** run this, which writes the job script and submits it.\n\n"
                  "```bash\ncat > run.sbatch <<'EOF'\n#!/bin/bash\n"
                  "srun python3 analyse.py\nEOF\nsbatch run.sbatch\n```\n"),
       "an srun line inside a heredoc is the content of a job script and passes")
expect(not _alloc("The launcher opens the allocation itself.\n\n"
                  "```bash\nsrun --pty -c 1 bash\nbash tools/release.sh\n```\n"),
       "a block nothing hands over is an illustration and passes")

NAMES_ONE = {"A035": "the frozen search package"}

# The repair pass: an id with words stored for it is given them, and an id with none is
# left for the writer with its own requirement quoted.
NAMES = {"A035": "the frozen search package", "C049": "the depth claim"}

_reps = []
_text = "The run used A035 yesterday, and `C049` still holds, which breaks COM-L06.\n"
_found = ci.check(_text, names=NAMES, repairs=_reps)
_fixed = ci.apply_repairs(_text, _reps)
expect("the frozen search package (`A035`)" in _fixed,
       "a bare id is given the words stored with it")
expect("the depth claim (`C049`)" in _fixed and "``C049``" not in _fixed,
       "an id already in backticks keeps one pair of them")
expect(len(_reps) == 2 and "COM-L06" in _fixed,
       f"a requirement id is left alone, having no stored name: {_reps}")
expect([f for f in ci.check(_fixed) if f[2] == "COM-L06"],
       "and it is still reported after the repair, so the writer phrases it")
expect(not [f for f in ci.check(_fixed) if f[2] in ("A035", "C049")],
       "while the repaired ids are no longer reported")

expect(ci.names_from_rows("artifact\tA035\tthe frozen search package\n") == NAMES_ONE,
       "the words come from the same kind, id and name rows --names reads")

# The American spelling the reader asked for, and the places a British one is
# the right word because it is not ours to write.
caught("Each library is one tumour variant at a timepoint.",
       "a British spelling in prose is reported")
caught("The counts were normalised against the spike-in.",
       "so is one whose British form is a verb")
passed("Each library is one tumor variant at a timepoint.",
       "the American spelling passes")
passed("LENS writes `unresolved_tumour_only` into the candidate table.",
       "a value a tool writes keeps its spelling inside backticks")
passed("> a shared region is two tumour-only calls agreeing",
       "and so does a line quoted as someone else's words")
passed("The analyses of the three arms disagree.",
       "the plural noun is not the British verb")
passed("Haemophilus influenzae is the genus, spelled as the genus is.",
       "a genus name is not a British spelling")

# An underscore outside backticks, which Markdown renders as italics (COM-F28).
caught("The row is in agent_registry.yaml, beside the lock.",
       "a file name with an underscore outside backticks is reported")
caught("Set DH82_DATA before the step runs.",
       "so is an environment variable")
caught("The step is 21_align_wes.R in the scripts folder.",
       "and a script name that opens with digits")
caught("Its constructor is __init__ in that module.",
       "and a dunder name")
passed("The row is in `agent_registry.yaml`, beside the lock.",
       "the same name in backticks passes")
passed("---\nfrom_machine: longleaf\n---\nThe item itself.",
       "a front-matter key keeps its own form")
passed("The page is https://example.org/a_b/c_d and nothing else.",
       "an underscore inside a URL")
passed("```\nagent_registry.yaml\n```",
       "an underscore inside a fenced block")
passed("The reader meant _emphasis_ here, with no letter outside it.",
       "underscores written as emphasis")
passed("| agent_registry.yaml | the row |",
       "a table row")
passed("[the row](docs/agent_registry.yaml) names it.",
       "a link target")
passed("See [[host-paths-for-what-the-user-runs]] and [[check_a_flag]].",
       "a wiki link")

_said = ci.requirement_texts([str(pathlib.Path(ci.__file__).with_name("SKILL.md"))])
expect(_said.get("COM-L06", "").startswith("Write what an identifier says"),
       f"a requirement's own first sentence is read from the skill it lives in: "
       f"{_said.get('COM-L06')!r}")
expect("COM-R01" in _said and "COM-C14" in _said,
       "every requirement in the file is indexed, whatever its section")

if __name__ == "__main__":
    sys.exit(main())
