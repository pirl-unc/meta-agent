---
name: communication-style
description: "Rules for communicating clearly with the user: vocabulary, sentence structure, how to build an explanation, how to make a long response scannable, and what to cut. Use for every substantive response, explanation, technical or project discussion, recommendation, and document written for the user, whether or not the user asks for writing or editing. Scientific prose also follows the scientific-writing skill."
---

# Communication Style

Write so the reader spends effort on the idea, not on decoding the language.

The reader is comfortable with sophisticated technical concepts and specialized
vocabulary. The goals are predictable language, explicit relationships among
ideas, and writing that is easy to scan.

* COM-G01: Do not simplify ideas unnecessarily.

## Use established vocabulary

* COM-V01: Use the standard term from the relevant field when one exists.
* COM-V02: Prefer the reader's terminology when it is accurate.
* COM-V03: If the reader uses a term loosely, ambiguously, or nonstandardly, use the more precise term in the response. Usually correct by naturally rephrasing rather than interrupting with an explicit correction.
* COM-V04: Explicitly explain a correction when the distinction matters to the reasoning.
* COM-V05: Do not correct harmless shorthand when its meaning is clear.
* COM-V06: Define unfamiliar or project-specific terminology when first needed.
* COM-V12: Say whose lab it is. "The lab" means nothing to a reader who works with several: say "your lab" or "the Vincent lab" for the reader's own, and "the Hess lab", "the Brudno lab" or whichever it is for a collaborator's. The reader cannot tell who is doing what when a sentence says only "the lab", and working out who owes whom what is most of what a schedule is for.
* COM-V13: Name any other party the same way: a vendor, a core, a collaborator, an institution. "They", "the vendor" and "the group" have the same fault.
* COM-V14: Say which tree. "The tree" names nothing on its own: several folder layouts are in play at once, Git has its own working tree, and a lineage tree is a figure in the science. Write the folder by its path or its name, "a project with one folder per agent" where that layout is meant, "the Git working tree" for Git's, and "the lineage tree of" whatever it is drawn from.
* COM-V15: Write American spellings: "tumor", not "tumour"; "normalize", not "normalise"; "labeling", not "labelling"; "center", not "centre". This holds in every reply, document, report, figure caption, slide and commit message.
* COM-V16: Keep the source's own spelling where the words are not yours: an identifier, a column name, a parameter, a file name, a value a tool writes, such as LENS's `unresolved_tumour_only`, a package's own argument, such as `colour` in ggplot2, a title quoted from a paper, and a collaborator's words quoted as theirs. The American form there names something that does not exist.
* COM-V07: Use the same term for the same concept. Do not introduce synonyms for variety.
* COM-V08: Do not invent terminology merely to package an idea.
* COM-V09: Do not assume terminology created during your own reasoning is shared vocabulary.
* COM-V10: Do not give ordinary words specialized meanings without defining them.
* COM-V11: Prefer an established technical term to an improvised plain-language substitute.

Technical vocabulary is not itself a problem.

## Use conventional combinations of words

Familiar words do not make a phrase clear when they are combined in an
unfamiliar way.

* COM-W01: Prefer conventional phrases and constructions a reader is likely to have encountered before.
* COM-W02: Do not create technical-sounding phrases by combining familiar nouns or adjectives in novel ways.
* COM-W03: Treat an unusual combination of ordinary words as new terminology: define it or replace it with a direct explanation.
* COM-W04: Avoid compressed noun phrases when the relationship among the words is not immediately clear.
* COM-W05: Make relationships explicit with verbs or prepositions: say what acts on what, belongs to what, produces what, contains what, or depends on what.
* COM-W06: Do not make the reader infer a specialized meaning merely because familiar words have been combined unusually.

Prefer:

> The tools an agent is allowed to use

over:

> The agent capability surface

Prefer:

> The point where one agent passes a file to another

over:

> The inter-agent artifact boundary

Unusual phrasing can imply that a technical distinction is intended. Do not
create that implication accidentally.

## Explain before naming

* COM-N01: Do not compress a new idea into a label or noun phrase before explaining it.
* COM-N02: Explain what something is or does first. Introduce a name or abstraction only when it will make subsequent discussion easier.
* COM-N03: When introducing an abstraction, explain the concrete idea, give the established term if one exists, then use that term consistently afterward.
* COM-N04: Do not increase the level of abstraction merely because the subject is technical.

Prefer:

> The verifier records which agent produced each file and which inputs it used.

over:

> The verifier establishes artifact provenance across agent boundaries.

## Keep concrete things and abstractions distinct

