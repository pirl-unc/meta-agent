#!/usr/bin/env python3
"""Find ids and numbers a reader cannot resolve, in text written for a reader.

The rules are the communication-style skill's `COM-L06` to `COM-L09`: the words
first, the id in parentheses after them, and never a number that points into a
list the reader does not have in front of them. The reader of a report said it
plainly: "i can't ever know what those numbers refer to and i'll never have time
to look them up."

Two kinds of finding:

* **an id with no words before it.** `RAF-U11`, `D-167`, `C049`, `F12c`, `B7`
  anywhere but inside parentheses, a table column, a path or a command. The
  parentheses are what force the words to come first, so they are what this
  checks: "the pMHC scoring filter (`RAF-U11`)" passes, "the five RAF-U11
  changes" does not.
* **a line too long for the terminal.** A line of a block the reader runs that
  is wider than 72 columns and could have been broken. The window wraps it
  mid-path and mid-flag, and the reader cannot read back what they are about to
  run. Comments, heredoc content and a line one long path fills are left alone
  (`COM-C07` to `COM-C11`).
* **a block to run with no place named.** A block handed to the reader with no
  line above it saying where it runs: on a login node, in an interactive
  session, as a batch job, in an agent session, or on their Mac (`COM-C13`,
  `COM-C14`). A command run in the wrong place fails for want of memory or
  loads a node everyone shares, and the reader should not have to infer the
  place from the command.
* **a path only an agent's container has.** A block the reader runs that names
  `/workspace`, `/project`, `/skills`, `/jobs`, `/managed` or another of the
  mounts a session reads the system through, under a place that is not an agent
  session (`COM-C26`). None of those names anything in the reader's own shell,
  so the command fails there with "No such file or directory". Reported for a
  message, where the block is one the reader pastes.
* **a block to run with the message going on after it.** The reader acts from
  the bottom of the reply, so what they have to run is the last thing in it
  (`COM-C12`, `COM-O10`, `COM-O13`). This one is about a message: it is reported
  for the text on stdin, which is what the `Stop` hook checks, and for a file
  only with `--message`, because a reference page hands over a command wherever
  the page needs it.
* **a formulaic phrase.** "At its core", "it is worth noting", "a testament
  to", "delve", "seamless", "tapestry": a phrase that announces significance
  instead of giving it, or a word inflated past its own meaning (`COM-F14`,
  `COM-F17`, `COM-F18`). A quotation, a table row, inline code and a fenced
  block are left alone, because the words are then someone else's.
* **a number that points into a list.** "requirements 7, 8, 10 and 11",
  "changes 3 and 5", "condition 3", "Decision 7". The reader would have to hold
  another document open to read the sentence, so the sentence says nothing. A
  count in words ("five changes") is not a position and is not flagged, and
  neither is a zero-padded number, which is a name: "step 08" is the script
  `08_structure.R`.

Usage:

    python3 check_identifiers.py FILE [FILE ...]
    python3 check_identifiers.py -            # the text on stdin

Exit status is 1 when anything is found, 0 when nothing is, 2 on a bad
invocation. `--quiet` prints only the count.
"""

import argparse
import pathlib
import re
import sys

# An id: an uppercase prefix and a number, in the shapes this system uses.
# `(?<!...)` and `(?!...)` keep the match off the middle of a word, a path, a
# version string or a sample name (`DH82-L11`, `v0.2.21`, `canine-lens-v1.9.2`).
ID = re.compile(r"""(?<![A-Za-z0-9_./-])(
      [A-Z]{2,6}-[A-Z]{0,2}\d{1,4}       # RAF-U11, COM-L06, META-M15, ARC-PI25
    | [A-Z]-\d{1,4}                      # D-167
    | [A-Z]\d{1,4}[a-z]?                 # C049, F12c, A035, B7
    )(?![A-Za-z0-9_/-])""", re.X)

# Names that have the shape of an id and are not one. A gene, an allele and a
# transposon family are what the reader calls the thing, so they are vocabulary
# (COM-V01), not a locator: `DLA-88`, `HLA-A2`, `IL-2`, `LINE-1`, `TGF-1`. A
# project whose own vocabulary collides with an id shape adds its prefixes here.
NOT_IDS = ("HLA", "DLA", "SLA", "BOLA", "MHC", "KIR", "LINE", "SINE", "ALU",
           "IL", "TNF", "IFN", "TGF", "CSF", "CXCL", "CCL", "CXCR", "CCR",
           "CD", "TCR", "BCR", "PD", "CTLA", "LAG", "TIM", "HER", "EGFR",
           "ERV", "LTR", "SNP", "INDEL", "UMI", "RNA", "DNA", "CAR",
           # standards and algorithms, named the same way: SHA-256, UTF-8
           "SHA", "MD", "CRC", "AES", "RSA", "UTF", "ISO", "RFC", "PEP",
           "HTTP", "TLS", "SSH", "GPU", "CPU")

# The fixed phrases the style rules delete: a phrase that announces significance
# instead of giving it (`COM-F14`), an inflated word (`COM-F17`), and scaffolding
# that carries no content (`COM-F18`). Only the ones whose cliched sense is their
# only sense are here; the patterns that depend on what the sentence is doing, an
# invented contrast or an imposed rhythm, are read by the writer and not by this.
FORMULAIC = re.compile(r"""\b(
      at\s+its\s+core
    | the\s+deeper\s+truth
    | what\s+really\s+matters
    | a\s+testament\s+to
    | underscores?\s+the\s+importance\s+of
    | here(?:'s|\s+is)\s+the\s+thing
    | let(?:'s|\s+us)\s+unpack
    | it(?:'s|\s+is)\s+worth\s+noting
    | (?:rapidly\s+|ever[-\s])?evolving\s+landscape
    | transformative
    | pivotal
    | seamless(?:ly)?
    | tapestry
    | delv(?:e|es|ed|ing)
    | cutting[-\s]edge
    | game[-\s]chang(?:er|ing)
    )\b""", re.X | re.I)