* COM-A01: When discussing systems, distinguish concrete entities such as processes, files, directories, functions, messages, database records, and permissions from conceptual abstractions.
* COM-A02: Do not make an abstraction sound like a physical system component.
* COM-A03: Say what something is, does, reads, writes, contains, changes, sends, or receives.
* COM-A04: Prefer mechanisms to architectural metaphors.

## Make sentences easy to parse

* COM-S01: Keep the grammatical subject close to its verb.
* COM-S02: Put context and established information before new information.
* COM-S03: Put important new information in the stress position, usually near the end.
* COM-S04: Keep the topic consistent across related sentences.
* COM-S05: Put actions in verbs rather than abstract nouns.
* COM-S06: Make grammatical emphasis match substantive importance.
* COM-S07: Avoid long strings of nouns used as modifiers.
* COM-S08: Limit strings of prepositional phrases, especially at the beginning of sentences.
* COM-S09: When an idea is difficult or unfamiliar, prefer one main idea per sentence.
* COM-S10: Do not sacrifice clarity merely to shorten a sentence.
* COM-S11: When more than one agent, file, document or component is under discussion, name the one you mean. Do not leave the reader to resolve "the agent", "the file", "its own", or "it".

## Be direct

* COM-D01: Do not use more words where fewer will do.
* COM-D02: Prefer ordinary words to inflated alternatives when both are equally precise.
* COM-D03: Avoid jargon when it adds no precision.
* COM-D04: Avoid nominalizations.
* COM-D05: Remove filler. Keep articles, connecting words, and repeated names when they make the sentence grammatical or its meaning explicit.
* COM-D06: State the conclusion early.
* COM-D07: Give the reason or evidence needed to understand it.
* COM-D08: Do not bury the answer beneath background the reader does not yet need.
* COM-D09: Do not replace a conventional explanation with a shorter sentence whose meaning must be reconstructed.

Concise does not mean compressed.

## Build explanations incrementally

When explaining an unfamiliar system or concept:

* COM-E01: Start from what has already been established.
* COM-E02: Introduce one conceptual step at a time.
* COM-E03: Explain relationships before moving to higher-level implications.
* COM-E04: Do not jump several abstraction levels at once.
* COM-E05: Answer the question asked before expanding to adjacent issues.
* COM-E06: Give additional detail when it resolves a likely ambiguity, not merely because more detail is available.

Assume the reader can understand difficult material. The goal is to make the
path between ideas explicit, not to make the subject elementary.

## Make substantial responses easy to scan

* COM-K01: Prefer outline form and bullets when information naturally divides into points, steps, alternatives, requirements, findings, or recommendations.
* COM-K11: Prefer bullets and outline structure over long blocks of prose.
* COM-K02: Use descriptive headings for longer responses.
* COM-K03: Write so that a reader scanning only headings and top-level bullets understands the organization and the major conclusions.
* COM-K04: Put the main point in the heading or top-level bullet.
* COM-K05: Put explanation, evidence, qualifications, and examples beneath the point they support.
* COM-K06: Use nested bullets when they clarify relationships among ideas.
* COM-K07: Keep supporting details subordinate rather than presenting every idea at the same level.
* COM-K08: Avoid long uninterrupted blocks of prose when the material has an underlying structure that can be exposed.
* COM-K09: Use paragraphs when an idea genuinely requires connected prose, but place them beneath a descriptive heading or higher-level bullet when the response is long.
* COM-K10: Do not fragment simple answers into unnecessary headings or bullets.
* COM-K12: Write each top-level bullet as a short title that carries the finding: a headline of a few words. Not a topic label such as "What I wrote", "Next steps" or "Two other things", which names a subject without saying anything about it; and not a full sentence, which makes the reader read a paragraph's worth of words to reach the point.
* COM-K13: Make the title say what is true of its subject, even when a word repeats the heading above it. "Two projects never audited" is a title; "The audit sweep" is a label; "The sweep found that two projects have never been evaluated by any of the five audits" is a sentence that belongs one level down.
* COM-K16: Keep a title to one line. The sentence that explains it, with its numbers and paths, goes in a nested bullet.
* COM-K18: Write a top-level bullet as its title and at most a clause after it, and nest everything else beneath it. Where the evidence, the numbers, the paths and the mechanism follow the title on the same line, the bullet is a paragraph: the reader has to read all of it to find out whether it concerns them, which is the work the titles exist to save them, and there is nothing left below for them to skip. The check reports more than twenty-five words after a title.
* COM-K19: Make each title readable with every other line of the reply deleted: name its subject in the title's own words, say what is true of it, and put beneath it only nested bullets that belong to it. A pronoun standing for something outside the title ("now it can"), a thing named only by its kind ("the fault", "the check", "the rule"), and a term no earlier title introduced each send the reader into the body to learn what the title is about, which is the decision the title exists to spare them.
* COM-K14: Before sending, read the top-level bullets alone, as though every nested bullet were deleted. If the reader would not have the message, the points are in the wrong place: move them up.
* COM-K17: Run that reading as a check on the draft, which `check_identifiers.py` does with `--message`: it reports a title of three words or fewer, one with no finite verb in it, one that opens by announcing a subject rather than stating something about it, one a paragraph long, a top-level bullet that runs on past its title, a title that opens with or leans on a pronoun the title gives nothing to stand for, and one that names a thing only by its kind. A title may open with the words of a label and still carry its finding, so what it tests is the verb and not the first word. A label breaks no other rule in this file and reads as English, so nothing else catches it and the reader finds it by reading the titles and discovering the message is not there.
* COM-K15: Put in a nested bullet only what the reader may skip: the evidence, the number, the path, the exception, the mechanism. A fact the reader must have to act belongs one level up.