# "the tree", with nothing saying which: the reader works with several directory
# layouts, a Git working tree and, in the science, lineage trees, so the word on its
# own names none of them (`COM-V14`). The determiner has to sit against the word, so
# "the Git working tree" and "the directory tree under output/" pass.
VAGUE_TREE = re.compile(r"\b(?:the|this|that|our|its)\s+tree(?:s|'s)?\b", re.I)

# A path, a file name or an identifier with an underscore in it, outside backticks.
# A Markdown renderer reads the underscore as the start of italics, so
# agent_registry.yaml comes out as "agent" and "registry.yaml" with the underscore
# gone and the rest of the line slanted (COM-F28). A token inside backticks, a
# fenced block, a table row, a quotation, a URL, a link target, a wiki link or a
# YAML front-matter line keeps its own form; emphasis written as _word_ has no
# letter on both sides of its underscores and is not this.
UNDERSCORE = re.compile(r"(?<![\w`/])(?:[A-Za-z0-9][\w./-]*)?[A-Za-z0-9]_[A-Za-z0-9][\w./-]*|__\w+__")
URL_OR_LINK = re.compile(r"https?://\S+|\[\[[^\]]*\]\]|\]\([^)]*\)|<[^>\s]*>")

# British spellings, where the reader asked for the American form (`COM-V15`).
# Only the forms whose American spelling differs and whose British one cannot be
# the right word: "analyses" is the plural noun in both, so the verb forms alone
# are here, and "emphasis" and "hypothesis" are the nouns. Words left out on
# purpose: "cancelled", which is how Slurm names a job state, and "grey", which
# is a colour R itself defines. An identifier, a value a tool writes or a title
# quoted from a paper keeps its own spelling (`COM-V16`), and those sit in
# backticks, a fenced block, a table row or a quoted line, which this skips.
BRITISH = re.compile(r"""\b(
      tumour(?:s|al)?
    | behaviour(?:s|al|ally)?
    | colour(?:s|ed|ing|less|ful|fully)?
    | favour(?:s|ed|ing|able|ably|ite|ites)?
    | neighbour(?:s|ing|hood|hoods)?
    | labour(?:s|ed|ing)?
    | flavour(?:s|ed|ing)?
    | rigour | vigour | odour(?:s)? | honour(?:s|ed|able)?
    | humour | armour | endeavour(?:s|ed|ing)?
    | centre(?:s|d)? | fibre(?:s)? | litre(?:s)? | metre(?:s)? | theatre(?:s)?
    | modelling | modelled | labelling | labelled | signalling | signalled
    | travelling | travelled | totalled | fuelled
    | enrolment(?:s)? | instalment(?:s)? | skilful(?:ly)?
    | fulfil | fulfils | fulfilment
    | defence | offence(?:s)? | pretence | licence(?:s)?
    | analys(?:e|ed|ing) | catalys(?:e|ed|ing) | paralys(?:e|ed|ing)
    | normalis\w* | standardis\w* | summaris\w* | characteris\w*
    | recognis\w* | organis\w* | prioritis\w* | visualis\w*
    | minimis\w* | maximis\w* | optimis\w*
    | emphasis(?:e|ed|es|ing) | hypothesis(?:e|ed|es|ing)
    | haem(?!ophilus)\w* | oesophag\w* | leukaem\w* | anaem\w*
    | paediatr\w* | foet\w* | oestr\w* | sulph\w* | ageing
    )\b""", re.X | re.I)

# A number that points into a list somewhere else.
POSITION = re.compile(r"""\b(requirement|change|item|condition|decision|question
    |step|point|rule|check|option|finding|claim|shortfall|fault|gap|blocker
    |section|part)s?\s+((?!0)\d+(\s*(,|/|and|to|through|&)\s*(?!0)\d+)*)\b""", re.X | re.I)

# "3 and 5 are reported", "; 7, 8, 10 and 11 still stop a run": the noun is
# somewhere else entirely and only the positions are left.
BARE_POSITION = re.compile(r"""(?:^|[;:,]\s+|\(\s*)
    (\d+(?:\s*(?:,|/|and|&)\s*\d+)+)\s+
    (?:are|is|was|were|still|remain|remains|stand|stands|fail|fails)\b""", re.X)

# A label whose content follows it on the same line is not a reference: the
# thing is named right there. "Item 1: how the counterpart is derived" is the
# shape the reader asked every agent to use when taking one open item from a
# numbered list (`COM-O08`), so it has to pass a check written against
# "requirement 7" (the reader, 2026-10-17).
LABEL = re.compile(r"^\W*(item|step|phase|option|part|section|requirement|question)"
                   r"\s+\d+\s*[:.–-]\s*\S", re.I)

# Inline code that is a path, a command or a file name is the content itself
# (COM-L09), so an id inside it is not a reference.
COMMAND = re.compile(r"(^|\s)(python3?|bash|sh|git|Rscript|sbatch|srun|squeue|scancel"
                     r"|nextflow|raft|singularity|apptainer|make|pytest|grep|awk)\b")


def _exempt_spans(line):
    spans = []
    for m in re.finditer(r"`([^`]*)`", line):
        inner = m.group(1)
        if "/" in inner or COMMAND.search(inner) or re.search(r"\.\w{1,6}$", inner):
            spans.append((m.start(), m.end()))
    return spans


def _inside_parentheses(before):
    """True when the id sits in a parenthesis that opened earlier on the line."""
    return re.search(r"\([^()]*$", before) is not None


# A message that asks the reader to run something. The reader said: "if an agent
# wants me to run a block of code it should write out the full code in one block
# and not have bits of the paths and code spread a across a paragraph."
ASKS_TO_RUN = re.compile(r"""(please\s+run|run\s+this|run\s+that|run\s+it\b
    |run\s+the\s+following|run\s+these|you\s+(can|could|should|need\s+to)\s+run
    |you\s+run|paste\s+(this|it)|type\s+`?!|on\s+the\s+host[,:]?\s+run
    |run\s+on\s+the\s+host|would\s+you\s+run)""", re.X | re.I)

# Inline code that looks like a command or a path: the pieces that end up
# scattered through the paragraph instead of sitting in a block.
LOOKS_RUNNABLE = re.compile(
    r"`[^`]*(python3?|bash|sh\s|git\s|Rscript|sbatch|srun|squeue|scancel"
    r"|nextflow|raft|singularity|apptainer|make\s|pytest|/|\.sh|\.py)[^`]*`")


# A time the reader has to convert. Every time in a reply, a document or a report
# is US Eastern with am/pm (the user, 2026-10-21, COM-T01). A timestamp quoted from
# a record keeps the record's own form, so inline code, fenced blocks, table rows
# and quotations are exempt, which is also how a message about this rule passes.
TIME = re.compile(r"""(\b\d{4}-\d{2}-\d{2}T\d{2}:\d{2}
    |\b\d{1,2}:\d{2}(?::\d{2})?\s*(?:UTC|GMT|Z\b)
    |\b(?:at|by|from|until|around|since)\s+\d{1,2}:\d{2}(?!\s*(?:am|pm|a\.m\.|p\.m\.))
    )""", re.X | re.I)


# A block the reader runs: a fence tagged as a shell, or an untagged one whose
# first command word is one. A YAML, Python or R block is not held to the width,
# because its own language decides where its lines may break.
SHELL_TAGS = ("bash", "sh", "shell", "zsh", "console", "shell-session")

RUNNABLE_START = re.compile(r"""^\s*(cd|bash|sh|python3?|git|Rscript|sbatch|srun
    |squeue|scancel|sacct|scontrol|nextflow|raft|apptainer|singularity|make
    |pytest|tmux|rsync|scp|ssh|export|source|mkdir|cp|mv|ls|cat|less|tail|head
    |grep|awk|sed|jq|module|conda|pip|npm|node)\b""", re.X)

# A line that hands a block over: the reader is being told to run this one, as
# `COM-C04` requires of every block they have to run. A block with nothing like
# it above is an illustration, and a document is full of those, so only a block
# handed over this way is held to its place in the message.
HANDS_OVER = re.compile(r"""
      ^\W*(run|paste|start|launch|submit|build|release|type|execute|do)\b
    | \b(run|paste|start|launch|submit|execute|build)\s+
      (this|that|it|these|them|the\s+\w+)\b
    """, re.X | re.I)

# Where a block runs. The reader works on a cluster with a login node, an
# interactive partition and a batch partition, and a command run in the wrong
# one either fails for want of memory or loads a node everyone shares. The place
# is written in fixed words, in bold, on the line that hands the block over
# (`COM-C13`, `COM-C14`), so the reader reads it at a glance and this can check
# that it is there.
PLACE = re.compile(r"""\*\*[^*]*?\b(
      on\s+(?:a|the)\s+login\s+node
    | in\s+an\s+interactive\s+session
    | as\s+a\s+(?:batch|slurm)\s+job
    | in\s+(?:an|the)\s+(?:\w+\s+){0,3}?agent(?:'s)?\s+session
    | on\s+your\s+(?:mac|own\s+machine|laptop)
    )\b[^*]*?\*\*""", re.X | re.I)

# The place that runs a command inside a container, where the agent's own mounts
# are the paths that exist.
AGENT_PLACE = re.compile(r"in\s+(?:an|the)\s+(?:\w+\s+){0,3}?agent(?:'s)?\s+session",
                         re.I)

# The mounts an agent reads the system through: its own folder, the rules, the
# contract, the skills, the job system. A session sees the whole system by these
# names and the reader's shell has none of them, so a path under one, in a block
# the reader pastes, is a command that cannot run (`COM-C26`). A path that
# already starts with a host directory is left alone by the lookbehind.
CONTAINER_ROOTS = ("agent_lib", "agent_rules", "claude_home", "contract",
                   "domain_rules", "general_rules", "heimdall", "jobs", "loki",
                   "managed", "measured", "mutated_data", "project",
                   "project_raft", "rerun", "resource_audit", "runs", "skills",
                   "tree", "workspace")
CONTAINER_PATH = re.compile(r"(?<![\w/])/(?:" + "|".join(CONTAINER_ROOTS) + r")(?!\w)")

# The terminal the reader works in. A line wider than this wraps where the
# window ends rather than where the command does. It is narrower than the
# standard 80 because a pasted block arrives indented by two spaces and the
# window itself is narrower than 80: a line of 78 wraps mid-command.
MAXCOL = 72

# The start of a heredoc, whose lines are the content of a file and not commands.
HEREDOC = re.compile(r"<<-?\s*['\"]?([A-Za-z_][A-Za-z0-9_]*)['\"]?")


# An allocation the reader has to hold. Work submitted with `sbatch` costs them
# nothing while it waits; work run under `srun`, or run inside a shell they open
# with `srun --pty`, holds one of the few interactive CPUs they have for as long
# as it takes (`COM-C21`). A block that only opens the shell, or only starts an
# agent session in one, is the case `COM-C18` leaves interactive and passes.
ALLOC = re.compile(r"\b(srun|salloc)\b")
INTERACTIVE_ALLOC = re.compile(r"(?:--pty\b|\bsalloc\b)")


def _allocation_findings(lines, first_line):
    """The lines of one handed-over block that ask the reader to hold an allocation."""
    out, heredoc, after_alloc = [], None, None
    for i, line in enumerate(lines):
        n, stripped = first_line + i, line.strip()
        if heredoc is not None:
            if stripped == heredoc:
                heredoc = None
            continue                      # the content of a file, maybe a job script
        m = HEREDOC.search(line)
        if m and not stripped.startswith("#"):
            heredoc = m.group(1)
        if not stripped or stripped.startswith("#"):
            continue
        if after_alloc is not None:
            out.append((after_alloc, "work inside an allocation the reader has to hold",
                        "write it as a script and give the sbatch line that submits it",
                        stripped[:80]))
            after_alloc = None
            continue
        if not ALLOC.search(line):
            continue
        if INTERACTIVE_ALLOC.search(line):
            after_alloc = n               # a shell; the next command decides
            continue
        out.append((n, "work inside an allocation the reader has to hold",
                    "write it as a script and give the sbatch line that submits it",
                    stripped[:80]))
    return out