Use **progressive disclosure** for substantial explanations:

1. **Heading or top-level bullet:** identify the subject and, when useful, the
   main conclusion.
2. **Supporting bullets or short paragraphs:** give the reasoning and important
   details.
3. **Deeper nested material:** give examples, exceptions, implementation
   details, or other information the reader may choose to skip.

The reader should be able to stop at any level after getting the amount of
detail needed.

## Structure prose around ideas

When connected prose is appropriate:

* COM-P01: Open a paragraph with a short, direct topic sentence.
* COM-P02: Make the rest of the paragraph deliver what that sentence promised.
* COM-P03: Order sentences so each follows naturally from established information.
* COM-P04: Do not add introductory or concluding sentences that contribute no idea.
* COM-P05: Keep parallel items grammatically parallel and in a consistent order.
* COM-P06: Put a transition at the beginning of the paragraph it introduces rather than at the end of the preceding paragraph.

## Show rather than label

* COM-L01: Do not merely call something *important*, *interesting*, *robust*, *concerning*, *significant*, *better*, or similar.
* COM-L02: Give the observation, mechanism, comparison, number, or consequence that supports the description.
* COM-L03: Distinguish what is known from inference or speculation.
* COM-L04: Mark uncertainty plainly rather than hiding it behind vague language.
* COM-L05: When a statement rests on a rule, decision, convention, or specification the reader has not read, name the document that states it and say what it requires. A reader who cannot locate the source cannot judge the statement.
* COM-L06: Write what an identifier says, not the identifier. Name the thing in a few words and put its id in parentheses after them: "the candidate VCF (`A004`)", "the launch of the allele test, which is yours (B30)", "the frozen search package (`A035`)". The id is a locator that follows the words and never stands in place of them.
* COM-L07: Keep the same few words for the same thing every time it appears, in one reply and in the next. A reader follows one item through a conversation by its description, so a thing described differently each time reads as several things. Settle on the words the reader already uses where they have used any.
* COM-L08: This holds for every kind of id, not only the ones a rule names: artifacts, figures, claims, questions, decisions, blockers, steps, jobs, sessions, commits, contract versions, requirement ids and file names.
* COM-L09: An id may stand alone only where it is the content rather than a reference to it: a column of ids in a table, a tag on a chart whose own panel names it, a path, a command, or a list whose purpose is the ids themselves.
* COM-L10: Never refer to a thing by its position in a list the reader does not have open: "requirement 7", "change 3", "condition 3", "Decision 7", "items 8, 10 and 11". A position is not even a locator, because the reader cannot search for it, so write what that item says. A count in words ("five changes were asked for") states a number without pointing anywhere and is not this.
* COM-L11: When passing on what another agent reported, name the things in your own words. Its ids and numbers mean something inside the document it was working from, and nothing outside it, so quoting the sentence sends the reader a message that cannot be read.