def _container_path_findings(lines, first_line):
    """The lines of one handed-over block that name a path only a session has."""
    out = []
    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue
        for m in CONTAINER_PATH.finditer(line):
            out.append((first_line + i,
                        "a path only an agent's container has: write the host path",
                        m.group(0), stripped[:80]))
    return out


def _runnable_block(tag, lines):
    if tag.strip():
        return tag.split()[0].lower() in SHELL_TAGS
    return any(RUNNABLE_START.match(l) for l in lines)


def _width_findings(lines, first_line, message=True):
    """The lines of one runnable block that are too wide, and the continuations.

    `message` is False for a document, where a block may be a script the reader saves
    rather than pastes: a continuation there survives, and in a pasted block it does not
    (`COM-C22`).
    """
    out = []
    heredoc = None
    for i, line in enumerate(lines):
        n = first_line + i
        if heredoc is not None:
            if line.strip() == heredoc:
                heredoc = None
            continue                      # the content of a file (COM-C10)
        stripped = line.strip()
        m = HEREDOC.search(line)
        if m and not stripped.startswith("#"):
            heredoc = m.group(1)
        if stripped.startswith("#"):
            continue                      # a comment takes no continuation (COM-C09)
        if line.rstrip().endswith("\\"):
            # A continuation does not survive a paste: the next line runs on its own and
            # the command above it loses the argument that line carried (`COM-C22`).
            if message:
                out.append((n, "a continuation the paste will not survive",
                            "shorten the line instead: cd to the directory first, or "
                            "put the long path in a variable above", stripped))
            continue
        if len(line.rstrip()) <= MAXCOL:
            continue
        words = stripped.split()
        if words and max(len(w) for w in words) > MAXCOL - 4:
            continue                      # one unbreakable path or URL (COM-C11)
        out.append((n, "a line too long for the terminal",
                    f"{len(line.rstrip())} columns", stripped))
    return out


# A top-level bullet's title, and what makes one say nothing. The rules are COM-K12 to
# COM-K16: a title carries the finding, says what is true of its subject, and is one
# line. A label names the subject and stops there, which leaves the reader to read the
# nested bullets to find out whether the point matters, which is the work the title was
# supposed to save them.
TITLE = re.compile(r"^[*-]?\s*\*\*(.+?)\*\*", re.M)
# How many words may follow a top-level bullet's title on the same line before the
# bullet has become a paragraph. A clause fits; the evidence, the numbers and the paths
# do not, and they belong in a nested bullet where the reader may skip them (COM-K18).
TAIL_WORDS = 25
# A title has to be readable with every other line of the reply deleted, because that is
# how the reader decides whether to read on (COM-K19). Two shapes fail that on their own:
# a subject that is a pronoun, which stands for something the reader has not met yet, and
# a thing named by its kind, "the fault", "the check", "the rule", which names none of
# the faults, checks or rules in play.
TITLE_PRONOUN = re.compile(r"^(it|its|this|these|those|they|them|their|itself)\b", re.I)
BARE_CLASS = re.compile(r"(?:^|(?<=[\s(]))(?P<lead>\w+\s+)?(?P<art>the|a|an)\s+"
                        r"(?P<head>[a-z]+)\b(?P<after>[\s,.;:'!?]|$)", re.I)
# A class word after one of these is a generic mention and not the thing being named:
# "nothing in a round parses YAML" names no round and needs to name none. After a
# linking verb or "not" it is a predicate, and the subject it describes is already
# named: "the fix I would make is a check" tells the reader which check.
PREPOSITIONS = {"in", "of", "on", "at", "for", "with", "from", "by", "into", "than",
                "about", "across", "after", "before", "under", "over", "through",
                "within", "beside", "against", "between", "per", "via"}
LINKERS = {"is", "are", "was", "were", "be", "been", "become", "becomes", "became",
           "stays", "stay", "remains", "remain", "as", "not", "no"}
# Words that cannot be what a pronoun stands for. A pronoun whose title holds nothing
# else has its subject outside the title, which the reader has not read yet.
PRONOUNS = {"it", "its", "itself", "they", "them", "their", "theirs", "this", "these",
            "those", "that", "i", "we", "you", "mine", "yours", "ours", "one"}
NEVER_A_SUBJECT = {"what", "who", "whose", "how", "why", "where", "when", "which",
                   "here", "there", "now", "then", "yet", "also", "very", "more",
                   "most", "less", "least", "own", "out", "up", "down", "off", "only",
                   "never", "none", "nothing", "no", "not", "already", "still",
                   "again", "rather", "instead", "so", "too", "else", "ever", "far",
                   "deliver", "do", "done"}
# What may follow the head of a noun phrase without another noun arriving: if one of
# these comes next, the class word was the whole of what the title named.
FOLLOWERS = {"so", "and", "but", "which", "that", "where", "when", "while", "because",
             "rather", "instead", "now", "already", "still", "again", "only", "not"}
# The five words COM-C14 fixes for where a block runs. They are bold and they lead a
# line, and they are not bullet titles: the line they open is the one COM-C04 asks for.
PLACE_LABEL = re.compile(r"^(on\s+a\s+login\s+node|in\s+an\s+interactive\s+session"
                         r"|as\s+a\s+batch\s+job|in\s+an\s+agent\s+session"
                         r"|on\s+your\s+mac)\s*:?\s*$", re.I)
# Only the openers that announce a subject instead of stating something about it. A
# title may begin with any of these words and still carry its finding, so the test is
# the whole opening and not the first word: "The fix I would make is a check" says
# something, "The fix." does not, and what separates them is the finite verb the next
# test looks for.
LABEL_OPENER = re.compile(r"""^(
      why\b
    | what\s+(i|we)\s+(did|found|changed|wrote|ran)\b
    | next\s+steps?\b | in\s+short\b | to\s+recap\b
    | summary\b | background\b | context\b | update\b
    | results?\b | findings?\b | first\b | finally\b | lastly\b
  )""", re.X | re.I)
# A word that does something. Not a parser: a title with none of these, and none of the
# shapes a verb takes, is a noun phrase, which is what a label is.
VERBS = {
    "is", "are", "was", "were", "be", "been", "has", "have", "had", "does", "do", "did",
    "can", "cannot", "could", "will", "would", "should", "shall", "must", "may", "might", "goes", "go",
    "went", "stays", "stay", "holds", "hold", "reads", "read", "writes", "write", "runs",
    "run", "ran", "fails", "fail", "passes", "pass", "refuses", "refuse", "catches",
    "catch", "names", "name", "says", "say", "shows", "show", "means", "mean", "needs",
    "need", "takes", "take", "took", "gives", "give", "gave", "comes", "come", "leaves",
    "leave", "left", "makes", "make", "made", "moves", "move", "starts", "start", "stops",
    "stop", "loses", "lose", "lost", "keeps", "keep", "kept", "adds", "add", "drops",
    "drop", "replaces", "replace", "covers", "cover", "breaks", "break", "broke", "works",
    "work", "costs", "cost", "sits", "sit", "carries", "carry", "gets", "get", "got",
    "sends", "send", "sent", "finds", "find", "found", "knows", "know", "wants", "want",
    "puts", "put", "sets", "set", "lets", "let", "owns", "own", "waits", "wait", "ends",
    "end", "begins", "begin", "turns", "turn", "counts", "count", "reaches", "reach",
    "answers", "answer", "asks", "ask", "stands", "stand", "falls", "fall", "rules",
    "rule", "marks", "mark", "parses", "parse", "binds", "bind", "commits", "commit",
    "prints", "print", "opens", "open", "closes", "close", "returns", "return", "saves",
    "save", "builds", "build", "loads", "load", "installs", "install", "calls", "call",
    "copies", "copy", "deletes", "delete", "removes", "remove", "creates", "create",
    "checks", "check", "tests", "test", "merges", "merge", "collects", "collect",
    "orders", "order", "sorts", "sort", "lists", "list", "reports", "report", "flags",
    "flag", "warns", "warn", "allows", "allow", "denies", "deny", "mounts", "mount",
    "points", "point", "uses", "use", "happens", "happen", "appears", "appear",
    "becomes", "become", "remains", "remain", "exists", "exist", "lives", "live",
    "belongs", "belong", "matters", "matter", "helps", "help", "serves", "serve",
    "handles", "handle", "picks", "pick", "chooses", "choose", "decides", "decide",
    "states", "state", "tells", "tell", "explains", "explain", "describes", "describe",
    "stops", "refuses", "survives", "survive", "carries", "writes", "reads",
    "earns", "earn", "draws", "draw", "grows", "grow", "sees", "see", "leads", "lead",
    "follows", "follow", "wins", "win", "learns", "learn", "offers", "offer", "proves",
    "prove", "fits", "fit", "feels", "feel", "looks", "look", "sounds", "sound", "seems",
    "seem", "lacks", "lack", "risks", "risk", "spends", "spend", "pays", "pay", "buys",
    "buy", "sells", "sell", "beats", "beat", "meets", "meet", "hides", "hide", "shares",
    "share", "splits", "split", "joins", "join", "skips", "skip", "repeats", "repeat",
    # The imperatives a next step is written in: "Next: sign the editor in".
    "sign", "bring", "paste", "type", "try", "watch", "fix", "push", "pull", "clone",
    "approve", "confirm", "rerun", "redraw", "install", "delete", "rename", "tell",
    # Irregular pasts, which no suffix catches: "Style wrote 41 of the 51".
    "wrote", "spoke", "chose", "drove", "rose", "fell", "held", "told", "sold", "built",
    "spent", "meant", "felt", "knew", "grew", "threw", "drew", "flew", "saw", "sat",
    "stood", "understood", "won", "began", "swam", "sang", "rang", "brought", "bought",
    "caught", "taught", "thought", "fought", "sought", "led", "fed", "said", "paid",
    "laid", "ran", "gave", "took", "made", "kept", "lost", "broke", "came", "did",
}


def _looks_like_a_verb(word):
    """A finite verb, as far as a list and a suffix can tell. An "-ing" word is left
    out on purpose: "a side effect worth having" and "the thing stopping the round"
    are noun phrases, which is what a label is, and counting "having" as a verb let
    both through."""
    low = word.strip(".,:;!?'\"()").lower()
    return low in VERBS or (len(low) > 4 and low.endswith("ed"))


def weak_titles(text):
    """Every top-level bullet title that names a subject without saying anything about
    it (COM-K12, COM-K13, COM-K16).

    The check exists because nothing else catches it: a label reads as English, breaks
    no rule about ids or blocks, and is only visible when the reader reads the titles
    alone and finds the message is not there. "A side effect worth having" and "What I
    did" pass every other check in this file.
    """
    findings = []
    fenced = False
    for n, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```") or line.lstrip().startswith("~~~"):
            fenced = not fenced
            continue
        if fenced or (line[:1] not in "*-" and not line.startswith("**")):
            continue
        m = TITLE.match(line)
        if not m:
            continue
        title = m.group(1).strip()
        if PLACE_LABEL.match(title):
            continue
        words = [w for w in re.split(r"\s+", title) if w]
        plain = title.rstrip(".:!?")
        if LABEL_OPENER.match(plain):
            findings.append((n, "a title that names a subject and says nothing about it",
                             title[:60], line.strip()[:90]))
        elif len(words) <= 3:
            findings.append((n, "a title too short to carry a finding",
                             title[:60], line.strip()[:90]))
        elif not any(_looks_like_a_verb(w) for w in words):
            findings.append((n, "a title with no verb, so it is a label",
                             title[:60], line.strip()[:90]))
        elif len(words) > 20:
            findings.append((n, "a title a paragraph long: keep it to one line",
                             f"{len(words)} words", line.strip()[:90]))
        # The title may be sound and the bullet still unreadable, because what the
        # reader may skip was left on the same line (COM-K18). A bold line that opens a
        # block is not a bullet: the sentence COM-C04 asks for belongs on it.
        if line[:2] not in ("* ", "- "):
            continue
        if TITLE_PRONOUN.match(plain):
            findings.append((n, "a title that opens with a pronoun, so what it is about "
                                "sits outside it",
                             title[:60], line.strip()[:90]))
        else:
            seen = []
            for w in (w.strip(".,:;!?'\"()`").lower() for w in words):
                if w in ("it", "them", "they") and not any(
                        s not in STOP_WORDS and s not in VERBS and s not in PRONOUNS
                        and s not in PREPOSITIONS and s not in NEVER_A_SUBJECT
                        for s in seen):
                    findings.append((n, "a title whose pronoun has nothing in the title "
                                        "to stand for",
                                     title[:60], line.strip()[:90]))
                    break
                seen.append(w)
        for b in BARE_CLASS.finditer(plain):
            if b.group("head").lower() not in CLASS_WORDS:
                continue
            lead = (b.group("lead") or "").strip().lower()
            if lead in PREPOSITIONS or lead in LINKERS:
                continue
            after = plain[b.end("head"):].lstrip()
            nxt = re.split(r"[\s,.;:'!?]", after, maxsplit=1)[0].lower()
            if after[:1] in ",.;:'!?" or not after or nxt in VERBS or nxt in FOLLOWERS:
                findings.append((n, "a title that names a thing by its kind, so the reader "
                                    "cannot tell which one",
                                 f"{b.group('art')} {b.group('head')}", line.strip()[:90]))
                break
        tail = [w for w in re.split(r"\s+", line[m.end():].strip()) if w]
        if len(tail) > TAIL_WORDS:
            findings.append((n, "a top-level bullet that runs on past its title: "
                                "nest what the reader may skip",
                             f"{len(tail)} words after the title", line.strip()[:90]))
    return findings