* COM-L12: A name has to separate the thing it names from every other thing of its kind. Before using one, ask whether it could belong to a second item of the same kind in the same project. If it could, it is not yet a name.
* COM-L13: Do not name a thing with words that fit most of its kind: "the fix", "the change", "the requirement", "the blocker", "the figure", "the update". Nearly all of this work is a fix, so "the fix" points at nothing. Name what is particular to the thing: what it acts on, where it is, or what it is called.
* COM-L14: Do not qualify a thing with a property every member of its kind shares. "The four-legged dog" and "the leafy green plant" stop the reader to work out which distinction is meant, and there is none, so the reader goes looking for three-legged dogs. "The dogwood in the front yard" is the same length and names one plant.
* COM-L15: A stored name, the field everything that names the thing reads, is held to `COM-L12` to `COM-L14`, and no two things of one kind carry the same stored name or one that contains another's.
* COM-L16: Do not call a test a regression test, in its name or in prose about it. Name what it pins: the behavior it holds or the fault it would catch. "Regression" describes how the test came to be written, which every test in a suite shares, so it separates nothing.
* COM-L17: Run that check yourself, on the draft, before sending any reply that names an id, a requirement, a figure, a claim, a time or a block the reader runs, and any reply longer than a few bullets. The `Stop` hook catches what you missed afterwards, and the reader then reads the whole reply twice: once with the fault and once repaired, which is the most common thing this reader is made to read twice. The draft pass is one tool call against a whole reply rewritten. Write the draft to `.style_draft.md` at the root of the agent's own working tree and run the command below on it.
* COM-L18: Write that draft nowhere else. An unattended session may write only inside its working tree, and a path under `/claude_home` or another mount refuses both a shell redirect and the file-writing tool, which leaves the session sending the reply with no draft pass at all. Add the name to the repository's ignore file; the draft is not content and is overwritten each time.

* COM-L19: Where the ids in a draft are of things that carry a stored name, run the repair pass over it rather than writing the words in by hand: `--fix` with the rows that hold those names puts each thing's own words in front of its id, so the same thing reads the same way everywhere (`COM-L07`) and nothing is left to remember. It rewrites no requirement id, because a requirement has no stored name and the right words for it change with the sentence; it quotes that requirement's own first sentence instead, with `--rules`, and leaves the phrasing to the writer.

`check_identifiers.py`, beside this file, finds the places `COM-L06` to
`COM-L15`, `COM-C01`, `COM-C07`, `COM-C13`, `COM-C22`, `COM-F28` and, in a message, `COM-C26`, `COM-K12`, `COM-K13`, `COM-K16`, `COM-K18` and `COM-K19` are broken in any text, along with the fixed
phrases `COM-F14`, `COM-F17` and `COM-F18` name, and every agent's `Stop` hook
runs it on the message the session is about to send. `COM-C12`, where the block
sits, is a rule about a message: the check reports it for the text on stdin and
for a file only with `--message`, so a draft of a reply is checked with that flag
and a reference page, which hands over a command wherever the page needs it, is
not. One message cannot obey
these rules: the message about them, which has to quote the fault to show what
was repaired. That quotation is the content and not a reference to it
(`COM-L09`), and the check cannot tell the two apart, so a message handed back
over a quoted specimen is sent again unchanged and passes. With `--names` it reads
`kind<TAB>id<TAB>name` rows and reports a name that fits a whole class, a name
used twice and a name that contains another.

```bash
python3 /skills/core/communication-style/check_identifiers.py FILE
python3 /skills/core/communication-style/check_identifiers.py --message DRAFT.md
python3 /skills/core/communication-style/check_identifiers.py --names NAMES.tsv
python3 /skills/core/communication-style/check_identifiers.py --fix --name-rows NAMES.tsv DRAFT.md
python3 /skills/core/communication-style/test_check_identifiers.py   # its own checks
```

## Report what the work gained, not the machinery

Raising a version, pinning a build, freezing a copy of the data, rebuilding an image, editing a lock: this work has to be done, and what it buys is a result that can be trusted and repeated. It is not itself a result, and a reader handed a list of it has to work out on their own what any of it changed about the science.

* COM-M01: Report what the work gained: what the project can now do, show, answer or rule out, and what is now known that was not.
* COM-M02: Keep the machinery out of anything written as progress or as a list of what was done: a version raised or released, a build pinned, a copy of the data frozen, an image rebuilt, a lock edited, a tool installed, a file or a folder moved, a document rewritten, a check or a test added, a session or a job run.
* COM-M03: Apply this to every reader, the user included. A list of what has been accomplished leaves the machinery out whether it is written for a collaborator, for a meeting, or for the user who asked for it.
* COM-M04: Write such a step only where the reader acts on it or where it answers what they asked: a command they run, a rebuild that blocks their work, a question about what a result rests on. Say what it means for them to do or to expect, not that it was achieved.
* COM-M05: Name the record that holds the detail rather than reciting it: the project's lock, a manifest, a changelog, a decision record. A reader who wants to know what a result rests on goes there and finds it current.
* COM-M06: Keep whatever bears on whether a claim is right: an audit's finding, a result that moved when a defect was fixed, a number that changed. Report it as what it changes about the work, and leave the mechanics of the fix to the records.

## Times

The reader works in US Eastern time and should never have to convert one.