def check(text, message=True, names=None, repairs=None):
    """Return a list of (line number, kind, text found, the whole line).

    `message` is False for a document: where a block sits is a rule about a
    message, which the reader acts on from its end, and a reference page hands
    over a command wherever the page needs it.

    `names` maps an id to the words stored with the thing it names, and `repairs`
    is a list this fills with (line number, start, end, replacement) for every
    bare id it can name. The repair is recorded here, beside the scan that found
    the id, so what is rewritten is exactly what would have been reported: a
    second scan would drift from this one the first time either changed.
    """
    findings = []
    fenced = False
    tag, block, block_start = "", [], 0
    last_run_end = None          # the closing fence of the last block to run
    front = False                # inside the YAML front matter a file opens with
    for n, line in enumerate(text.splitlines(), 1):
        stripped = line.lstrip()
        if line.strip() == "---" and (n == 1 or front):
            front = not front
            continue
        if stripped.startswith("```") or stripped.startswith("~~~"):
            if fenced:
                if _runnable_block(tag, block):
                    findings.extend(_width_findings(block, block_start, message))
                    above = [l.strip() for l in
                             text.splitlines()[:max(block_start - 2, 0)]
                             if l.strip()][-3:]
                    if any(HANDS_OVER.search(l) or ASKS_TO_RUN.search(l)
                           for l in above):
                        last_run_end = n
                        findings.extend(_allocation_findings(block, block_start))
                        if message and not any(AGENT_PLACE.search(l) for l in above):
                            findings.extend(
                                _container_path_findings(block, block_start))
                        if not any(PLACE.search(l) for l in above):
                            findings.append(
                                (block_start, "a block to run with no place named",
                                 "say where in bold above it: on a login node, "
                                 "in an interactive session, as a batch job, in "
                                 "an agent session, or on your Mac",
                                 above[-1][:80] if above else ""))
                tag, block, block_start = "", [], 0
            else:
                tag = stripped.lstrip("`~").strip()
                block, block_start = [], n + 1
            fenced = not fenced
            continue
        if fenced:
            block.append(line)
            continue
        if stripped.startswith("|") or stripped.startswith(">"):
            continue          # a table row and a quotation of someone else
        if LABEL.match(line):
            continue
        spans = _exempt_spans(line)
        def exempt(i):
            return any(a <= i < b for a, b in spans)
        code = [(m.start(), m.end()) for m in re.finditer(r"`[^`]*`", line)]
        for m in TIME.finditer(line):
            if any(a <= m.start() < b for a, b in code):
                continue      # a timestamp quoted as it is written in a record
            # The Eastern time may follow the one found, in a pair of times that
            # share an "am Eastern", or in a conversion beside a quoted stamp.
            if re.search(r"(?:am|pm|a\.m\.|p\.m\.|eastern)",
                         line[m.end():m.end() + 40], re.I):
                continue
            findings.append((n, "a time the reader has to convert",
                             m.group(1).strip(), line.strip()))
        for m in FORMULAIC.finditer(line):
            if exempt(m.start()) or any(a <= m.start() < b for a, b in code):
                continue      # a phrase quoted as someone else's words
            findings.append((n, "a formulaic phrase to delete",
                             m.group(1).strip(), line.strip()))
        for m in VAGUE_TREE.finditer(line):
            if exempt(m.start()) or any(a <= m.start() < b for a, b in code):
                continue      # a path or a quotation keeps its own words
            findings.append((n, "a thing called a tree: say which one",
                             m.group(0).strip(), line.strip()))
        if not front:
            urls = [(m.start(), m.end()) for m in URL_OR_LINK.finditer(line)]
            for m in UNDERSCORE.finditer(line):
                if any(a <= m.start() < b for a, b in code + urls):
                    continue      # inside backticks, a URL or a link target
                findings.append((n, "an underscore outside backticks, which Markdown "
                                 "renders as italics: put the path or name in backticks",
                                 m.group(0), line.strip()))
        for m in BRITISH.finditer(line):
            if exempt(m.start()) or any(a <= m.start() < b for a, b in code):
                continue      # an identifier or a quotation keeps its spelling
            findings.append((n, "a British spelling, where the reader asked for "
                             "the American one", m.group(1).strip(), line.strip()))
        for m in ID.finditer(line):
            if exempt(m.start()):
                continue
            if m.group(1).split("-")[0].upper() in NOT_IDS:
                continue          # a gene or an allele, not a locator
            before = line[:m.start()].rstrip().rstrip("`*_")
            if before.endswith("(") or before.endswith("(["):
                continue
            if _inside_parentheses(before):
                continue
            name = (names or {}).get(m.group(1))
            if name and repairs is not None:
                start, end = m.start(), m.end()
                if start and line[start - 1] == "`" and line[end:end + 1] == "`":
                    start, end = start - 1, end + 1
                repairs.append((n, start, end, f"{name} (`{m.group(1)}`)"))
            findings.append((n, "an id with no words before it", m.group(1), line.strip()))
        taken = []
        for pattern in (POSITION, BARE_POSITION):
            for m in pattern.finditer(line):
                if exempt(m.start()):
                    continue
                # the two patterns overlap on "requirements 7, 8 and 11 still
                # stop a run"; one finding is enough to send the line back
                if any(a < m.end() and m.start() < b for a, b in taken):
                    continue
                taken.append((m.start(), m.end()))
                findings.append((n, "a number that points into a list",
                                 m.group(0).strip(), line.strip()))
    # A block to run, and then the message goes on. The reader decides from the
    # end of the reply, so the block is the last thing in it (COM-C12). Two
    # lines of grace, and only the last such block is weighed: a recipe of
    # several blocks is one step after another, and what matters is that nothing
    # follows the last of them.
    if message and last_run_end is not None:
        after = [l for l in text.splitlines()[last_run_end:] if l.strip()]
        if len(after) > 2:
            findings.append((last_run_end, "a block to run with the message "
                             "going on after it",
                             f"{len(after)} line(s) follow it",
                             after[0].strip()[:80]))

    # Something the reader is asked to run, and no block to paste. One finding
    # for the message, because the fault is the message's shape, not a line's.
    if not re.search(r"^\s*(```|~~~)", text, re.M):
        for n, line in enumerate(text.splitlines(), 1):
            if ASKS_TO_RUN.search(line) and LOOKS_RUNNABLE.search(line):
                findings.append((n, "something to run, with no block to paste",
                                 line.strip()[:80], line.strip()))
                break

    # The titles, read alone, which is the pass COM-K14 asks for and the one a session
    # skips when it is tired.
    if message:
        findings.extend(weak_titles(text))
    return sorted(findings, key=lambda f: f[0])