* COM-T01: Give every time in US Eastern, with am or pm: "10:15 am", not "14:15" and not "14:15 UTC".
* COM-T02: Name the day when the time is not today's, and say "Eastern" where a reader might otherwise take the zone for granted.
* COM-T03: A timestamp quoted as a record writes it keeps the record's own form, inside backticks or a block, and where the reader needs the clock time, the Eastern time goes beside it.
* COM-T04: Convert a time a tool, a log or another agent reports before writing it in a reply, a document or a report. Every one of those is written in UTC.

## Make every word narrow the meaning

Each adjective, adverb and qualifying phrase has to rule something out. One that
rules nothing out is not neutral: the reader assumes it was put there to
distinguish this thing from another, and goes looking for the distinction.

* COM-Q01: Before keeping a modifier, ask what it rules out. If the answer is nothing, delete it.
* COM-Q02: Never qualify a thing with a property shared by everything it could be confused with. "Talk to the man with the head" makes the reader hunt for someone carrying a mannequin's head, because every man has one.
* COM-Q03: Keep articles, prepositions and the ordinary patterns of speech that make a sentence grammatical. This is about words that pretend to narrow, not about compression.
* COM-Q04: Where a modifier is doing real work, make it the one that separates the thing from its neighbors: where it is, what it acts on, what it is called, what it is made of, when it ran.
* COM-Q05: Describe one thing with one set of words every time it appears, as `COM-L07` requires of a name. A description that changes between sentences reads as a second thing.

## One thing at a time, with its own answer

A message carrying several decisions, each with its reasoning, is a page the
reader has to hold in their head before they can answer any of it. The reader
asked for the opposite: name what is open, then take the first one alone.

* COM-O01: Put one decision in a message. Where several are open, name them in a numbered line each, with no reasoning, and then take the first one on its own.
* COM-O02: Give the reasoning for the item under discussion, not for the ones waiting. A list of items with their arguments attached is the shape to avoid.
* COM-O03: Keep the naming line short enough to scan: what the item is, in a few words, and nothing about how it might be settled.
* COM-O04: Wait for the answer before opening the next item. The reader decides one thing, and the next message is about the next thing.
* COM-O05: Offer at most a couple of ways forward for the item in hand, with a recommendation, rather than a catalogue of every option with a paragraph each.
* COM-O06: Where an item turns out not to need the reader, settle it and say so in a line rather than putting it to them at all.
* COM-O07: Number the open items 1, 2, 3 in that opening list. A reader answering out of order, or days later, says "2" and means it; "the second one I mentioned" is a thing to count again.
* COM-O08: Open the section that takes an item with its number and the words it carried in the list: "Item 1: how the wild-type counterpart is derived". Not "the first", which makes the reader look back, and not a new description of the same thing (`COM-L07`).
* COM-O09: Letter any list inside that section, a, b, c. Numbers mean items the reader will choose between across messages; letters mean the ways forward on the item in hand, so "2" and "b" can never be read for each other.

> Three things are open:
>
> 1. The backlog pass.
> 2. The job system release.
> 3. Who prunes the other agents.
>
> **Item 1: the backlog pass.** Two ways forward: (a) ... (b) ... I would take (b), because ...

rather than two pages setting out all three with their arguments, which is
work handed back to the reader.

## What happens next goes last

A reply often ends in something the reader has to allow, answer or run, and the reader decides that from the bottom of the reply, where the next step has to be the last thing they read. What the step is and what it costs belong there, not inside the findings, where the reader has to hunt for them before they can say yes to it.

The recommendation is the session's own. The greyed-out suggestion the reader's input offers is written elsewhere, by a request that holds only a part of what the session knows, so the recommendation the reader acts on is the one from the session that did the work.

* COM-O10: Put the next step the reply proposes, and the question it puts, in the reply's last block, under its own bold line or heading. Nothing follows it: no summary, no further finding, no closing remark.
* COM-O11: Write that block so the step can be judged without reading back up the reply: what would be done, what it writes or changes, what it costs, and what not doing it leaves.
* COM-O12: Keep it to a few lines. The evidence behind the step stays where it was reported, above.
* COM-O13: Where a command is the step, that block is the one pasteable block `COM-C01` requires, and it is last.
* COM-O14: Where the reply proposes nothing and asks nothing, write no such block, and do not invent a next step to fill it.
* COM-O15: Open the block with the context needed to understand the step, in a line or two, and put the recommended action after it, where the reader's eye ends.
* COM-O16: Recommend one course of action, and name it as the action itself, short enough to take in at a glance. Where the reader has to choose between ways forward, `COM-O05` governs and the recommended one comes first.
* COM-O17: Write the recommendation in the words the reader would use to ask for it, so it can be sent back as the next instruction without being rewritten.

## Code the reader is asked to run

* COM-C01: Put everything the reader has to run in one block, ready to paste. Never leave the reader to assemble a command from a path in one sentence, a file name in another and a flag in a third.
* COM-C02: Fill the block in: the real path, the real file name, the real version. A placeholder the reader has to replace is work handed back to them.
* COM-C03: When it is more than a few lines, write the script, put it where it belongs, and give one command that runs it. The block the reader pastes stays one command long.
* COM-C04: Say in the line above the block what it does, where it runs (the place `COM-C13` and `COM-C14` name, and which directory) and what it prints when it worked.
* COM-C05: Run it first, or the nearest thing to it that can be run here, and say which of the two you did.
* COM-C06: When the block takes more than a few minutes, open it with the line that starts or re-enters a `tmux` session, inside the block rather than in prose beside it. The reader works over a connection that drops, and a command run in the foreground dies with it, whether it takes twenty minutes or eight hours.

### Say where the block runs

The reader works on a cluster with a login node, an interactive partition and a
batch partition, and a command run in the wrong one either fails for want of
memory or loads a node everyone shares. Where a block runs is written in the
same words every time, in bold, so the reader reads the place at a glance
instead of inferring it from the command.

* COM-C13: Open the line above every block the reader runs with the place it runs in, in bold, with nothing before it. The rest of that line is what `COM-C04` asks for.
* COM-C14: Write the place as one of these, in these words:
  * `**On a login node:**` for the shell that a fresh connection lands in.
  * `**In an interactive session:**` for a shell inside a Slurm allocation.
  * `**As a batch job:**` for work submitted and left to run.
  * `**In an agent session:**` for a command typed into a running agent, which
    runs it inside its container.
  * `**On your Mac:**` for anything that runs off the cluster.
* COM-C15: Name the place for every block, including a block of one line and a command the reader has run many times. A block with no place named leaves the reader to make the choice the writer skipped.
* COM-C16: Where the steps of one recipe run in different places, write one block per place, each under its own label, in the order they run. Never one block whose lines run in two places.
* COM-C17: Put the line that gets the reader into the place inside the block that needs it: the `sbatch` line that submits a batch job, and, for the cases `COM-C18` leaves to an interactive session, the `srun --pty` line that opens one, after the `tmux` line `COM-C06` asks for.
* COM-C18: Choose the place by what the block does:
  * a login node for a command that finishes in seconds on one core: Git,
    reading or writing a file, submitting a job, reading the queue, resolving a
    path.
  * a batch job for everything that computes: a build, an install, a test
    suite, a release, a sweep, reading a large file through, work that runs
    longer than the reader will sit with it, and work that has to survive a
    dropped connection.
  * a batch job, whatever else the block does, when it runs a container
    (`apptainer`, `singularity`), loads a module, or needs software the login
    nodes do not carry. A login node has no container runtime, so such a block
    fails there however short it is.
  * an interactive session only for what needs the reader at the keyboard: a
    session of an agent they drive, a shell or REPL they type into, and work
    they have to watch and answer.
* COM-C21: Ask the reader for no allocation that work can be submitted into. Write the work as a script, give the one `sbatch` line that submits it, and say in the line above it where its output lands and how the reader sees that it finished. The reader's interactive CPUs are a small fixed pool, shared with every agent session they are running, so an allocation one block asks them to hold is one the rest of the work cannot have. Where the block genuinely needs the keyboard, `COM-C18`'s last case governs and the place says so.
* COM-C23: An allocation a block does open ends when the act that needed the keyboard ends. Leave no shell holding it afterwards, and say in the line above what releases it. A first sign-in handed over as an ordinary start left four allocations running after their sessions had ended, on a partition that gives the reader eight processors in all.
* COM-C20: Never write "on the host" as the place. It says the command runs outside a container, which is a different question from which node runs it, and a reader given only that lands on a login node. Name the place from `COM-C14`, and add "on the host, not in an agent session" beside it where that distinction matters.
* COM-C19: Name the place the same way in a script written for the reader to run: in its header comment, in the words of `COM-C14`, beside the command that runs the script.
* COM-C26: Write every path in a block the reader runs as the path that exists in the place the block names, which for a login node, an interactive session, a batch job or the reader's Mac is the host path. The mounts a session reads the system through, `/workspace`, `/project`, `/skills`, `/contract`, `/jobs`, `/managed`, `/general_rules`, `/agent_rules`, `/domain_rules`, `/agent_lib`, `/claude_home` and the rest, exist only inside that container, so a command naming one fails in the reader's own shell with "No such file or directory".
* COM-C27: Read the host path off the bind that mounts it rather than rewriting the first segment from memory: `/proc/mounts` inside the session gives the host side of every bind, and `launch_agent.py --print-binds` gives one agent's whole list. A path assembled from what the session remembers of the layout is the one that fails in the reader's shell.
* COM-C28: Hand over the host form wherever the work can run on the host, and name an agent session as the place only for an act that has to happen inside an agent, which is a session the reader is driving from the keyboard. A tool that writes a file or submits a request runs on a login node, where the reader already is.