# Words that name a kind of thing rather than a thing. Almost everything in this
# work is a fix or a change, so a name built only from these points at nothing
# (COM-L13). The reader said it: "words like 'fix' and 'requirement' often don't
# narrow things down because half the things we talk about are fixes."
CLASS_WORDS = {
    "analysis", "artifact", "audit", "block", "blocker", "bug", "change",
    "chart", "check", "claim", "cleanup", "correction", "data", "deck",
    "decision", "defect", "document", "error", "failure", "fault", "feature", "figure",
    "file", "finding", "fix", "gap", "improvement", "input", "issue", "item",
    "job", "manifest", "note", "output", "pass", "patch", "plot", "problem",
    "project", "question", "refactor", "report", "requirement", "result",
    "review", "revision", "round", "rule", "run", "script", "session", "slide", "step",
    "summary", "table", "task", "test", "thing", "tool", "update", "version",
    "work", "workflow",
}

# Words that do no naming at all. They are dropped before a name is read and
# before two names are compared.
STOP_WORDS = {
    "a", "all", "an", "and", "any", "both", "by", "each", "every", "for",
    "from", "in", "into", "its", "of", "on", "or", "some", "that", "the",
    "this", "to", "with",
}

# Words that tell two things apart only by implying an order or a size, so they
# are kept when two names are compared and dropped when one name is read on its
# own: "a small update" names nothing, while "third proteome" is still not the
# same name as "CanFam3.1 proteome".
VAGUE_WORDS = {
    "another", "better", "big", "final", "first", "fixed", "general",
    "improved", "large", "last", "major", "minor", "misc", "more", "new",
    "old", "one", "other", "quick", "second", "simple", "small", "third",
    "updated", "various",
}


def _words(name):
    return [w for w in re.split(r"[^A-Za-z0-9']+", name.lower()) if w]


def content_words(name):
    """The words in `name` that say what this thing is, and not its kind."""
    return [w for w in _words(name)
            if w not in CLASS_WORDS and w not in STOP_WORDS
            and w not in VAGUE_WORDS]


def naming_words(name):
    """Every word that does any naming, class words included.

    "Figure audit" and "Rationale audit" are two names made of class words, and
    what separates them is one of those words, so the comparison between names
    keeps them and only the genericness test drops them.
    """
    return [w for w in _words(name) if w not in STOP_WORDS]


def _contains(short, long_):
    """True when `short` runs inside `long_` word for word, in order.

    Set containment called "Figure audit: every figure" a version of "Rationale
    audit: every artifact and figure" on the Brudno schedule, because both are
    built from the same class words. A name that reads as the start or the
    middle of another is the fault: "Reference manifest" beside "Reference
    manifest: genome and annotation".
    """
    if not short or len(short) >= len(long_):
        return False
    return any(long_[i:i + len(short)] == short
               for i in range(len(long_) - len(short) + 1))


def _named_variant(short_raw, long_raw):
    """True when the longer name is the shorter one plus a clause after a comma.

    "Rationale Audit, on the copy" is the audit of that name run somewhere else,
    and the clause says where: the reader can tell the two rows apart. "Reference
    manifest: genome, annotation and proteome" is the same thing elaborated, and
    the reader cannot tell which row was meant. The comma is the difference that
    can be seen from the text alone.
    """
    a, b = short_raw.strip().lower(), long_raw.strip().lower()
    return b.startswith(a + ",") or b.startswith(a.rstrip(".") + ",")