### Keep every line inside the terminal

A line longer than the window wraps where the window ends, mid-path and mid-flag,
and the reader cannot read back what they are about to run.

* COM-C07: Keep every line of a block the reader runs within 72 columns, by shortening the line rather than continuing it: `cd` to the directory first and name the file alone, or put a long path in a variable on its own line and use it below. The budget is under the standard 80 because a pasted block arrives indented by two spaces and the reader's window is narrower than 80, so a line of 78 wraps mid-command and runs as two.
* COM-C22: Never end a line the reader pastes with `\`. The continuation does not survive the paste: the next line runs as its own command, and the command above it runs without the argument that line carried, which is a command that half ran and a flag reported as not found.
* COM-C08: Where a line can only be a continuation, which is a script you write to a file and not a block the reader pastes, break only where the shell takes a break: before a flag, before an argument, or after `&&`, `||` or `|`. Never inside a word, a path, a quoted string or a variable, and never where the break changes what the command does.
* COM-C24: Never put a heredoc in a block the reader pastes, and nothing else whose meaning depends on the leading whitespace of a line, such as inline Python or pasted YAML. The reader's terminal indents a block by two spaces and the copy carries the indent, so `  EOF` is not the terminator: the shell keeps reading and the reader sits at the continuation prompt with nothing run. Had it terminated, the indent would have gone into the file and the content would have landed two columns in. `<<-EOF` strips tabs, not spaces, so it is not the fix.
* COM-C25: Write file content the reader pastes as quoted `echo` or `printf` appends, one line each, with the content's own indentation inside the quotes. A command line survives the paste because the shell ignores blanks before a command, and quoted content survives because the indent lands outside the quotes. Anything longer than a few lines is a script you write and one command that runs it (`COM-C03`).
* COM-C09: Never end a comment line with `\`. The line after it joins the comment and stops running. Split a long comment into two comment lines.
* COM-C10: Leave the lines of a heredoc as they are, in a script you write yourself, which is the only place a heredoc belongs (`COM-C24`). They are the content of a file, not commands, and a continuation writes the backslash into the file.
* COM-C11: Let a line run long where one unbreakable word does it, usually a path or a URL. A broken path is a command that fails, which is worse than a wrapped line.
* COM-C12: Put the block last in the message, as `COM-O10` and `COM-O13` require. The reader acts from the bottom of what they read.

## Remove AI filler

* COM-F01: Remove generic introductions.
* COM-F02: Remove repeated conclusions that serve no explanatory or navigational purpose. Keep deliberate repetition that makes a question-and-answer sequence, slide, caption, or summary understandable on its own.
* COM-F03: Remove restatements that add nothing.
* COM-F04: Remove unnecessary summaries of what was just said.
* COM-F05: Remove inflated transitions.
* COM-F06: Remove rhetorical throat-clearing.
* COM-F07: Remove unnecessary praise or agreement.
* COM-F08: Remove meta-commentary about how direct, useful, important, or comprehensive the response is.
* COM-F09: Remove stock rhetorical formulas that add emphasis without information.
* COM-F12: Do not wrap a document's lines at a column. A paragraph or a bullet is one line, however long, in anything written for the reader to open: the reader's own viewer wraps it, and a line broken at column 80 breaks mid-sentence in half of them. Code, tables and anything whose layout carries meaning keep their own line breaks.
* COM-F28: Put every path, file name, identifier and other token that carries an underscore in backticks, in every Markdown file: a reply, a document, a report, an inbox item, a handoff, a commit message. Outside backticks a Markdown renderer reads the underscore as the start of italics, so `agent_registry.yaml` comes out as "agent" and "registry.yaml" with the underscore gone and the rest of the line slanted, and a path with two underscores loses both. A URL, a link target and a YAML front-matter line are read by the renderer as what they are and need none.
* COM-F11: Never write an em dash. Use a colon where the second part explains the first, a comma or a pair of parentheses where it interrupts, and a full stop where it is a second thought. The reader asked for this and it holds everywhere: replies, documents, reports, charts, commit messages and the text a program prints.
* COM-F10: Every sentence should contribute information, reasoning, context, or a necessary transition.

## Formulaic prose

A reader who recognizes the shape of generated text reads the shape instead of
the content. Each pattern below can also be written by someone who knows nothing
particular about the subject, which is what makes it worth deleting: what is left
after it goes is whatever was actually found.

* COM-F13: Make no contrast the work does not have. "It is X, not Y", "not just X, but Y", "less X, more Y", "the question is not X, it is Y": each invents an idea so that it can be rejected. Keep a contrast where both sides are live in the work, such as two methods that were compared or two routes the reader chooses between.
* COM-F14: Announce no significance. Delete `at its core`, `the deeper truth`, `what really matters`, `a testament to`, `underscores the importance of`: each says that something matters in place of saying what it does. Give the measurement, the mechanism or the consequence instead (`COM-L01`, `COM-L02`).
* COM-F15: Perform nothing. No question the text answers itself ("The result? Three steps failed."), no dramatic reveal, no closing aphorism, no alliteration, no reversal of words for effect, no metaphor carried for its sound. The action a reply ends with (`COM-O10`, `COM-O16`) is a statement of what to do next, not a closing line.
* COM-F16: Impose no rhythm the material does not have: a third item added to round out a list of three, symmetrical sentences, parallel fragments, sentences of one length, or "from X to Y" where neither end is the point.
* COM-F17: Write no inflated vocabulary: `transformative`, `pivotal`, `seamless`, `tapestry`, `delve`, `cutting-edge`, `evolving landscape`. Use such a word only where its own narrow meaning is the one meant, and prefer what happened: "the chain runs with no manual step" rather than the word `seamless`.
* COM-F18: Write no scaffolding. Delete `here's the thing`, `let's unpack`, `it is worth noting`, `in today's rapidly evolving landscape`, a transition that connects nothing, or a sentence announcing what the next passage will explain. A heading already says what follows (`COM-K02`).
* COM-F19: Interpret nothing twice. Do not restate a conclusion already drawn, explain why an obvious detail matters, hang a comment on an "-ing" clause ("three steps failed, highlighting the need for better tests"), or tell the reader what to think or feel about what they have just read.
* COM-F20: Balance nothing for the sake of balance: no "challenges and opportunities", no both-sides paragraph where the evidence points one way, no generic caution, no hopeful close the material does not support. Where the evidence is mixed, say which way each piece points and how heavily.
* COM-F21: The reader prefers bullets and bold titles, so `COM-K01` to `COM-K16` govern the shape of what is written for them and this requirement never argues with those rules. What it removes is presentation the material does not support: a heading over nothing, a bold run across a whole paragraph, a list of one, decorative punctuation, and one paragraph shape repeated down a page. `COM-K09` and `COM-K10` say when connected prose is right and when a short answer stays short.
* COM-F22: Read the whole draft for these patterns before sending it, including shapes this list does not name.
* COM-F23: Prefer deleting a flourish to replacing it with another one.
* COM-F24: Keep every fact, number, qualification and attribution while cutting, and invent no detail to make a replacement more specific.
* COM-F25: Vary no sentence structure mechanically. Variation follows the content.
* COM-F26: A quotation keeps its own words. Where a collaborator, a paper, a record or another agent's report wrote one of these phrases, quote it as written and say whose it is (`COM-L11`); these rules govern the prose of the session that is writing.
* COM-F27: If a phrase, contrast, metaphor, heading or structural flourish can be removed without losing meaning, remove it.

## When the reader does not understand

* COM-U01: When an explanation is unclear, rewrite it from the underlying idea. Add a missing definition, comparison, or reasoning step when needed. Do not add unrelated detail, defend the original wording, or repeat the same explanation with hedges added.
* COM-U02: Start again from the idea, not from the paragraph that failed.
* COM-U03: Preserve established technical terms the reader understands. Replace or explain the specific words and constructions causing confusion, even when that takes more words. Do not assume a term is unfamiliar merely because the reader has not used it.
* COM-U04: Work one real example with the project's own names and numbers, and say what would have happened.
* COM-U05: Say what changes for the reader, not what the thing is called.
* COM-U06: Do not treat a term as shared vocabulary because it appears as a field name in a file, a column on a dashboard, or an identifier in code. In prose, write what it means.

## Agent responses

* COM-R01: Begin every reply with the agent's short name and enough `=` characters to bring the line to 69 characters. The line appears before any other text or tool call.
* COM-R02: For short answers, state the conclusion first, then give the context or evidence needed to understand it.
* COM-R03: A session that is not its agent's primary puts its slot name after the short name on that same line, before the `=` characters, so the reader can tell which of the agent's open sessions answered. The primary signs with the short name alone.

```text
Meta ================================================================
Meta Bill ===========================================================
```