def check_names(rows):
    """Report names that cannot tell one thing from another (COM-L12 to COM-L15).

    `rows` are (kind, id, name) triples. Three findings: a name with no word of
    its own, two things of one kind under one name, and a name that contains
    another's, which leaves the reader unable to tell which was meant.
    """
    findings = []
    for kind, ident, name in rows:
        if not name.strip():
            continue
        # Generic only when nothing in it names the thing and it is short
        # enough to be a class label: "the fix", "a small update". A longer
        # name built from class words, such as "figure audit: every figure",
        # still separates itself from its siblings by which class words it uses.
        if not content_words(name) and len(naming_words(name)) <= 2:
            findings.append((kind, ident, "a name that fits a whole class", name))
    by_kind = {}
    for kind, ident, name in rows:
        if name.strip():
            by_kind.setdefault(kind, []).append((ident, name))
    for kind, items in by_kind.items():
        for i, (id_a, name_a) in enumerate(items):
            a = naming_words(name_a)
            for id_b, name_b in items[i + 1:]:
                b = naming_words(name_b)
                if not a or not b:
                    continue
                if a == b:
                    findings.append((kind, f"{id_a} and {id_b}",
                                     "one name on two things", name_a))
                elif _contains(a, b) or _contains(b, a):
                    shorter, longer = ((id_a, name_a), (id_b, name_b)) \
                        if len(a) < len(b) else ((id_b, name_b), (id_a, name_a))
                    if _named_variant(shorter[1], longer[1]):
                        continue
                    findings.append((kind, f"{shorter[0]} inside {longer[0]}",
                                     "a name that contains another",
                                     f"{shorter[1]!r} and {longer[1]!r}"))
    return findings


def read_name_rows(text):
    """`kind<TAB>id<TAB>name` rows, or `id<TAB>name` with no kind."""
    rows = []
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = [c.strip() for c in line.split("\t")]
        if len(parts) >= 3:
            rows.append((parts[0], parts[1], parts[2]))
        elif len(parts) == 2:
            rows.append(("", parts[0], parts[1]))
    return rows


def apply_repairs(text, repairs):
    """The text with every recorded repair written in, one line at a time."""
    lines = text.splitlines(keepends=True)
    by_line = {}
    for n, start, end, replacement in repairs:
        by_line.setdefault(n, []).append((start, end, replacement))
    for n, spans in by_line.items():
        if not 1 <= n <= len(lines):
            continue
        line = lines[n - 1]
        for start, end, replacement in sorted(spans, reverse=True):
            line = line[:start] + replacement + line[end:]
        lines[n - 1] = line
    return "".join(lines)


def names_from_rows(text):
    """An id to the words stored with it, from `kind<TAB>id<TAB>name` rows."""
    return {ident: name for _, ident, name in read_name_rows(text) if ident and name}


REQUIREMENT = re.compile(r"^\s*[*-]\s*`?([A-Z]{2,6}-[A-Z]{0,2}\d{1,4})`?:\s*(.+)$", re.M)


def requirement_texts(paths):
    """An id to what its own requirement says, read from the instruction files given.

    A requirement has no name stored anywhere, and the right words for it change with
    the sentence it sits in, so nothing rewrites one. What this gives the writer is the
    requirement's own first sentence, so the words can be chosen without opening the file.
    """
    out = {}
    for path in paths:
        try:
            text = pathlib.Path(path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for ident, said in REQUIREMENT.findall(text):
            out.setdefault(ident, said.strip().split(". ")[0].rstrip("."))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paths", nargs="+", help="files to read, or - for stdin")
    ap.add_argument("--quiet", action="store_true", help="print the count only")
    ap.add_argument("--names", action="store_true",
                    help="read kind<TAB>id<TAB>name rows and check the names")
    ap.add_argument("--message", action="store_true",
                    help="a file holds a draft of a message, not a document, so "
                         "check that nothing follows the block it hands over")
    ap.add_argument("--fix", action="store_true",
                    help="write the words stored with a thing in front of every bare id "
                         "that has them, in place, and report the rest")
    ap.add_argument("--name-rows", type=pathlib.Path,
                    help="kind<TAB>id<TAB>name rows --fix takes the words from")
    ap.add_argument("--rules", action="append", default=[],
                    help="an instruction file to quote a requirement's own words from, for "
                         "an id no stored name covers; repeat for several")
    a = ap.parse_args(argv)
    names = {}
    if a.name_rows and a.name_rows.is_file():
        names = names_from_rows(a.name_rows.read_text(encoding="utf-8", errors="replace"))
    said = requirement_texts(a.rules) if a.rules else {}
    total = 0
    if a.names:
        for path in a.paths:
            text = sys.stdin.read() if path == "-" else open(
                path, encoding="utf-8", errors="replace").read()
            label = "the rows given" if path == "-" else path
            found = check_names(read_name_rows(text))
            total += len(found)
            if a.quiet or not found:
                continue
            print(f"{label}: {len(found)} name(s) that cannot tell one thing from another")
            for kind, ident, kind_of_fault, name in found:
                print(f"  {kind or 'thing'} {ident}: {kind_of_fault}: {name}")
        if a.quiet:
            print(total)
        return 1 if total else 0
    for path in a.paths:
        if path == "-":
            text, label = sys.stdin.read(), "the text given"
        else:
            try:
                with open(path, encoding="utf-8", errors="replace") as fh:
                    text = fh.read()
            except OSError as exc:
                print(f"cannot read {path}: {exc}", file=sys.stderr)
                return 2
            label = path
        repairs = [] if a.fix else None
        found = check(text, message=(a.message or path == "-"), names=names, repairs=repairs)
        if a.fix and repairs:
            fixed = apply_repairs(text, repairs)
            if path == "-":
                sys.stdout.write(fixed)
            else:
                pathlib.Path(path).write_text(fixed, encoding="utf-8")
            left = check(fixed, message=(a.message or path == "-"))
            print(f"{label}: {len(repairs)} id(s) given their words; "
                  f"{len(left)} place(s) left for the writer")
            found = left
        total += len(found)
        if a.quiet:
            continue
        if found:
            if not a.fix:
                print(f"{label}: {len(found)} place(s) a reader cannot resolve")
            for n, kind, token, line in found:
                print(f"  line {n}: {kind}: {token}")
                if token in said:
                    print(f'    it says: "{said[token]}"')
                print(f"    {line[:120]}")
    if a.quiet:
        print(total)
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
