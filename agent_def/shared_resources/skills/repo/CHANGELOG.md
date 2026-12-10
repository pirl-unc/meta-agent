# Changelog

Entries before 2026-09-18 are headed by the release they belonged to. The
collection is no longer released; later entries are headed by their date.

## 2026-12-10

- `core/communication-style`: every path, file name, identifier and other token that carries an underscore goes in backticks in every Markdown file, because a renderer reads a bare underscore as italics and drops it (`COM-F28`). `check_identifiers.py` reports one outside backticks, a fenced block, a table row, a quotation, a URL, a link target, a wiki link or a front-matter line, in a message and in a document, so every agent's `Stop` hook refuses a reply that carries one; thirteen checks pin it (the user, 2026-12-10).

- `core/project-handoff`: `test_dropbox_scope.py` carries its own project list in a temporary folder instead of reading the Meta-Agent's `docs/projects.yaml` six folders above the skill, so it passes in any container. In a project manager's container that folder is not mounted, and three checks of the no-project mode failed with the hook falling back to `Metas/<machine>`, which kept the Hess manager from uploading its handoff (`GEN-K06`). One new check pins what the hook does with no list reachable: a listed project's `handoff.md` is refused. The hook itself is unchanged.

## 2026-12-08

- `core/project-handoff`: three checks in `test_dropbox_scope.py` pin the outbox a Meta session keeps for the Obsidian vault agent under `Metas/<machine>/outbox/`: an item there is created, an item is moved into `done/` beside it, and the vault agent's own outbox under `Obsidian/` is refused. The hook itself is unchanged; the checks hold the folder the two agents now exchange items through (the user, 2026-12-08).

- `core/project-handoff`: a manager in a session the user drives uploads its own handoff to Dropbox, behind the scope hook, and records the digest of what it uploaded; an unattended session uploads nothing and the Meta-Agent uploads it (`HND-U01` to `HND-U04`). The Dropbox scope hook moves here from the Meta-Agent's `.claude/hooks/` and gains `--project`, which limits writes to that project's folder and its `handoff.md`.

## 2026-12-08

- `core/machine-setup`, new: how a bootstrap session of the Meta-Agent sets up a machine that holds nothing but a clone, or recovers one whose folders were moved. The session reads what `tools/bootstrap.sh` found on the host first (`MST-R01`), asks only what the machine cannot tell it, one question per message with the detected default (`MST-R02`, `MST-A01` to `MST-A04`), writes the settings with `tools/setup_machine.py` and never by hand (`MST-W01`, `MST-W02`), proves the ordinary start before handing it over (`MST-W03`), runs the repointing tool over the whole folder on a moved machine and lists what it could not place rather than guessing (`MST-M01` to `MST-M03`), leaves the job system's machine files, the sign-ins and any new domain or project to their own procedures (`MST-N01` to `MST-N03`), and ends with the ordinary start command and the instruction to end the broad session (`MST-E01`, `MST-E02`). Written after a move of the whole folder stopped every agent for a day: the design derived every path from one settings file, and what cost the day was every place that did not use it and the absence of a start that needed none of it (the user, 2026-12-08).

## 2026-12-07

- `core/project-handoff`, new: the `handoff.md` snapshot a project manager keeps at the project root, written from the user's standing instruction of 2026-12-07. It is the one view the user has of a project between sessions, synced into their own vault, so it is a snapshot overwritten in place, under 15 lines, in an exact five-section shape (done, decided, blocked, next, paths), where done is only a named task finished, a decision recorded or a blocker removed, and activity (counts, "generated", "refactored", "cleaned up", tool or model names, time spent) never goes in. `check_handoff.py` refuses a draft that breaks the shape, the length, the activity rule, a done that is empty rather than "nothing substantive", a next entry that does not say whose it is, or a paths section outside 2 to 4 entries; the user's instruction gives that rejection to an editor agent, which the story writing domain has and the analysis domain does not, so the editor reads the draft where one exists (`HND-C03`) and the checker alone is the gate where none does. 20 expectations in `test_check_handoff.py`. The manager type rules carry the standing duty as `PM-H01` to `PM-H04`, each project's registry binds `/project/handoff.md` read-write to its manager (optional, so a start before the file exists refuses nothing), and each project's `PROJECT_RULES.md` records its vault folder name (the user, 2026-12-07).

- `communication-style`: a top-level bullet is its title and at most a clause, and everything else nests beneath it (`COM-K18`). The reader could not tell from the top-level bullets whether they needed to read the rest: each bullet carried its evidence, its numbers and its paths on the same line as its title, so reading the titles alone, which `COM-K14` asks for, left nothing to skip and the whole reply had to be read. `COM-K16`, which keeps a title to one line, was already met by every one of those bullets, and the fault sat in what followed the title. `check_identifiers.py` reports more than twenty-five words after a title in a message, counting only a line that opens with a bullet mark, so the line that says what a block does, which `COM-C04` asks for, is not reported. Four checks in `test_check_identifiers.py` hold the finding, a title followed by one clause passing, the same evidence passing once it is nested, and a block's own line passing (the user, 2026-12-07).

- `communication-style`: a title is readable with every other line of the reply deleted (`COM-K19`). The rewritten bullets met the length rule and still failed the reader: "The fault was mine", "The check could not see it, and now it can", "The writing skill now carries the rule" and "What I cannot do from here is deliver it" each name their subject by a pronoun or by its kind, so the reader had to read the body to learn what each title was about. `check_identifiers.py` reports a title that opens with a pronoun, one whose `it`, `they` or `them` has no possible antecedent among the title's own words, and a bare `the <kind>` phrase such as "the fault" or "the rule" whose next word is a verb, punctuation or a connective, while "nothing in a round parses YAML" and "the fix I would make is a check" stay unreported, the first naming a round generically after a preposition and the second naming its check in the subject. Seven checks in `test_check_identifiers.py` hold the four reported titles and the three that must pass (the user, 2026-12-07).

## 2026-11-25

- `communication-style`: prose carries the American spelling, "tumor" and not "tumour" (`COM-V15`), and words that are not ours keep the spelling their source gave them (`COM-V16`): an identifier, a column, a parameter, a file name, a value a tool writes such as LENS's `unresolved_tumour_only`, a package's own argument such as `colour` in ggplot2, a title quoted from a paper, and a collaborator's words quoted as theirs. The British spelling had spread through four projects' claims, artifact descriptions, decision records and slide documents, and nothing in the rules said which form to write. `check_identifiers.py` reports a British spelling in a message or a document, from a list of the forms whose American spelling differs and whose British one cannot be the right word: "analyses" is the plural noun in both and only the verb forms are listed, "cancelled" is left out because Slurm names a job state that way, and "grey" because R defines that colour. Seven checks in `test_check_identifiers.py` hold the reported forms, the American form passing, and the three places a British spelling stands: inside backticks, in a quoted line, and in the genus Haemophilus (the user, 2026-11-25).

- every shared skill, the general rules, the design pages and the registry: the British spellings in their own prose are now American, 43 lines in all, because the text every agent reads at the start of every session is where the spelling it writes comes from. `schedule-gantt-chart` held most of them, in its rules about the colors a chart carries. Code keeps its own identifiers, so `schedule_gantt.py` still has a local variable spelled the British way, and nothing a tool reads changed (the user, 2026-11-25).

## 2026-11-16

- `communication-style`: what is written as progress is what the work gained, and the machinery that carried it stays out (`COM-M01` to `COM-M06`). Raising a version, pinning a build, freezing a copy of the data, rebuilding an image and editing a lock have to be done and buy a result that can be trusted and repeated, but a reader handed a list of them has to work out on their own what any of it changed about the science. It holds for every reader, so a list of what has been accomplished leaves them out whether a collaborator, a meeting or the user asked for it (`COM-M03`); such a step is written only where the reader acts on it or where it answers what they asked (`COM-M04`), and the record that holds the detail, a lock, a manifest, a changelog or a decision record, is named rather than recited (`COM-M05`). What bears on whether a claim is right stays in and is reported as what it changed about the work (`COM-M06`), so nothing hides a result that moved when a defect was fixed. The cheatsheet's rule for "Recent work" (`CHT-C17`) is the same requirement for one page and is unchanged (the user, 2026-11-16).

## 2026-11-12

- `project-cheatsheet`: a sheet says which tool does each key step of the project's pipeline, in a section of its own after "Key concepts and workflow" (`CHT-C22` to `CHT-C25`). The reader is asked in a meeting what produced a result and wants to answer from the sheet rather than from the analysis. One line per step: the step in bold, then the tool as it is published and what it does there. Only the steps a named tool does and that someone asks about, since this is the tools and not the pipeline in full; a step that runs inside a workflow says so and names the workflow, because a step inside one is the workflow's to change and its outputs carry the workflow's provenance; and a version only where another version would answer differently and the project's records pin it, since a version copied onto a page nothing checks goes stale. `--init` writes the section, so a new sheet starts with it, and a project with no pipeline leaves it empty and the generator leaves the heading off (`CHT-C09`). 85 checks in `test_cheatsheet.py` (the user, 2026-11-12).

- `project-cheatsheet`: every command on a sheet is clickable, wherever it is written, and so are the words beside it (`CHT-W14`, `CHT-W15`). The reader asked for this: selecting a command with the mouse and pressing copy is the thing they do most often on these pages, and until now only a quick-reference row written as a bold label and one command carried the click, so a group with a single line written any other way came back with no click on any of its lines. Now a command in a line of prose, a bullet or a paragraph that names one command, the line of words above a fenced block, and the block itself, which copies whole, all put what they name on the clipboard; one note at the foot of the window says what was copied. A line naming two commands is clickable on each command alone, because a click on its words could mean either, and a bullet with bullets under it keeps no click of its own. A click on a link still follows the link, and a click that ends a selection the reader made by hand copies nothing. One handler on the page serves every clickable thing, so a line a project writes tomorrow is clickable with no listener of its own. 82 checks in `test_cheatsheet.py`, and `test_copy_line.js` drives the page's own script through all three answers a browser can give and the two clicks that must copy nothing (the user, 2026-11-12).

- `project-cheatsheet`: a sheet opens with the context the project starts from, before the summary (`CHT-C21`): the background a reader needs to place the work, or the collaborator's own result it is built on, because a question with nothing before it leaves the reader to remember on their own why anyone is asking it. `--init` writes that section first. A document named under `links:` is linked as its web page where it has one, so the schedule chart is the page a browser opens and not the PDF beside it (`CHT-C20`). The major steps and what counts as done stay in "Key concepts and workflow" (`CHT-C06` unchanged), which the user settled after the Hess manager asked whether the schedule chart's link had replaced them (the user, 2026-11-12).

- `project-cheatsheet`: the row of key terms is counted by its words rather than by the markup they are drawn in. `button` occurs three times in each word's button, so a page with seven terms reported twenty-one and warned from the third term on, which the Hess project's manager found within the hour and traced to the line that counts. A check holds each half: a row past the cap of eight is reported, and a row inside it is not, however much markup a word takes. 75 checks in `test_cheatsheet.py` (the Hess manager, 2026-11-12).

- `project-cheatsheet`: the row of key terms is held in the title bar, under a line. The reader asked for the words to stay in front of them wherever they have scrolled to, and for a line between the words and the portraits above them; the generator now lifts the row out of the section it is written in and draws it in the sticky header, leaving that section off the page where the terms were all it held (`CHT-C13`). About eight words is what the row holds before the first section is pushed off the screen, and a longer row is reported (`CHT-C18`). The Dotti project's own copy of the generator, which did this by lifting the row after the fact, has nothing left to do. Four more things the project managers asked for after a day of the reader editing their sheets: a portrait is cropped to head and shoulders by the writer, since the generator scales what it is given and never crops (`CHT-C19`); a document is named once under `links:`, in the form the reader opens (`CHT-C20`); a bullet opens with the shortest statement it can carry and elaborates after it (`CHT-W13`); and "Recent work" is five bullets rather than eight (`CHT-K01`), because the reader asked twice for fewer. A label and a path written without the bold that makes it a line the reader clicks is now reported, where before the page simply came back without the click, and `--init` writes the shape that draws one. Two checks hold the generator to python 3.9, which is what the login node the reader rebuilds from carries, after an annotation written in the 3.10 form ended their own rebuild in a TypeError. 74 checks in `test_cheatsheet.py` pin it (the user, 2026-11-12).

- `project-cheatsheet`: three things the reader asked for while reading their own sheet. A row of key terms carries a line above it, so the words are separated from whatever sits over them, the portraits in the title bar included. The path or command in a line the reader clicks is drawn at 11.5px against the label's 13.5, so the label leads and the path follows it. And "Recent work" holds what the project gained, what it can now do, show or answer (`CHT-C16`), with a version raised, a fault found or fixed, a file moved and every other procedural step kept out of it (`CHT-C17`): the reader opens the page to see where the work has got to, and a list of machinery hides it. `CHT-C07` is unchanged and still asks for the last session's work. 68 checks in `test_cheatsheet.py` pin it, the new one on the line over the words (the user, 2026-11-12).

- `project-cheatsheet`: a quick-reference entry is one line the reader clicks to put its command or its path on the clipboard. A run of bullets each reading ``**What it is**: `the command``` is drawn that way (`CHT-W10`), and a run with one bullet written any other way stays the ordinary list it was. The whole host path is written out in such a line however long it runs (`CHT-W11`), because the reader clicks it rather than typing it, and the 72 columns `CHT-W04` asks for still hold the blocks that are pasted by hand; a recipe of more than one command stays a block (`CHT-W12`). The page tries the browser's own clipboard call, which needs a page the browser calls secure, falls back to a hidden text box copied inside the click itself, which every browser this reader opens the page in allows, and failing both selects the command and says to press the copy key, so the line works over the cluster's file viewer and from a file opened on a Mac. `test_copy_line.js` drives the page's own script through all three answers and `test_cheatsheet.py` runs it where the image carries node and says so where it does not; 67 checks pin the generator (the user, 2026-11-12).

- `project-cheatsheet`: the cheatsheet is a web page the project shapes, not a PDF with five fixed sections. `PROJECT_CHEATSHEET.html` replaces `PROJECT_CHEATSHEET.pdf` (`CHT-L02` to `CHT-L04`, `CHT-B01`, `CHT-B05`): the title and the portraits stay at the top of the window while the page scrolls, every section collapses and which ones a reader left closed is remembered in their own browser, a list of key terms is a row of words that open their own meaning (`CHT-C13`), and the page is drawn for a dark window as well as a light one. `CHT-C11` lets a project add, rename and reorder its sections, which the five fixed ones refused: a project running on a collaborator's data has their findings to carry and nowhere to put them, so `CHT-C12` asks for them. `CHT-C14` names the project's own pages beside the title, the schedule chart first, with the host path the cluster's file viewer needs. `CHT-C01` says to quote the project's name and the generator no longer refuses an unquoted colon in it: it reads the front matter line by line and says to quote the value. The page is held short by words rather than by pixels, 1,600 of them (`CHT-K03`), with the eight recent-work bullets and six next-step bullets unchanged and keyed to those section names (`CHT-C15`); `CHT-W09` asks for one idea in a bullet and `CHT-W04` for commands inside 72 columns, which is what `COM-C07` now allows. The generator needs nothing but python3, so the reader rebuilds the page from their own shell, and it carries its pictures inside the file, so the one page opens from disk, through the file viewer or over a web server. 61 checks in `test_cheatsheet.py` pin it (the user, 2026-11-12).

- `communication-style`: a line of a block the reader runs is kept within 72 columns rather than 80 (`COM-C07`). A pasted block arrives indented by two spaces and the reader's window is narrower than the standard 80, so a line of 78 columns wrapped between the command and its redirection: the shell ran the first half, then tried to run `~/.Rprofile` as a command, and the file the line was meant to write was never written. `check_identifiers.py` carries the budget as `MAXCOL` and reports the same lines it did, at the narrower width; every case in `test_check_identifiers.py` passes unchanged, which is what shows the new budget still admits the shortened forms the file teaches (the user, 2026-11-12).

- `project-cheatsheet`: an agent that keeps no project writes one too, and a section it has nothing to say under is left off the page. `CHT-L07` puts the folder at the top of such an agent's own folder, because it has no `output/`; `CHT-L08` gives an agent whose folder is cloned on several machines one sheet per machine, in `cheatsheet/<machine>/`, since what is live, what is built and which work is addressed where differ by machine and one shared folder would have each machine overwriting the last; `CHT-L09` reads that name from `AGENT_MACHINE` and stops rather than guessing. `CHT-C09` keeps all five headings in the source and leaves an empty one off the page, named in the report, so the reader never meets a heading over nothing and the writer is still reminded at the next rewrite; `CHT-C10` says a lighter section is the answer for an agent with less to say, not an absent one. Three defects found while writing the Meta-Agent's own sheet: front matter that is not YAML printed a stack trace and now refuses with the colon that caused it named, a code span was measured without the tint drawn behind it so a path ran over the right margin, and a cheatsheet with every section empty would have rendered a title and nothing else. 44 checks in `test_cheatsheet.py` pin it (the user, 2026-11-12).

- `project-cheatsheet`: new. One narrow PDF per project, `project_manager/output/cheatsheet/PROJECT_CHEATSHEET.pdf`, in the folder the project manager already writes, that the user keeps open on the left of the screen and loads a project's mental model from in under a minute: the project's name, a picture of the collaborator whose data it is, two or three sentences of summary, the paths and commands they reach for, the project's terms and steps, what the last session finished and what is next. Two Markdown sources, because the first three sections change when the project does and the last two change every session: `what_the_project_is.md` and `where_the_work_stands.md`, with the pictures in `images/` beside them. `cheatsheet.py` renders them, measuring every line with the same font engine that draws it, so the page is 500 px wide, which is Chrome's narrowest window, and one page however long it runs. It refuses a renamed, missing, duplicated or reordered section, a picture that is not on disk, a cheatsheet with no project name, more than eight bullets of recent work, more than six next steps and a page past 3,200 px, which is what stops the document growing one true sentence at a time; it reports a command too wide for the reader to paste and a summary too long to take in. 40 checks in `test_cheatsheet.py` pin it. Where it sits is the user's decision of 2026-11-12 (`MQ140`): the manager's own output folder, beside the schedule chart, so no project needs a new bind (the user, 2026-11-12).

## 2026-11-10

- `communication-style`: a block the reader runs names the paths that exist where the block runs, which for a login node, an interactive session, a batch job or their Mac is the host path (`COM-C26` to `COM-C28`). A session sees the whole system through its own mounts, and a command handed over with one of those in it fails in the reader's shell with "No such file or directory": this one was `python3 /managed/agent_resources/jobs/tools/session.py binder-pm`, where the reader's path for that tool runs through `meta/agent_def/shared_resources/jobs`. The requirements say to read the host path off the bind that mounts it, in `/proc/mounts` or from the launcher's bind list, rather than rewriting the first segment from memory, and to hand over the host form wherever the work can run on the host, keeping an agent session as the place only for an act that needs the keyboard inside an agent. `check_identifiers.py --message` reports a path under one of twenty such mounts in a handed-over block whose place is not an agent session; a document is unaffected, because a reference page written for an agent names the agent's own paths. Three checks in `test_check_identifiers.py` pin it, and the case that pinned a pasteable block was itself written with a container path and now carries a host one (the user, 2026-11-10).

## 2026-11-09

- Every requirement in the collection is on one line (`IFM-D06`), in 13 of the 17 skill files; the other four already were. 488 requirements were joined and 18 left wrapped for a person, each because its continuation holds a nested list whose nesting carries meaning: where a block runs and how the place is chosen in `communication-style`, four in `scientific-writing`, one each in `update-readme` and `presentation-citations`, five in `scientific-presentation` and five in `scientific-slide-refinement`. No requirement's words changed, no id moved and nothing but the line breaks inside a requirement is different: `tools/rewrap_requirements.py` verifies each file against the copy in memory and restores any whose ids, order, words or other lines moved, none was refused, and an inventory of all 847 requirements in the 17 files, taken before the pass and compared after, reports no id added or gone and no words changed. A one-line change in a rule file is now exactly one requirement changed, which is what makes the promotions and demotions of the rule-tier pass readable (this agent, 2026-11-09).
- `session-digest`: a roll-up read on a machine that did not write the sessions it cites is no longer refused. The digests travel in the agent's repository and a words copy stays in the Claude home of the machine that wrote it (`SDG-W13`), so the first sleep on a second machine found that every label but its own two cited a conversation that is not there, and `check_digest.py --rollup` refused the whole page for it. Such a turn is now named in a note as one that machine could not verify and refuses nothing; a words copy that is there and lacks the turn is still a fault, and a label naming a digest that is not there still is. Two checks in `test_check_digest.py` pin both halves, and the skill says so where it names the command.

## 2026-11-07

- `communication-style`: a title that names a subject and says nothing about it is reported by the check, not left to the writer to notice (`COM-K17`). A top-level bullet reading "Why you are right" or "A side effect worth having" breaks no other rule in the file, reads as English and passes every other test, so the reader is the one who finds it, by reading the titles and discovering the message is not in them. `check_identifiers.py --message` now reports a title that opens with a label, one of three words or fewer, one with no verb in it and one a paragraph long, and lets through the bold words that say where a block runs. Thirteen checks in `test_check_identifiers.py` pin it, including the two titles the check refused on its first run and should not have: a title may open with the words of a label and still say something, so what separates them is the finite verb, and an "-ing" word is not one (the user, 2026-11-07).

## 2026-11-06

- `session-digest`: the digests live in `digests/` in the agent's own folder and the roll-up as `rollup.md` beside it, where that agent's repository tracks both, and the conversation copies and the transcripts stay in the agent's Claude home (`SDG-W13`, with `SDG-W06` and `SDG-R10` following it). Nothing regenerates a digest or a roll-up: a roll-up is rewritten at every sleep and drops its oldest settled points to stay under two pages, and both sat only in a Claude home, which is in no Git working tree, so a deletion was recoverable from an Isilon snapshot and from nothing else. `check_digest.py` finds the conversation copies beside the digests, then in the agent's Claude home under the folder named after the directory the session ran in, and takes `--words` for a copy kept anywhere else; the session-start hook looks in the agent's folder before the Claude home, so an agent that has not moved its files yet still finds them (the user, 2026-11-06, recorded as `MQ118`).

## 2026-11-05

- `evaluator-conventions`: where a check that needs a new library entry goes (`EVA-V09`). Six evaluators each carried the same rule in their own type file, identical but for their own folder name in the path, and every copy already cited the two library rules beside it. `CTX-B05`, `FIG-B04`, `RAT-B04`, `REP-B08`, `STA-B04` and `TRA-B04` are removed and this one requirement carries all of what they said: the entry goes in `lib/` in the agent's own folder with its test, never in the shared library, and `install_lib.py` copies it into the results beside the shared code (this agent, 2026-11-05).

- `session-checkouts`: release before the end of a turn rather than leaving a command to release later (`CKO-R05`). A session left two paths held across several turns because the command that would have committed and released them was waiting on a slow pass, which is the shape `CKO-H03` already forbids; the requirement names it, and the tool now ends a hold that records no job on its age, so a session that is not running keeps no path from one that is (the user, 2026-11-05).

- `session-checkouts`: a session says in its reply which paths it took and released, why it took them, and what an open hold waits on (`CKO-S01` to `CKO-S03`). The holds are a file another session reads, and without the reply naming them the user reads work that is invisible and another session reads a list of paths with no account of what they are for. The paths are named rather than counted (the user, 2026-11-05).

- `reader-clone`: its opening names both kinds of later session, because a later session of the Meta-Agent, a project manager or an analysis agent now writes that agent's folder by check-out and is not a reader (`MQ107`). Every `RDR-` requirement is preserved: each already holds for any session that is not the primary, and the one about a write outside its binds holds for both (this agent, 2026-11-05).

- `session-checkouts`: new, and linked into every agent (`CKO-T01` to `CKO-P04`). Several sessions of one agent now write that agent's folder at once, and binds cannot keep them apart, because a bind is fixed when a container starts: a session takes the paths it is about to change, with a reason, and gives them back, and a request takes every path or none so two sessions cannot deadlock. The skill says what to take, how little to hold and for how long, how a change ends in each kind of agent, and what stays with the primary: a job, a release and a project's lock. It is live in an agent whose folder has a `comms/checkouts/`, which the launcher creates at the first start of a clone that writes (the user, 2026-11-05, recorded as `MQ107`).

- `session-digest`: a reader's part of a sleep covers every session in its own slot that has no digest, not its own alone (`SDG-N06`). A slot runs many sessions and only the primary could reach their transcripts under the old wording, so a slot's earlier sessions waited for the primary while the reader that could read them sat idle; one reader read the requirement the broader way and digested the session before its own, which is the reading now written down (slot Will of this agent, 2026-11-05).

- `communication-style`: no heredoc in a block the reader pastes, and file content written as quoted appends (`COM-C24`, `COM-C25`), with the requirement on a heredoc's own lines naming where a heredoc belongs (`COM-C10`). The reader's terminal indents a block by two spaces and the copy carries the indent, so a heredoc's `EOF` is not at the start of its line: one stopgap block left the reader at the continuation prompt with nothing run, and had it terminated the indent would have gone into the lock it was appending to, two columns in. `<<-EOF` strips tabs and not spaces. A command line survives that paste, because the shell ignores blanks before a command, and quoted content survives, because the indent lands outside the quotes; the project manager that reported it measured both against a copy of its lock (the Dotti project manager, 2026-11-05).

- `session-digest`: a message the user sends while the agent is working is a turn of the conversation. Such a message reaches the transcript as an `attachment` entry of its own, carrying the words and the human origin, and as no `user` entry, so keeping the `user` and `assistant` entries alone dropped it; the interjections are the corrections `SDG-S02` asks a digest to quote, and one of them was the single citation of a reader's digest that could not be carried across when the request payload stopped being copied. Two cases pin it (this agent, 2026-11-05).

- `session-digest`: the conversation copier takes the entries that were said and no others. `write_words.py` copied every transcript entry carrying text, and since 2026-10-30 a transcript holds an `api-request-blob` entry for each request sent to the model, which carries the managed rule file, the agent's own rule file and every hook's output. The conversation of a session with two user turns came out at 136 KB with the rule files in it twice, and those entries were numbered among the turns a digest cites, so the first reply of one session stood at turn 13 with eight entries of payload before it. The copier now keeps the `user` and `assistant` entries alone: that session's conversation fell to 10.6 KB, the session before it in the same slot from 150 KB to 30 KB, and the 2026-10-30 session of the primary from 331 KB to 137 KB. Two cases pin it, and both fail on the copier as it was (slot Will of this agent, 2026-11-05).

- `instruction-file-maintenance`: each requirement is written on one line (`IFM-D06`). A requirement wrapped at a column spreads one change over several lines, so a Git diff of an instruction file no longer shows one changed line per changed requirement, and two requirements edited in one pass read as one hunk. The requirement is stated for the file being edited, which is where a wrapped requirement costs a reviewer; the skill's own 50 requirements are rewrapped to one line each in the same commit, with no requirement's wording changed, and `check_history.py` passes on the file. What is left is every other instruction file: 2,171 of the 2,915 requirements in the live rule files and shared skills are still wrapped, an agent's own rule file being that agent's to rewrap (the user, 2026-11-05).

## 2026-11-03

- `deck-input-files`: how long a piece of slide text may be, and where the measured budget is read from (`DIF-L01` to `DIF-L06`). The skill named every field a project writes and said nothing about length, while the builder neither shrinks nor clips and seven slots of a deck cannot flow onto a second slide, so a project learned a slot's limit only from a build that stopped. The budget itself stays generated: every build writes `slot_limits.yaml` beside the deck's `deck.yaml`, measured with the estimate it lays the page out with. What the requirements add is what the project cannot read off that file: the narrative column is one budget shared by the context, the methods, the panel entries, the limits and the answer, each further paragraph costing roughly 60 to 100 characters of it; the question titles both pages and has to leave the picture its height; the legend column and the narrative column divide one page between them; and a collaborators deck's reader's names for its results are most of what the audit statement slide carries when every result is open (the Dotti Presenter through its project manager, 2026-11-03).

- `deck-input-files`: where the deck inputs live in a project with one folder per agent (`DIF-W01`, `DIF-W02`). The skill named `workspace/presentations/` alone, and in that shape the inputs are in the presenter's own folder, which is where the claims validator and the shared builder now read them through the contract's `tools/paths.py`. The requirement names both shapes and points at the contract for which one a project is (the Brudno Presenter through its project manager, 2026-10-30).

## 2026-11-02

- `communication-style`: say which tree (`COM-V14`). "The tree" names nothing on its own: several folder layouts are in play at once, Git has its own working tree, and a lineage tree is a figure in the science. The reader said so in these words: "please stop refering to things as 'tree'. no idea what you mean with that. even if you mean file structure, then say which file structure!" The requirement asks for the folder by its path or its name, "a project with one folder per agent" where that layout is meant, "the Git working tree" for Git's, and "the lineage tree of" whatever it is drawn from. `check_identifiers.py` reports a determiner sitting against the word, so "the tree" and "this tree" are found while "the Git working tree" and "the directory tree under output/" pass, and every agent's `Stop` hook runs it on the message it is about to send. Six cases pin it (the user, 2026-11-02).

## 2026-11-01

- `communication-style`: `check_identifiers.py --fix` writes the words stored with a thing in front of its id, taking them from the same `kind<TAB>id<TAB>name` rows `--names` reads, and `--rules` quotes a requirement's own first sentence beside any id no stored name covers. A bare id is two thirds of every reply a `Stop` hook refuses, and the session then writes the whole reply again, so the ids that have stored words are now repaired rather than reported: the repair is recorded by the same scan that finds the id, so what is rewritten is exactly what would have been reported. A requirement id is never rewritten, because a requirement has no stored name anywhere and the right words for it change with the sentence it sits in. `COM-L19` states when to run it. Six checks pin the repair, the backticked id that must keep one pair of backticks, and the requirement index.

## 2026-10-30

- `schedule-gantt-chart`: `migrate_docs.py --write` keeps the fields an existing YAML entry has that the Markdown has no place for, matched by date and title (`carry_fields_the_markdown_cannot_hold`). The conversion built the YAML from the Markdown alone and replaced the file, so a field living only in the YAML was lost: the Brudno project lost the `short` of all 86 decisions that way on 2026-10-20, and its analysis agent carried every one back by hand, matching on date and title. The round-trip checks could not see it, because they compare the YAML with the Markdown and the Markdown has no place for the field. A field the document does state stays the document's, an entry that matches nothing is written as new, and the run says which names it carried. Three cases pin it (the Brudno analysis agent's item of 2026-10-20, found open in a frozen channel by the content sweep of 2026-10-30).

- `schedule-gantt-chart`: the chart takes the analysis tree and the schedule separately, so a manager in the one-folder-per-agent layout can draw its own schedule (`--schedule`, `schedule_path`, `project_name_of`). The generator looked for the schedule only in `schedule/` or `docs/` under the one path it was given, and read the claims, the artifacts and `docs/QUESTIONS.md` from that same folder; in the new layout the schedule is the manager's `project_manager/output/SCHEDULE.yaml` and the analysis tree is `analysis/output/`, so no one folder serves both and the Dotti manager rebuilt its chart through a scratch folder of links. The chart is written beside the schedule named, and the title's project name now comes from the folder holding `contract.lock.yaml` rather than from a workspace called `output`. Five cases pin it, including the refusal of a named schedule that is not there (the Dotti project manager, 2026-10-30).

## 2026-10-29

- `session-digest`: a conversation copy older than its transcript is written again, and the sleep covers such a session (`write_words.py`, `SDG-N02`). `write_words.py` kept any copy already there, so a session resumed after its copy was made was digested from the conversation as it stood: one session of 195 turns was digested at 43 of them, and everything settled in the other 152, including the whole move of a project into the new layout, was in no digest at all. The copier now compares the two times and rewrites a copy its transcript has outgrown; `test_write_words.py` pins that, and that a copy whose transcript has not changed is kept (the Meta-Agent, 2026-10-29).

- `communication-style`: an allocation a handed-over block opens ends when the act that needed the keyboard ends (`COM-C23`). A sign-in was handed to the reader as an ordinary interactive start, which leaves a shell holding the allocation after the agent session ends: four homes signed in that way left four allocations running, on a partition that gives the reader eight processors in all, one of them still there hours later. The line above such a block says what releases it (the user, 2026-10-29).

- `deck-input-files`: the three fields a project could name but not write (`DIF-D03`, `DIF-S10`, `DIF-S12`). `project.design`'s six keys and what each holds; `closing_level` as the words printed after "Level of claim.", which are the project's own; and `legend_cut` as a mapping keyed by `preamble` or a panel id, each holding the spans deleted from the manifest's legend, each matching its text exactly once, with an example. The Dotti analysis agent raised one item per field: the skill named each one and said nothing of its shape, and a guessed field stops the build, so it wrote none of them and the full deck stopped on the missing design block (the Dotti analysis agent, 2026-10-29).

- `communication-style`: the draft pass is the normal path, not a judgment call (`COM-L17`). It now covers any reply that names an id, a requirement, a figure, a claim, a time or a block the reader runs, and any reply longer than a few bullets, because the reader said agents commonly write their replies out twice and this is why: the `Stop` hook refuses the message and the whole reply is sent again, once with the fault and once repaired. The draft pass is one tool call against a reply rewritten (the user, 2026-10-29).

- `deck-input-files`: the slide and process files are stated exactly, from a presenter session that ran the build against a scratch copy of a project and patched each stop in turn (`DIF-S02`, `DIF-S09` to `DIF-S11`, `DIF-D04`, `DIF-P01`, `DIF-P02`, `DIF-W03`). A slide entry's required keys are named, `ctx` and `limits` among them; a panel entry is the list `[letter, question, results, answer]`, a one-panel figure's letter being empty, and an object stops the build; the title and closing slides have their own top-level keys; a story section carries `label`, `title` and `notes`; `process.json` is one object keyed by artifact ID, with `stage`, `summary`, `what`, `why`, `approach`, `because` and `cite`, and each approach follows its manifest's `method_status`. `DIF-W03` adds what the build refuses: a slide entry with a legend of its own, and an audit status word on any collaborators slide but the audit statement, which is what a typed guide line did (the presenter, 2026-10-29).

- `deck-input-files`: what a deck build reads from a figure's own files (`DIF-G01` to `DIF-G04`): the manifest's `panels` and `legend` in the shape contract 0.1.64 states, the keys of `legend.panels` being exactly the declared panel ids, the legend written for the reader in the manifest because a slide file may only delete from it, and the picture listed among the manifest's `outputs`. A project had written seven legends as one string with no panels list, which no deck can read, and the session sent to fix them found the skill described `panels` only for a slide entry (the Dotti project manager, 2026-10-29).

- `communication-style`: work the reader has to run is handed over as a batch job, not as an allocation they hold (`COM-C18`'s cases rewritten, `COM-C17` reordered, new `COM-C21`). An interactive session is now only for what needs them at the keyboard: a session of an agent they drive, a shell or REPL they type into, work they watch and answer. Everything that computes goes to `sbatch`, including a container run, a module load, a build, an install, a test suite and a release, which `COM-C18` sent to an interactive session before. The reader asked for it: "please make it so cluster agents that need me to run srun commands write them as sbatch instead so i don't have to use another interactive cpu. i'm limited to 8." `check_identifiers.py` reports a handed-over block that runs work under `srun`, or inside a shell opened with `srun --pty` or `salloc`, which every agent's `Stop` hook runs on the message it is about to send; seven cases pin it, with the exemptions: a block whose allocation only starts an agent session, an `srun` line inside a heredoc, which is the content of a job script, and a block nothing hands over (the user, 2026-10-29).

- `deck-input-files`: new skill, the files a project writes for the Scientific Presenter to build a deck from (`DIF-W01` to `DIF-F03`): where they go under `presentations/`, what `decks.json`, `slides.json` and `process.json` hold, the three audience names (`full`, `collaborators`, `figure_pack`, and nothing else), and the figure pack's shorter shape. The format was documented only in the presenter's own library, which an analysis agent cannot read, so the Dotti project wrote its full deck's inputs in the figure-pack shape with the audience named `full_record`, and the presenter rejected them: one build round lost. The skill owns the project-facing format; how a deck is drawn from it stays the presenter's (the user, 2026-10-29).

- `communication-style`: a block the reader pastes carries no line continuation (`COM-C07`, `COM-C22`, and `COM-C08` narrowed to a script written to a file). A trailing backslash does not survive the paste: the next line runs as its own command and the command above it runs without the argument that line carried, so a release ran with its answer missing and the flag came back as "command not found". `COM-C07` now asks for the line to be shortened instead, by changing directory first and naming the file alone or by putting a long path in a variable above, and `check_identifiers.py` reports a continuation in a message while leaving one in a document alone, where the block may be a script the reader saves. Three cases pin it: the continuation refused, the same command shortened passing, and a document's continuation passing (the user, 2026-10-29).

- `evaluator-conventions`: an evaluator that wants its results committed now, rather than once its session is quiet, writes its commit message into `commit_now.md` in its own request folder and the host program commits that folder on its next pass, untracking what the folder's ignore rules now cover (`EVA-W02b`). It hands nobody a Git command for its own results: a person running Git in the project is a second writer in a tree the agent is still writing. The job system's 0.2.59 is what carries the route; a project manager was giving the user a Git block to run for its own folder (the user, 2026-10-29).

## 2026-10-28

- `communication-style`: the draft the identifier check runs on goes to `.style_draft.md` at the root of the agent's own working tree, and nowhere else (`COM-L17`, `COM-L18`). `COM-L17` said "the session's scratch directory", and a batch session read that as its Claude home, where an unattended session may not write: both the shell redirect and the file-writing tool were refused there, with "Permission to use Write has been denied because Claude Code is running in don't ask mode", and the reply went out with no draft pass at all. The working tree is the one place such a session certainly writes, since it commits there, and the name goes in the repository's ignore file because the draft is not content (the Dotti analysis agent's batch session, 2026-10-28).

- `communication-style`: two cases the choice of place gets wrong on its own (`COM-C18`'s last bullet, `COM-C20`). A block that runs a container, loads a module or needs software the login nodes do not carry belongs in an interactive session however short it is, because a login node has no container runtime: the job system's release was handed over as a login-node command and it runs `apptainer exec`, which the login nodes refuse. And "on the host" is not a place: it says the command runs outside a container, which is a different question from which node runs it, so a reader given only that lands on a login node. Where the distinction matters it goes beside the place, not instead of it (the user, 2026-10-28).

- `communication-style`: every block the reader is asked to run says where it runs, in bold, on the line above it (`COM-C13` to `COM-C19`). The place is one of five, written in the same words every time: `**On a login node:**`, `**In an interactive session:**`, `**As a batch job:**`, `**In an agent session:**`, `**On your Mac:**`. With them the rest of the shape: a place named for every block, including a block of one line and a command the reader has run many times; one block per place where a recipe's steps run in different places, never one block whose lines run in two; the `srun --pty` or `sbatch` line that gets the reader into the place inside the block that needs it, beside the `tmux` line `COM-C06` already asks for; a criterion for the choice, so it is made by what the block does rather than by habit (seconds on one core on a login node, anything that computes or starts an agent in an interactive session, anything that outlives the connection as a batch job); and the same label in the header comment of a script written for the reader to run. `COM-C04` keeps its meaning and now points at those two rules for how the place is written. `check_identifiers.py` reports a handed-over block with no place named in bold above it, which every agent's `Stop` hook runs on the message it is about to send, so the rule reaches every agent with no change to any agent's own files; ten cases pin the finding and its exemptions. The reader asked for this: "all agents should systematically and prominantly indicate if code on the cluster should be on the login node or an interactive seession. i feel like its completely random" (the user, 2026-10-28).

- `communication-style`: the formulaic patterns of generated prose are named and removed (`COM-F13` to `COM-F27`), in a section of their own beside the filler rules that `COM-F01` to `COM-F12` already cover. The nine patterns: a contrast invented so that it can be rejected, a phrase that announces significance instead of giving it, rhetorical performance, a rhythm imposed on material that has none, inflated vocabulary, scaffolding, interpretation added twice, balance for its own sake, and presentation the material does not support. That last one never argues with the rules that ask for bullets and bold titles (`COM-K01` to `COM-K16`), which the reader prefers: what it removes is a heading over nothing, a bold run across a whole paragraph, a list of one, decorative punctuation, and one paragraph shape repeated down a page. With them the procedure: read the whole draft for these shapes, prefer deleting a flourish to swapping it, keep every fact and qualification while cutting, invent no detail to make a replacement specific, vary no sentence mechanically, leave a quotation in its own words, and remove anything that can go without loss of meaning. `check_identifiers.py` now reports the fixed phrases of `COM-F14`, `COM-F17` and `COM-F18`, the ones whose cliched sense is their only sense, with quotations, table rows, inline code and fenced blocks exempt; the patterns that depend on what a sentence is doing are left to the writer. Fifteen cases pin the finding and its exemptions.

- `scientific-presentation`, `scientific-slide-refinement`: the same patterns are removed from slide text, speaker notes and captions (`PRS-S06`, `SLD-S07`). A slide is where an invented contrast, an announced significance, a closing aphorism and an inflated adjective are most tempting, and an audience reading it once cannot recover the content from under them.

## 2026-10-27

- `evaluator-conventions`: the conventions no longer assume a project keeps one `workspace/` with the audit subtrees inside it. The header says a project has either shape and that `/contract/tools/paths.py` answers which, `EVA-C01` and `EVA-C02` name an evaluator's channels as its own `comms/`, at `/workspace/meta_comms/` where its repository is its tree or at the path its rule file names where its code and channels are bound, and `EVA-W01` and `EVA-W03` name the results folder in both shapes rather than a path under `workspace/`. Every requirement keeps its id and its meaning; what changed is that a path is named for both shapes instead of one. Contract 0.1.60 is what makes the second shape readable, and the first evaluator to be set up in it is the rationale audit (the user, 2026-10-27).

- `communication-style`: every line of a block the reader runs stays inside 80 columns, the standard terminal width, broken with a trailing backslash and four spaces of indent where it is longer (`COM-C07` to `COM-C11`), and the block the reader runs is the last thing in the message (`COM-C12`, which `COM-O10` and `COM-O13` already required of the reply's final block). A line wider than the window wraps mid-path and mid-flag, and the reader cannot read back what they are about to run. The breaks go only where the shell takes one, never inside a word, a path or a quoted string; a comment is split into two comment lines rather than continued, since a backslash there swallows the line below; a heredoc's lines are the content of a file and stay as they are; and a line one unbreakable path fills is left long, because a broken path is a command that fails. `COM-C03`, which said the pasted block stays one line long, now says one command long, which is what it meant and what a continuation keeps. The identifier check beside the skill reports both, with comments, heredocs, non-shell blocks and unbreakable lines exempt, and the placement finding only for a message, which is the text on stdin that the `Stop` hook checks or a file given with `--message`: a reference page hands over a command wherever the page needs it. Ten cases pin the two findings (the user, 2026-10-27, D-359).

## 2026-10-23

- `instruction-file-maintenance`: an instruction file states what to do now and nothing about how the work went before: no date, no decision-record id, no requirement signed with who asked for it or when, no account of an incident or what it cost, no chain of superseded rules, and no fact another record owns (`IFM-H01` to `IFM-H06`). `check_history.py` beside the skill reports each of those in any instruction file and exits non-zero, with backticks and fenced blocks exempt, and nine cases pin it. The history behind a rule stays in the architecture decisions, which is where it was already kept (the user, 2026-10-23, D-352).

- `communication-style`, `schedule-gantt-chart`, `reader-clone`, `session-digest`, `evaluator-conventions`: the same pass through these five, which carried dates, record ids and the incidents behind seven rules. Every requirement keeps its meaning and its id; what went is the history (D-352).

## 2026-10-21

- `communication-style`: every time given to the reader is US Eastern with am or pm, a quoted timestamp keeps the record's own form, and a time a tool or a log reports is converted before it is written (`COM-T01` to `COM-T04`). The identifier check beside the skill now refuses a UTC clock time, a bare timestamp and a 24-hour time in a sentence, with inline code, blocks, tables and quotations exempt, and eight cases pin it (the user, 2026-10-21, D-347).

- `communication-style`: the reply's final block opens with the context for the step and ends with one recommended action, named as the action and written in the words the reader would use to ask for it (`COM-O15` to `COM-O17`). The greyed-out suggestion in the reader's input is written by a separate request that holds a part of what the session knows, and the reader wants the recommendation from the session that did the work (the user, 2026-10-21, D-339).

- `communication-style`: what the reply proposes doing next, or asks, is the reply's last block, with the context needed to judge it beside it and nothing after it (`COM-O10` to `COM-O14`). The reader was having to search a page of findings for what the step meant before they could say yes to it (the user, 2026-10-21, D-336, with D-338 holding what the documentation says: a separate background request writes the greyed-out next-prompt suggestion from the conversation, so the reply's final block is what it is mostly built from, and no rule or explanation here names that mechanism).

## 2026-10-20

- `communication-style`: a session runs the identifier check on its own draft before sending a long or id-heavy reply (`COM-L17`). The `Stop` hook catches what the draft missed only after the reply has been shown, and the session then sends the whole thing again, so the reader reads it twice, once with the fault and once repaired; the user asked for that duplication to stop (the Hess project manager's outbox, 2026-10-20).

- `schedule-gantt-chart`: a step held on purpose draws the same in the page as on the printed chart, faded with "held" and what brings it back beside its name, and the page's legend carries the line that says what the fading means; and a long step name is fitted to what its hold tag and its blocker ids leave, so the two cannot be drawn over each other. Four held rows of the Hess schedule drew as ordinary rows in the page, which reads as a project working on them, and two names there were overprinted by their tags. The rule that every state these rules name is drawn in both outputs is now written down (`GAN-C13`) (the Hess project manager's outbox, 2026-10-19).

- `session-digest`: `write_words.py` descends into a named folder that holds no transcript but whose children do, instead of reporting that it wrote nothing. A sleep pass named three agents' `projects/` folders and got "wrote the conversation of 0 session(s)" with eight conversations sitting one level down, which is the silent no-op the roll-up's first instruction is about (2026-10-20).

- `schedule-gantt-chart`: `migrate_docs.py` refuses a path with no `docs/` directory under it, exit 2, instead of reporting success having read and written nothing. A rule in one project named a path that session does not mount, the command exited 0, and a session that trusted the exit status would have left the Markdown stale; its own test now covers the refusal with and without `--render` (the Hess analysis agent's outbox, 2026-10-20).

- `scientific-figure-assembly`: sentences stay out of the picture (`PFA-E06`). The image carries a short title, its axes, its key and its panel letters; a results subtitle, a source or method note and a caveat go in the legend or on the slide that carries the question and the context. The Hess project manager found a figure with a three-line results subtitle and a seven-line block of source, method and caveat text under the plot, and no rule in any shared skill it could read said not to (the Hess project manager's outbox, 2026-10-20, D-329).

- `communication-style`: a test is not called a regression test, in its name or in prose about it; it is named for what it pins, the behaviour it holds or the fault it would catch (`COM-L16`). "Regression" describes how a test came to be written, which every test in a suite shares, so it separates nothing. The reproducibility auditor had eleven test functions in one family named that way and two sentences describing them so (the user, 2026-10-20). The identifier check beside this file does not enforce it: a statistical regression is everywhere in this work, and a check on the word would refuse sentences that are correct.

- `evaluator-conventions`: a check that recomputes a standard operation lives in the auditor's own library with a test of its own, and a subject's verification script calls it and holds only what is particular to that subject (`EVA-V05` to `EVA-V08`). The occasion: the reproducibility auditor's image comparison, re-authored into a project's audit tree whenever it was needed, lost the workaround its September generation had carried in a comment and reported two visibly different pictures identical for two held-out runs running. Each auditor's library stays its own, because what the five find separately is what the adversarial runs measure, and a library check's test says what kind of error it would catch, so an error of that kind getting through points at the entry rather than at the auditor's prose (the user, 2026-10-20, D-327).

- `communication-style`: a session that is not its agent's primary puts its slot name after the short name on the opening line, before the `=` characters, and the primary signs with the short name alone (`COM-R03`, with both forms in the example). The rule was written in three places at once: this skill, the Meta-Agent's own rule file and the reader preamble the launcher generates, which cited this skill while restating it. It is stated here because the `SessionStart` style hook prints this skill into every session and the `Stop` hook enforces the line; the other two copies are gone (the user, 2026-10-20, D-322).

- `reader-clone`: the duty to say what is finished, what is queued and what needs the primary no longer cites a rule number from the reader preamble (`RDR-U01`). The preamble is text generated at each session's start, so a reader of this skill could not open what the citation pointed at, and the preamble's own copy of the duty is gone (the user, 2026-10-20, D-322).

- `session-digest`: the roll-up holds instructions and not history (`SDG-R11` to `SDG-R14`). Every point is what a session must do or must not do next time, grouped by the moment a session needs it; the incident, its dates and who said what stay in the digest the point's label names; points that end in the same instruction are merged however different the incidents were; and the page is written for the agent's own next session, compact, one line to a point. The roll-up it was read against carried a paragraph of narrative per point and repeated what a memory file, a skill or a tool already held (the user, 2026-10-20, D-323).

## 2026-10-19

- `schedule-gantt-chart`: the HTML chart draws the same boxes as the printed one and lets
  one arrow stand for every feed between a step and what a box holds, so the two drawings
  of one schedule say the same thing (`GAN-F16`, `GAN-F18`). The page had no boxes at all
  and drew an arrow to each row: 24 feeds became 24 arrows on the analysis chart, where
  the printed chart drew 12 (the user, 2026-10-19). Tracing one of those arrows lights
  every step its box holds. `Task.boxes_in` is now where both drawings ask which boxes a
  step is in, which also reads a single box name written as a plain string as one name
  rather than letter by letter, and `test_schedule_gantt.py` checks the page's boxes and
  its arrows against the printed chart's rather than by eye. `GAN-F20` is the rule the
  gap earned: the two forms are one picture, so a rule about what the chart shows is met
  twice or not at all.

- `schedule-gantt-chart`: an arrow does all of its vertical movement within the span of
  one step and runs level from there to its target, however far away it is (`GAN-A16`,
  rewritten). The slope in proportion to the distance it replaces took the drop early but
  spread it over the whole run, so two arrows crossing the same ground still crossed each
  other; arrows that finish climbing within a step lie parallel instead, each at its own
  target's height (the user, 2026-10-19). `page_gantt` keeps the step's span on the page
  it draws, so the check in `test_schedule_gantt.py` measures an arrow against the chart's
  own step rather than against a number of its own.

- `schedule-gantt-chart`, the day's rules read back against each other: `GAN-W01c` says a
  chart of an architecture draws neither what the work waits on nor what it was given,
  which is what the architecture charts now do, so `GAN-W01b` no longer carries that case
  as an example; `GAN-A07` points at `GAN-A15` for which pair of edges a backwards feed
  takes, rather than reading as a free choice; and the usage block names `--due`.

- `schedule-gantt-chart`: the ink is ordered by what carries meaning (`GAN-C12`): the feed
  arrows are darker and more solid, a section's divider is the lightest line on the page,
  and a box that holds other marks is drawn part transparent so its contents stay the
  thing the reader sees (the user, 2026-10-19).

- `schedule-gantt-chart`: an arrow to a distant row leaves more steeply than one to the
  next row, and the steepness is on the side it leaves and nowhere else: the further the
  target, the sharper the climb or drop out of the source and the longer the level run
  into the target, which arrives flat however far it came (`GAN-A16`). An arrow steep at
  both ends dives into its target and reads as coming from below it. A row can carry a second line under its name,
  the question that agent answers, in the place a step's tools take (`GAN-T22`); both
  architecture charts now say what each agent asks, read from its own rule file. A
  backwards arrow goes round whichever edge of the chart is nearer the two blocks, so a
  feed near the foot is not drawn the whole way over the top (`GAN-A15`). All at the
  user's word, 2026-10-19 (D-311).
- `schedule-gantt-chart`: a backwards arrow is routed round the outside of the chart, over
  the top when the block it feeds sits above and under the foot when it sits below, so it
  comes down into that block's own top or up into its own bottom and crosses neither a row
  nor another arrow (`GAN-A15`, rewritten the same day: counting rows was the first form
  and the reader asked for the outside route itself).
- `schedule-gantt-chart`: the chart takes the left column when nothing is drawn there, so a
  document with no inputs and no holds of its own starts at the margin (`GAN-F19`). A
  backwards arrow chooses which edges it joins by how many rows its curve would cross
  rather than by which edges are nearer, because the shortest way between two blocks runs
  through every row between them and going over the top or under the foot often crosses
  none (`GAN-A15`). Both at the user's word, 2026-10-19 (D-309).

- `schedule-gantt-chart`: a feed that crosses a box's boundary now arrives the way every
  other feed does: going forward it leaves the right side at its middle and enters the
  left side at its middle, going back it leaves the top or the bottom and enters the
  facing edge of the other. The direction is decided from the edges rather than the
  centres, so a box wider than the step it feeds is not drawn leaving its right side and
  arriving to its left (`GAN-F16`). New `GAN-D10`: `draw_after` puts a step in a later
  column without waiting for anything and without an arrow, for work that runs on
  finished work alongside others and reads none of it. The Scientific Context Review is
  the case (the user, 2026-10-19).

- `schedule-gantt-chart`: a step names the boxes it is in, outermost first, so one box can
  hold the rows of several sections while each section keeps its own heading. The agent
  architecture's analysis chart is drawn that way: one box around the analysis, the
  auditors and the reporting agents, with the auditors a box inside it (the user,
  2026-10-19; D-307).
- `schedule-gantt-chart`: a box is sized to its own contents rather than to the width of
  the chart (`GAN-F17`), and a box can hold a box, drawn a shade deeper, for a set of
  steps that is one thing to the work outside while the section around it is another
  (`GAN-F18`). A feed crossing only the inner boundary joins the inner box. The five
  auditors of the agent architecture's analysis chart are drawn this way, so the analysis
  agent hands work to them with one arrow and the Scientific Context Review takes their
  findings with one (the user, 2026-10-19; D-300).

- `session-digest`: sleep and the one roll-up. `SDG-N01` to `SDG-N09` say what a sleep is
  and who starts it: the user tells the primary to go to sleep, it digests every session
  of the agent and of every clone that has no digest and is not live, rewrites the
  roll-up and ends. `SDG-R01` to `SDG-R10` say what the roll-up is: one page for the
  agent, every point deduplicated and labelled with its digest and the turn behind it,
  nothing in it that a skill or a rule file already holds, and under two pages. `SDG-W10`
  now defers to `SDG-N04` for a session whose slot has been released. `check_digest.py
  --rollup` checks a roll-up's labels, with cases. Drafted by a reader session of the
  Meta-Agent; the scope and the trigger are the user's (D-302).

- `schedule-gantt-chart`: `--due` prints what a schedule says has come due, writing no
  chart: a hold, a question or a step that was put off until a step which is now done.
  The chart already warned about these, but it is rebuilt when a manager edits the
  schedule, which is exactly what is not happening at the moment a revisit falls due.
  The host program runs it over every managed project once a day and tells that
  project's manager (D-281).

- `schedule-gantt-chart`: a section can be drawn as one box, with `box: true` on the
  output. The section's heading names it, and a feed that crosses
  the boundary joins the box's own edge rather than a row inside it, one arrow standing
  for every feed between that step outside and that box. The box holds the marks and not
  the step names beside them, on a light tan ground. `GAN-F16`. The agent
  architecture's analysis chart is drawn this way at the user's word: the project manager
  and the Resource Audit deal with the analysis as a whole (D-300).
- `schedule-gantt-chart`: the legend carries a line only for a mark the chart draws.
  A chart with no inputs kept a key to the input diamond, and a chart with nothing held
  would have carried a key to the fading. `GAN-C11`. The subtitle says nothing about what
  the work waits on when the document records none.

- `schedule-gantt-chart`: a step can be held on purpose, with `held` saying what brings it
  back, in the same three forms a tabled blocker's `revisit` takes (a date, a step on the
  chart, or `later`). It draws faded, with "held, back at X" beside its name, and the
  legend says what the fading means where anything is held. `GAN-W14` is the rule and
  `GAN-W15` the two warnings: held until a step already reached, and held with nothing
  that can bring it back. Until now a step put off deliberately drew exactly like one
  stalled for want of a decision, and the difference lived in a sentence of the practice
  note; the Hess manager raised it on 2026-10-17 and the user said it should be drawn
  (D-275, D-299). Cases in `test_schedule_gantt.py`.

- `reader-clone`, new: how a session that is not its agent's primary works differently. It
  does every step of a request its own binds allow, including clarifying and refining the
  options, and queues for the primary only the writes it cannot make. Written by a reader
  session of the Meta-Agent after the reader had handed the primary two checks that were
  its own to do, which is the worked case at the end of it. `RDR-W01` to `RDR-W05` say what
  the reader does itself, `RDR-H01` to `RDR-H04` what it hands over and how the item reads,
  `RDR-C01` to `RDR-C05` how it catches up on a session it was not in (the primary's digest
  first, the words copy next, a raw transcript only for a detail neither holds), and
  `RDR-U01` and `RDR-U02` what it tells the user. It goes to every agent that can have a
  reader, which is all of them, rather than to the Meta-Agent alone (the user, 2026-10-19).

## 2026-10-18

- `schedule-gantt-chart`: a document can keep what the work waits on off its own chart
  with `draw_blockers: false`, and then nothing draws it: no panel beside the chart, no
  folded list on the page, no chip beside a step, no legend entry for one, no held-by row
  in a step's card. Every project's chart draws them as before, which is what they are
  for; the agent-architecture chart turned them off at the reader's word, because its four
  holds are standing acts of his rather than a worklist. `GAN-W01b` states it, and the
  generator's own cases cover both a chart that draws them and one that does not. First
  written as a switch for every chart, which was more than the reader asked for and is why
  the requirement is worded per document.

- `schedule-gantt-chart`: a stage column is 62 points wide, half the 124 it was, at the
  reader's word: the horizontal distance between steps was twice what the arrows and the
  row's tags need. The agent-roles chart came out 937 points wide instead of 1190, so a
  chart that had been wider than A3 landscape now fits inside it. One case in the
  generator's test had to grow its fixture: with columns half as wide, six extra stages no
  longer pushed the page past its floor, so the growth it checks for was invisible.

- `schedule-gantt-chart`: the generator says when a field reaches no page. The agent-roles
  chart carried a `practice` paragraph about how the chart is used, and nothing drew it: it
  had not reached a page since that document became YAML, and a sentence added to it
  tonight was lost without a word. `prose` sections are in the same position, read for the
  off-chart check and drawn nowhere. Both now warn, naming what is actually drawn, which is
  a step's or a blocker's own prose. This is the third field this tool has been caught
  reading and not drawing, after `counts_note` on 2026-10-16.

## 2026-10-17

- `communication-style`: a block that takes more than a few minutes opens with the line
  that starts or re-enters a `tmux` session, inside the block (`COM-C06`). The reader
  asked for it after reading the launch recipe for the first canine run: his connection
  to the login node drops, and a foreground command dies with it. An assembly of about 24
  minutes and a run of four to eight hours had each been handed over with the tmux line
  in the prose beside the block, or not at all. Raised by the Hess project manager, which
  had already started doing it and asked for the rule to be general.

- `session-digest`: `check_digest.py` refuses a digest whose `session:` is not the id
  the conversation copy names on its first line, accepting the short form as a prefix of
  the full one. The front matter is copied from the words file, never recalled: a digest
  written during the backlog pass carried an id that belonged to no session, and it was
  found only by comparing every digest against its conversation afterwards. The id's
  whole job is to find the transcript. Three cases in the checker's own test.

- `communication-style`: the check learned the shape the rules now ask for. Writing
  "Item 1: how the counterpart is derived" tripped the guard against a number that
  points into a list, which would have blocked every agent following `COM-O08` from its
  first reply. A label whose thing is named beside it is content, not a reference, so it
  passes; a bare "requirement 7", and an item number with no name after it, are refused
  as before. Four cases in the checker's own test.

- `communication-style`: the items are numbered and the choices are lettered. From the
  reader, on an agent that had the shape nearly right: "the intial options should have
  been numbered. then it should say item 1 not 'first' then give the same option name it
  had above. any numbering needed in the subsequent section should use a,b,c so it's not
  confused with the points above it."
  - **The opening list is numbered** (`COM-O07`), so a reader answering out of order, or
    days later, says "2" and means it.
  - **The section that takes an item opens with its number and the same words**
    (`COM-O08`), not "the first" and not a fresh description of the same thing.
  - **A list inside that section is lettered** (`COM-O09`): numbers are items, letters
    are the ways forward on the one in hand.

- `communication-style`: one thing at a time. From the reader: "I don't want to see long
  lists of options with long descriptions for each option. If there are multiple things
  we need to discuss, outline them briefly at first, and then go into the first item and
  talk about all the ins and outs of that first item, and let's decide that one ...
  getting a full page or two pages of options and all their descriptions is just too
  much."
  - **One decision to a message** (`COM-O01`), with the others named in a line each and
    no reasoning attached (`COM-O02`, `COM-O03`).
  - **The next item waits for the answer to this one** (`COM-O04`).
  - **A couple of ways forward with a recommendation, not a catalogue** (`COM-O05`), and
    an item that does not need the reader is settled rather than put to them
    (`COM-O06`).

- `session-digest`: a new skill. A session's transcript is the whole record and nobody
  reads it twice; a digest is the page a later session reads instead. From the user,
  after asking what a clone of an agent would know: "there should be an archived version
  of the full conversation ... But I also think there should be a rewording of the
  conversation to remove redundancy and give you less to search through and reduce your
  overall context budget."
  - **What a digest holds, in order** (`SDG-S01` to `SDG-S07`): the session named, what
    was asked in the user's own words, what was decided with the record that carries it,
    what changed, what was left open, and what the session got wrong.
  - **It is written from the conversation, not the machinery** (`SDG-W01`): the `words/`
    copy a transcript is reduced to, which on one real session is 29 KB of a 5.06 MB
    file.
  - **The writing is judgement and what it points at is not** (`SDG-W04`, `SDG-C01`):
    `check_digest.py` refuses a digest naming a commit that does not resolve, a decision
    id in no decisions file, a path that is not there, or missing the two sections a
    digest cannot do without. Seven cases in its own self-test.
  - **It never stands in for a decision record** (`SDG-P03`): it says a decision was
    taken and names where it lives.

- `schedule-gantt-chart`: a backwards arrow arrives from above or below. From the reader:
  "for gannt when doing a backwards arrow connect to the top or bottom of the step,
  which ever is closer, not the left or right. this helps to visually distinguish the
  arrows."
  - **It leaves the top or bottom of one block and enters the top or bottom of the
    other** (`GAN-A07`, rewritten), each at the centre of that edge, touching neither
    side, in the chart and on the page. Two blocks on one row both use their bottom and
    the curve dips under the row between them. A forward feed keeps the other way round:
    out of the right side, into the left side.
  - **Which tells it apart from every forward arrow** (`GAN-A14`), because those all
    enter a block from the left. Opacity alone had been carrying that distinction.

- `schedule-gantt-chart`: the Brudno documents are readable. Its project manager found
  three faults in one reading and a fourth the next morning: none of that project's six
  open questions reached the chart, every converted decision title opened with an em
  dash, decisions were numbered by position while the project cites its own ids, and the
  converter refused the grouped questions document outright.
  - **Questions grouped under topic headings are read** (`GAN-S22`): `### Qn.` under
    `## Topic`, in the chart's reader and in the converter. Each question carries its
    `topic`, and the Markdown view is written back grouped, at the heading level it came
    in, so nothing is flattened.
  - **A dash after the date is a separator, not the first word of the title**: the
    converter's heading pattern took only a full stop or a colon, which is how an em
    dash reached all 86 Brudno decision titles. `GAN-S13` had already named the shape.
  - **A decision keeps the id its project cites it by** (`GAN-S23`): an `id` field, or a
    `D-204.` at the front of its title, and position only where it has neither.
  - **Both documents are looked for beside the schedule and then in `docs/`**
    (`GAN-S24`), so a manager that may not write `docs/` is not pushed into keeping a
    second copy of a file it does not own.
  - **`GAN-S11` keeps the principle and loses the example**: a converter refuses rather
    than writing something that loses what the source carried. The grouped questions
    document is no longer one of those shapes.

- `schedule-gantt-chart`: a hold can be parked. Asked for by the Hess project manager
  after the reader tabled two of its holds ("let's pass on adding the viral and fusion
  arms for now. table the questions and blockers for those features for now"): a question
  could be tabled and a blocker could not, so both were drawn exactly as they had been
  the day before and the reader's decision appeared nowhere on the chart.
  - **A blocker can be tabled, with `revisit` saying what brings it back** (`GAN-W12`):
    a date, a step on the chart, or `later`. It stays a hold, because the premise stands
    and the step is still stopped, so it is neither taken care of nor withdrawn.
  - **It is drawn faded and ordered below the holds the reader can act on**, keeps its
    chip on every step it holds, and is left out of the line naming what is his to do.
  - **Two warnings** (`GAN-W13`): a `revisit` naming a step that has been reached, and
    one naming neither a step, a date nor `later`, which would park the hold for good.

- `schedule-gantt-chart`: the block every step feeds says so on its own row. From the
  reader: "the agent architecture needs to put a label before the resource agent step
  block that says 'Performance data from all steps -> '".
  - **The words are drawn in front of the block, with one arrow into it** (`GAN-A13`):
    `after_all: Performance data` draws "Performance data from all steps", and
    `after_all: true` draws "All steps". The section heading above a group of rows is
    not where a reader looks when reading one block, and this is the only block on a
    chart whose input no arrow states.
  - **The fed-by-all rule is `GAN-A12`.** It was written yesterday as a second
    `GAN-A07`, which the backwards-feed rule has held since 2026-10-14; the entry above
    names it by the id it carried for one day.

- `schedule-gantt-chart`: a quarter of a block, lists that start closed, and a step every
  step feeds. From the reader: "can we make our step block size 1/4 of what it is
  currently for both the pdf and web page", "the gantt chart web pages should, by default
  have the left side input table and blocker table collapsed", and, of the resource audit,
  "it's really something that every step feeds into. could we instead show this as the
  resources being a last step with a note before it saying 'all steps ->'".
  - **A step's block is 14 wide, a quarter of the 58 it was**, in the chart and on the
    page, and keeps its thickness. Cut to a quarter in both directions first, which the
    reader corrected the same day: "i just wanted the width of the step bars reduced."
  - **The border of an unfinished block scales with its thickness** (`GAN-F15`): a stroke
    sized for a thick bar fills a thin one, and then every step reads as done.
  - **Both lists open closed** (`GAN-N10`), and each remembers being opened by this reader.
  - **`after_all: true` puts a step past every other one** (`GAN-A07`), with no arrows and
    a heading that opens with "All steps", for work that every step feeds.
  - **A name plus a clause after a comma names another instance**, so "Rationale Audit, on
    the copy" no longer reads as a name containing another, while "Reference manifest:
    genome and annotation" still does.

- `communication-style`, `scientific-writing`, `scientific-slide-refinement`: a word that
  narrows nothing is worse than no word. From the reader: "with every added adjective
  adverb or phrase an agent should ask itself, 'does this help narrow down on meaning or
  is it just filler?'", and: if you say go and talk to the "man with the head", "i then
  have to wonder, well everyone has a head so they must not be refering to 'head' the way
  i mean it. maybe they are carrying a maniquine head?"
  - **Every modifier has to rule something out, or it goes** (`COM-Q01`), and one that
    rules nothing out is read as a distinction the reader then hunts for (`COM-Q02`).
  - **Articles and the ordinary patterns of speech stay** (`COM-Q03`): this is not
    compression. Where a modifier does work, it is the one that separates the thing from
    its neighbours (`COM-Q04`), and one thing keeps one description throughout
    (`COM-Q05`).
  - **On a sample, a step or a dataset** the same fault has its own form (`SCI-M07`): "the
    filtered counts", where every count is filtered, sends the reader looking for the
    unfiltered set.
  - **On a slide** there is no room to resolve such a word at all (`SLD-S05`), and one
    thing keeps one wording across the deck, taken from its stored name (`SLD-S06`).

- `communication-style`: a name has to separate its thing from the others of its kind,
  and code the reader runs arrives in one block. From the reader: "words like 'fix' and
  'requirement' often don't narrow things down because half the things we talk about are
  fixes", and "if an agent wants me to run a block of code it should write out the full
  code in one block and not have bits of the paths and code spread a across a paragraph."
  - **A name must separate the thing from every other of its kind** (`COM-L12`), is never
    built from the words of its class (`COM-L13`, "the fix", "the requirement"), and never
    qualifies a thing with a property every member shares (`COM-L14`, "the four-legged
    dog", which sends the reader looking for three-legged ones).
  - **A stored name is held to the same test** (`COM-L15`), and no two things of one kind
    carry the same stored name or one that contains another's.
  - **Code the reader is asked to run goes in one block**, filled in with the real paths,
    with one line above it saying what it does and where it runs, and a script where it is
    more than a few lines (`COM-C01` to `COM-C05`).
  - **`check_identifiers.py --names` reads the stored names** and reports a name that fits
    a whole class, one name on two things, and a name that reads as the start of another.
    The checker also finds a message that asks the reader to run something with no block
    to paste. Eighteen more checks in its self-test.
  - **The chart reports the same faults in a project's own names** (`GAN-T20`, `GAN-T21`),
    over its artifacts, figures, claims, questions, decisions, steps, blockers and inputs.
    On the first run: one Brudno figure whose stored name reads as the start of another's.

- `communication-style`: the ids in a message are checked before the reader gets it. From
  the reader, about a relayed line of an agent's report: "this is completely
  unterpreatble to me. i can't ever know what those numbers refer to and i'll never have
  time to look them up."
  - **A number that points into a list is its own fault** (`COM-L10`). "Requirement 7"
    and "change 3" cannot even be searched for, so the item's own words go in their
    place. A count in words is not a position.
  - **Ids do not survive a relay** (`COM-L11`). One agent passing on another's report
    names the things in its own words, because those ids mean something only inside the
    document the other agent worked from.
  - **`check_identifiers.py` finds both faults in any text**, and every agent's `Stop`
    hook now runs it on the message the session is about to send, which for an unattended
    session is the report the reader opens. A rule alone had been in front of the session
    that wrote the line above.
  - **What it leaves alone is pinned too**: an id in parentheses after the words, a path,
    a command, a table column of ids, a fenced block, a quoted line, a zero-padded step
    name, a version, a sample name, a gene or allele name such as `DLA-88`,
    `LINE-1` or `IL-2`, and an algorithm or standard such as `SHA-256` or `UTF-8`,
    each of which is what the reader calls the thing. 33 checks in
    `test_check_identifiers.py`.

- `schedule-gantt-chart`: the lists fold away. From the reader: "make the left side table
  of blockers and inputs collpsible for the gant chart."
  - **Each list is a disclosure**, so what we were given and what is blocking us open and
    fold on their own, and **the whole column folds away** with one button, leaving the
    chart the full width. The way back sits where the lists were (`GAN-N08`).
  - **The choice is remembered** between visits, and a browser that refuses to remember it
    is not an error.
  - **Every fold redraws the arrows** (`GAN-N09`), because they are measured from the
    rendered bars and a layout that moves without a redraw leaves a picture that no longer
    matches the chart.
  - The PDF is unchanged: a page that cannot respond has nothing to fold.
  - Five more checks in the chart's self-test.

- `schedule-gantt-chart`: the words a thing is called by are read, not composed. From the
  reader: "keep the name for the id stored with the id in the yaml or whatever file so
  that it's used the same way everywhere including legends and other presentation text."
  - **Each kind of thing has one field that names it**, and the chart reads it: an
    artifact's and a figure's manifest `name`, a claim's `short_name`, a question's and
    a decision's `short`, a blocker's and an input's `short`, which the schedule already
    had (`GAN-T17`, `GAN-S21`).
  - **A thing with no stored name falls back and the generator says so** (`GAN-T18`). The
    Brudno project's 49 claims have none, so that chart trims 49 statements its own way
    and the next reader will trim them differently.
  - **Two stored names for one thing is a warning** (`GAN-T19`). Six Hess artifacts are
    called one thing by their manifest and another by their README, among them the
    reference manifest, called "Reference manifest: genome, annotation, proteome, LINE-1
    anchor, DLA sequences and prediction models" in one and "Reference manifest" in the
    other.
  - **The panel keeps what the short name replaced**: a claim's statement moves to a
    `Says` row and a question's full text to an `Asks` row, so naming a thing in a few
    words loses nothing.
  - Five more checks in the chart's self-test.

- `communication-style`: an id never stands alone. From the reader: "make sure agents
  don't refer to things by their id's and expect me to know what they are. just pick a
  short set of words that describes that artifact, blocker etc and put the id in
  paranthesis when talking about it. sticking to the same or similar set of words to keep
  describing the same item would be helpful."
  - **`COM-L06` now gives the form**: a few words naming the thing, then its id in
    parentheses. It said only that an identifier follows the content, which every agent
    read as permission to write `B30` once the id had appeared somewhere.
  - **`COM-L07` keeps the words the same** for one thing, in one reply and in the next,
    so a reader follows an item through a conversation by its description.
  - **`COM-L08` lists the kinds** this covers, so no kind of id is read as exempt:
    artifacts, figures, claims, questions, decisions, blockers, steps, jobs, sessions,
    commits, contract versions, requirement ids and file names.
  - **`COM-L09` says where an id may stand alone**: where it is the content rather than
    a reference to it, which is a table column of ids, a chart tag whose panel names it,
    a path, a command, or a list of ids.

- `schedule-gantt-chart`: a traced arrow says what it joins. From the reader: "when
  hovering of the arrow and the light is highlighted, it should say what steps the line
  is connecting."
  - **The panel names both steps** the moment the arrow lights, in the same panel every
    other mark on the page uses: the step it leaves in the trace colour, then the step
    it reaches (`GAN-A11`).
  - **The browser's own tooltip is gone.** It said the same thing a second later and in
    a second place; the group keeps an `aria-label`, so a page read aloud still names
    the pair.

## 2026-10-16

- `schedule-gantt-chart`: an id has one shape, and every reader of one uses it. Found by
  the Brudno project manager, whose whole artifact set reached none of them.
  - **An artifact or figure id is two or three digits and an optional letter**, written
    once as `ART_ID` and read everywhere. `A02` and `A12c` matched no reader before, so
    that project's chart drew no tag at all; it draws 206 now.
  - **The orphan-artifact check reads the same shape**, through `artifact_dir_ids()`,
    where it read three digits and silently matched nothing in that project.
  - **A figure keeps its own title.** The directory name was matched three characters
    deep, so `F12` was given `F12c`'s title and `F14` `F14g`'s. The id now runs to the
    separator.
  - **A project id is one id.** Widening the artifact pattern made `DH82-A05` read as a
    project id and an artifact both, which the Hess chart showed at once; a lookbehind
    stops it. The Hess chart's 120 tags are unchanged, which is how that was checked.
  - Six more checks in the self-test, including the one that would have caught the
    title fault.

- `schedule-gantt-chart`: thinner bars, and an arrow a reader can trace. From the
  reader: "can we make the step boxes thinner, again to give the arrows more space.
  and on the html page as you hover over an arrow line it should turn into a birght
  color so you can see the trace."
  - **A bar is 12pt in a 25pt row**, where it was 19.8, and 10px in the HTML where it
    was 13. What the bar leaves above and below it is the lane the arrows between rows
    pass through (`GAN-F14`).
  - **Every arrow leaves and arrives at its bar's own centre**, taken from one constant
    rather than computed twice, so a change to a bar's size moves its arrows with it
    (`GAN-A08`). The chart's self-test now measures a drawn curve against the drawn
    bar it leaves.
  - **Pointing at an arrow on the page lights it** in a colour no category holds, dims
    every other arrow to a trace, marks the two steps it joins, and names them in a
    tooltip (`GAN-A09` to `GAN-A11`). An invisible 14px stroke over each thin line is
    what the pointer catches.
  - The hover behaviour needs a browser, and this image has none: what the self-test
    pins is that the page carries every part of it.

- `schedule-gantt-chart`: the ids move onto the chart, and the chart takes the width.
  From the reader: "on the gantt charts put the Artifact claim, question etc links and
  lables on the gantt chart itself, not a separate column. i want the gantt chart to
  extend to the far right of the page. also can we make gant charts wider. need more
  spcae to see the arrows."
  - **A row's tags are drawn just past its own bar**, inside the chart, instead of in a
    132pt gutter at the page's edge. A row carries a bar in one column only, so the
    rest of it is empty and the artifact, figure, claim, question and decision ids sit
    beside the work they came from. `GAN-T12` is reworded for where they go; what they
    are and where they are read from (`GAN-T13`, `GAN-T16`) is unchanged. A white
    ground under each tag keeps a feed arrow passing beneath the row off the text
    (`GAN-F12`).
  - **The chart runs to the right margin** in both forms, and the HTML table has no
    `ids` column or heading left (`GAN-F09`).
  - **The width is sized to the work like the height.** A stage column is at least
    124pt, so a chart of many stages gets a wider page rather than narrower columns:
    the agent-roles chart goes 1190 to 1436pt, the Hess chart to about 1900, the
    Brudno chart (18 stages) to about 2900. A bar is held to 58pt rather than filling
    its column, and the slack is what the arrows and the tags are drawn in
    (`GAN-F08`, `GAN-F10`).
  - **The last column is widened by what its own rows' tags need**, measured from those
    tags, because nothing stands to its right for them to run into; a column widened
    for tags no row has would be the empty edge the reader asked out (`GAN-F11`).
  - **The entry and holds sheets take the chart's width** so the PDF does not change
    size as the reader scrolls, and they split into more text columns as it grows
    rather than stretching one column across the page (`GAN-F13`).
  - Five more checks in the chart's self-test: the table has no id column, a row's
    tags are drawn in its bar's own cell and inside the plot area, and more stages
    make a wider page with every column keeping its width.

- `schedule-gantt-chart`: the given-list moved beside the chart and the counts panel
  is gone. From the reader: "Can you move the inputs for the Gantt chart to be to the
  left of the Gantt chart above the blockers. You can drop the top left panel that
  tells how many step were completed."
  - **"What we were given" is now the top of the left column**, above "What is blocking
    us", one line per input: its diamond in its own colour, its name, its source, and
    when it arrived or what holds it. Solid where it is here, open where it is not.
  - **The inputs are no longer rows of the chart.** An input is not a step and took a
    column of the order it does not belong to; what ties it to the work is the colour
    it wears on the row of every step that reads it, which is unchanged. Fourteen rows
    and a section heading leave the Hess chart, and the page is shorter for it.
  - **`GAN-N07` is replaced rather than dropped.** Its earlier form, written the same
    day, put an input's blockers in the column a step's blockers use; that column
    exists only for rows, and the inputs are no longer rows.
  - **The panel of counts is off the chart**, with `count_done()` and the `.stat`
    styles that fed it. No requirement asked for it. A document that still states
    `counts_note` now gets a warning naming where the line should go instead, rather
    than having it silently drawn nowhere.
  - **The page is sized to the taller side.** The left column can now outgrow the rows,
    so a project with many inputs and few steps still fits on the page.
  - Five more checks in the chart's self-test.

- `schedule-gantt-chart`: what a blocker holds is what waits on it, and a blocker can
  be withdrawn. Both found by the Hess project manager while answering the user's
  question about B5.
  - **A `~` feed was counted as a wait.** The weight walked the graph with
    `after_names`, which keeps a predecessor written `~Name`, while `ordering_names`
    exists for that distinction and is what the ordering uses. So the Hess chart said
    B5 held 15 steps when it held 10: figures and claims, the audit round, the
    Scientific Context Review, the analysis summary and the deck reach the canine run
    only through `~Prediction comparison`, which they read without waiting for. A
    blocker off the critical chain read as the heaviest thing on the page, which is the
    judgement the reader makes decisions from. `GAN-W10`. Against the live Hess
    schedule B5 now reads 10.
  - **A withdrawn blocker said it had been taken care of.** B6 and B7 went away because
    their premise was false, and the only state that draws a blocker as gone was
    `done`, so the key thanked someone for work nobody did. `Blocker.withdrawn` reads
    the word wherever the state writes it, including "done, withdrawn 2026-10-16" as
    the Hess document already had it, and the key, the panels and both legends say
    withdrawn. `GAN-W11`. The Hess chart says it now with no edit to the document, so
    the manager's "dropped" stopgap in those two labels can come out.
  - Eleven more checks in the chart's self-test.

- `schedule-gantt-chart`: the given-list reads like every other section, and a row
  can be recorded without being drawn. From the reader on today's Hess chart: "the
  blocks should be in the same column as in the other sections. i don't need to see
  i1 i2 i3 etc."
  - **An input's id is off its row.** It had been printed at the right edge of the
    name column, which is where every step prints what holds it, so fourteen ids sat
    in the blocker column. The colour already identifies an input on a step's row,
    and the id still keys the page's hover panel. `GAN-N06` extended.
  - **An input's blockers moved into that column**, where a step's are, instead of
    being pushed out beside the diamonds in the chart area. One page had two blocker
    columns, and the one in the given-list read as a mark. `GAN-N07`.
  - **`drawn: false` keeps a step in the document and off the chart.** The row the
    reader did not want was load-bearing: it writes `A001`, reads an input nothing
    else reads, and two steps name it in `After`. The feeds pass through it, so the
    order the reader sees is still the order the document declares, and the step keeps
    its entry in the descriptions. `GAN-S19`.
  - **An unexplained absence warns.** A step kept off the chart and named in no prose
    section is reported, since `GAN-K03` asks an absence to read as a decision.
    `GAN-S20`.
  - Five more checks in the chart's self-test, including that the order is unchanged
    by hiding a row.

- `schedule-gantt-chart`: two faults the Hess project manager reported in the
  conversion and the chart, and a third found while fixing them.
  - **The chart did not check the chain it drew.** The mark is authored in the
    document, and nothing compared it with the order the document states, so a
    chart marked twelve steps from `Run: alignment` while the step that one waits
    on, and the project with it, sat unmarked one row above. `chain_faults()` now
    reports a chain whose head waits on an unfinished step the chain leaves out,
    and marked steps that form more than one run. Run against the Hess schedule it
    names the step the manager found by eye. `GAN-S16`.
  - **The conversion checked headings, not content.** `## How the order is computed`
    is a heading the critical chain may sit under, so the section counted as
    modelled while its four bullets reached no part of the YAML and the conversion
    reported that every field read the same. The check is now on the lines, with the
    label a line opens in read where the YAML keeps it rather than demanded
    verbatim. `GAN-S14` strengthened.
  - **The YAML form had no room for the RAFT section at all**, which the same
    silence hid: the reader had asked that page out of the chart and its content
    kept in the document, which made the YAML the only copy. `raft` is now a key of
    the schema, written, read back and compared field by field like every other.
    The Hess `SCHEDULE.yaml` does not carry that section today, so its
    `SCHEDULE.md` is not yet safe to remove.
  - **Neither converter can empty the document it writes**: both writes are atomic
    now, and no view is rendered from an entryless source. `GAN-S17`, `GAN-S18`.
  - `test_migrate_schedule.py`, new: 8 checks. `test_schedule_gantt.py`: 4 more, and
    a fixture rebinding is renamed, which had been quietly handing every later check
    in that file a different schedule than the one it names.

- `schedule-gantt-chart`: `migrate_docs.py --write` emptied a live
  `docs/QUESTIONS.yaml` and then died, in the Hess project, which found it and
  regenerated the file around the tool. Three faults, not one, and the third is the
  one that did the damage.
  - The field check added earlier that day reused the name `body` as its loop
    variable, so the YAML text to be written was gone by the time the write came.
  - `open(path, "w")` empties a document before anything replaces it. Both writes
    now go to a temporary file in the same directory and are moved into place, so no
    failure can leave a document empty. `write_file()` owns that.
  - `--render` loaded an empty YAML and subscripted `None`. It now refuses to render
    a view from a YAML carrying no entries and leaves the Markdown alone.
  - `missing_lines()` is removed. Nothing called it, it would have raised if anything
    had (three names for a four-field tuple), and the full Markdown round trip
    already proves what it claimed.
  - `test_migrate_docs.py`, new: 15 checks, exercising the write path rather than the
    reading checks alone, pinning that a refused conversion leaves the existing file
    byte-identical and that no view is rendered from an empty source. Every check in
    the tool passed before it destroyed the file, which is why the test writes.
  - Verified against the live Hess documents: the fixed tool would write, byte for
    byte, the `QUESTIONS.yaml` and `DECISIONS.yaml` that are on disk (17 and 47
    entries).

- `communication-style`: added `COM-V12` and `COM-V13`. Say whose lab it is: "your lab"
  or "the Vincent lab" for the reader's own, "the Hess lab" or "the Brudno lab" for a
  collaborator's, and name a vendor, a core or an institution the same way. From the
  reader: "i don't know who agents are talking about when they say 'the lab'... this
  causes real issues when we are trying to establish who is doing what."
  `tools/validate_skills.py` fails any `SKILL.md` that uses the bare phrase and names
  the lines, ignoring a line that quotes it rather than uses it. Checked by planting
  one. The uses already in the collection are named: `download-provenance` now says the
  Vincent lab reference store.


- `schedule-gantt-chart`: three faults the Hess project manager found in the same day's
  work, all mine.
  - **A conversion dropped everything the schema did not model** (`GAN-S14`). The YAML
    had no field for the page's lead, its change record of about 35 dated entries, its
    "deliberately not on this page" list or its prose, and `migrate_schedule.py` still
    reported that every field read the same from both, because it only compared the
    fields it knew about. The parser now keeps every unmodelled section whole and in
    order under `prose`, and the converter refuses when a section of the source is in no
    part of the YAML. Proved by disabling the collector and watching it refuse.
  - **The critical chain was read only under `## The projection`** (`GAN-S15`), so a
    dateless schedule had to keep a heading promising a projection it no longer had, and
    renaming the heading dropped the chain with no warning. It is read under any of four
    headings now, and a document that states no chain is warned about.
  - **The page is written beside the PDF every time** (`GAN-S03` extended), rather than
    when whoever runs the generator remembers the flag.


- `schedule-gantt-chart`: the arrows are out of the legend (`GAN-C10`). An arrow from
  one step to another needs no key, and the two entries were spending legend lines on
  the one mark a reader never has to be told about. From the reader: "I don't need the
  arrows to be in the legend for any Gantt chart." `GAN-C10` is added; nothing was
  removed.

- `schedule-gantt-chart`: every artifact, figure, claim, question and decision id on a
  row now has the panel a blocker has (`GAN-T16`), read from the project's own records:
  an artifact's README heading, a claim's statement with its status and kind, a
  question's state and who it was asked of and when it is to be revisited, a decision's
  date and what was decided. On the Hess chart that is 102 ids a reader can hover.
- `schedule-gantt-chart`: those ids are drawn as tags at the far right of the chart, in
  the same small bold monospace a `B#` uses, rather than in a column with a heading of
  its own (`GAN-T12` modified). From the reader: "the ids for artifacts, questions etc
  should not be in their own column but listed on the chart with the steps the same way
  the blocking id's were, only they should go to the far right". `GAN-T16` is added;
  nothing was removed.

- `schedule-gantt-chart`: every artifact, figure, claim, question and decision id on a
  row now has the panel a blocker has (`GAN-T16`), read from the project's own records:
  an artifact's README heading, a claim's statement with its status and kind, a
  question's state and who it was asked of and when it is to be revisited, a decision's
  date and what was decided. On the Hess chart that is 102 ids a reader can hover.
- `schedule-gantt-chart`: those ids are drawn as tags at the far right of the chart, in
  the same small bold monospace a `B#` uses, rather than in a column with a heading of
  its own (`GAN-T12` modified). From the reader: "the ids for artifacts, questions etc
  should not be in their own column but listed on the chart with the steps the same way
  the blocking id's were, only they should go to the far right". `GAN-T16` is added;
  nothing was removed.

- `schedule-gantt-chart`: `migrate_docs.py` proves a conversion by rendering the source
  back from the YAML and comparing it with the file on disk (`GAN-S13`). That check
  caught two shapes the first schema would have dropped without a word: decision entries
  carrying a fifth labelled paragraph beyond question, decision, rationale and
  consequence, and two projects separating a heading's date from its title with a dash
  where the third uses a full stop. Both are now carried.
- `schedule-gantt-chart`: the Markdown stays, as the generated view (`GAN-S12`). One
  project cites `DECISIONS.md` by path in 1,681 files, so renaming it was never worth
  what it would cost; `--render` writes it from the YAML instead, and convert then
  render reproduces all three projects' files byte for byte.

- `schedule-gantt-chart`: `migrate_docs.py` converts a project's `QUESTIONS.md` and
  `DECISIONS.md` to YAML and proves each conversion: every field read back from the
  YAML, and every non-blank line of the source carried into some field. A decisions
  file is a schema with prose in it, so each of its four labelled paragraphs becomes a
  field; a questions file is structured at the head of each entry and free below it, so
  the head becomes fields and the body is kept whole and verbatim in `note`. `GAN-S07`
  names it, and `GAN-S11` says a converter that refuses is doing its job: two of the
  three projects group their questions by topic rather than numbering them per entry,
  and the tool says so rather than flattening them. Dry run today: Hess 17 questions and
  47 decisions convert cleanly, Brudno 86 decisions, Binder 11. Nothing was removed.

- `communication-style`: added `COM-F11`. Never write an em dash: a colon where the
  second part explains the first, a comma or parentheses where it interrupts, a full
  stop where it is a second thought. It holds for replies, documents, reports, charts,
  commit messages and the text a program prints. From the reader, through the new notes
  channel: "I don't ever want to see you or any other agent produce an em dash on
  anything ever."
- `tools/validate_skills.py` fails any `SKILL.md` that contains one, and names the
  lines. Every agent loads these files and writes the way they are written, so the rule
  could not live only in prose. Checked by planting one and seeing it reported.
- The em dashes already in the collection are gone: two in `presentation-citations`,
  five in `schedule-gantt-chart`, and twenty in the chart generator's own output
  strings, so no chart prints one. The dashes the parsers *read* stay, because a
  document may still contain one in a cell that means "empty".

- `schedule-gantt-chart`: four changes to every chart, from the reader.
  - **What holds a step takes the column beside its name** (`GAN-B06`), and the column
    that said who runs it is gone: the legend already carries the performer, by colour.
    The duplicate tags beside the bar go with it, so one fact is in one place.
  - **The critical chain is a red rule beside its steps** (`GAN-C08`), and the sentence
    describing it at the foot of the page is gone. A sentence about which work is on the
    chain cannot be checked; the rule is drawn from the rows the document marks.
  - **Red left the categorical set to make that possible** (`GAN-C09`), replaced by plum
    `#8e3b73`. Validated with CIEDE2000 under normal vision and both common
    dichromacies: the worst pair in the eight improves from 7.3 (orange/red) to 9.4
    (orange/yellow), so the swap makes the categories easier to tell apart, not harder.
  - **A role that does the same work in two settings is drawn twice** (`GAN-R05`), with
    the setting in the row's name.
  - From the reader: "move the blocker id's to replace the column next to the step
    names... you can drop the critical chain descirption at the bottom. let's indiact the
    critical chain with a red vertical bar next to that set ot steps", and "let's show
    the aduditro twice". `GAN-B06`, `GAN-C08`, `GAN-C09` and `GAN-R05` are added; nothing
    was modified or removed.

- `schedule-gantt-chart`: the blocking list is ordered by what each blocker blocks,
  heaviest first, and each row says how many unfinished steps wait on it (`GAN-W07`).
  The weight is computed from the dependencies: the steps a blocker holds, everything
  unfinished downstream of them, and the longest chain through them. On the Hess
  schedule it put `B6` first at 15 of the 21 remaining steps and `B5` second at 14 —
  and the document's own prose said `B5` was "not on the chain either", which is the
  argument for computing it. From the reader: "can we rank them based on how they block
  the critical path".
- `schedule-gantt-chart`: a question can be tabled (`GAN-W08`): with no trigger, until a
  date, or until a named step is reached, written as `revisit:`. A question tabled on
  purpose stops raising the open-and-on-no-blocker warning, and two new warnings take its
  place (`GAN-W09`): one when the step it waits for has been reached, and one when it is
  tabled until something that is neither a step nor a date, which nothing would ever
  bring back. From the reader: "we can also add a varible the the questions to table the
  question for later or revisit once a step is reached".
- `schedule-gantt-chart`: the project's questions and decisions are YAML too (`GAN-S09`,
  `GAN-S10`). The generator reads `QUESTIONS.yaml` in preference to `QUESTIONS.md`. The
  reader's own argument for it: they are already highly ordered — 47 Hess decisions
  carrying 188 labelled fields, almost exactly four each. Nothing was removed.

- `schedule-gantt-chart`: the input diamonds sat **above** the step's bar on the page
  rather than beside it. `.bar` is a block, so an inline diamond before it stacked. The
  diamonds are now anchored to the bar's left edge and overflow into the empty cell to
  its left, as they already did in the PDF. From the reader: "the inputs should go on the
  same line as the step box not above it". No rule changed; the page did.
- `schedule-gantt-chart`: the context rule is sharper, because it came back wrong three
  times. `GAN-T08` now says the problem comes **before any words about what the step
  does**; `GAN-T14` says a problem is a difficulty in the world — something not true yet,
  not trustworthy, disagreeing or unknown — and that a sentence naming the step, its
  output or its method is not one; `GAN-T15` keeps what the step does in the
  transformation. A worked pair shows a real context that failed and the problem behind
  it, with the mechanical test: if the first sentence would still be true after the step
  ran, it is not the problem. From the reader: "before it says what the step does it
  first needs to set up the problem that this step resolves". `GAN-T08` is modified;
  `GAN-T14` and `GAN-T15` are added. Nothing was removed.

- `schedule-gantt-chart`: each row now carries, on the right of the chart, the ids it is
  tied to — the artifacts and figures it produced, the claims that rest on it, and the
  questions, decisions and tabled items that shaped it (`GAN-T12`). They are read from the
  step's own prose, which already names them, rather than kept a second time beside it
  (`GAN-T13`). `GAN-K07` adds the check the reader asked for: every artifact the project
  holds belongs to a step, and the generator warns about one that no step names. It found
  `A012` in the Hess project on its first run. From the reader: "every artifact should
  correspond to a step on the gantt chart. put that artifact number on the right of the
  chart. also on the right side of the chart put any ids for decisions, tabled items or
  questions related to that step". Nothing was removed.

- `schedule-gantt-chart`: the schedule is YAML (`GAN-S06`). A step is a mapping, its parts
  are keys and what it waits for is a list, so a name holding a comma, a line wrapping
  onto bold markup and an absent date column stop being cases a parser must survive —
  each was a defect in the week before, and one lost a step's numbers without a word.
  `migrate_schedule.py` converts a Markdown schedule and proves it, parsing both forms and
  comparing every field of every row before writing (`GAN-S07`); the agent-roles chart
  came out byte-identical from both. `GAN-S08` requires a unique name per row: the
  conversion refused the Hess schedule because two description blocks shared one name and
  the Markdown parser had been merging their parts invisibly, and the generator now warns
  about that in either form. The Markdown form is still read, so each project converts
  when its own manager does it. From the reader: "would it be easier to store schedule
  data in a yaml file instead of markdown?" Recorded as D-245. Nothing was removed.

- `schedule-gantt-chart`: three readability changes the reader asked for, and the input
  arrows redrawn.
  - **The chart names the programs the project pins, not the language or its libraries**
    (`GAN-T11`). The set comes from `contract.lock.yaml`, so nobody keeps a list of R
    packages by hand; without a lock the older filter still applies. From the reader:
    "there's no need to list the packages or to say R for project scripts". A step whose
    only tool is the language now shows nothing on its row, while its `Tools:` sentence
    still says so.
  - **Room under the step's name for the tool line.** At a row height of 21 the tool text
    sat 1.8pt above the row rule and clipped; the row is 25 and the name sits higher.
    From the reader: "there's not quite enough room where the tools are listed".
  - **No vertical rule per column in the PDF.** The column numbers carry the axis. From
    the reader: "the pdf gantt chart should remove the vertical grid lines".
  - **An input is drawn on the row of each step that reads it**, as a diamond in the
    input's own colour with a short arrow into the step (`GAN-N03` modified, `GAN-N06`
    added). The arrows that ran from the given-list across the chart are gone: they
    crossed every row between. From the reader: "Drawing an arrow from the input to the
    step makes a real mess... no need for a legend for the inputs."
  - `GAN-N03` is modified; `GAN-N06` and `GAN-T11` are added. Nothing was removed.

- `schedule-gantt-chart`: a wrapped description line that begins with bold markup is a
  continuation, not a new bullet. The parser tested for a bare `*`, so such a line was
  dropped without a warning, and the Hess scoring step lost the two counts it reported.
  Found and worked around by the Hess project manager, which reflowed three descriptions
  rather than change the shared program.
- `schedule-gantt-chart`: `--project <name>` names the project in the chart's title. The
  name is taken from the directory above the workspace, which in a project manager's
  mounts is literally `project`, so every manager's chart was titled "project". The
  generator now also warns when that is what the title would say. Found by the Hess
  project manager, which worked around it with a renamed link.

- `schedule-gantt-chart`: a schedule may now carry no dates at all. Added `GAN-D08`
  (track steps by default; add dates only where someone outside was promised one) and
  `GAN-D09` (a dateless schedule leaves the `Start`, `End` and `Days` columns out rather
  than filling them with nominal values, and carries no projection block). `parse_date`
  returns nothing for an absent cell while still rejecting a typo, and every place a date
  was printed now survives its absence. From the reader, through the Hess project
  manager: "it will mostly be keeping track of steps and keeping things moving", and "for
  most of my lab work, I just want steps". Recorded as D-244. No existing requirement was
  modified or removed.

- `schedule-gantt-chart`: a feed that runs backwards is drawn as a loop under the rows
  instead of being dropped. Both the page and the PDF skipped every pair whose target sat
  left of its source, silently, so the feedback that corrects a system could not be drawn
  at all. Added `GAN-A07` for it, and `GAN-A06` for `~Name` in the `After` cell: a feed
  that is read but not waited for, which draws the arrow and leaves the order alone. From
  the reader: "it's OK to have them loop back". Also added `GAN-T10` — a row standing for
  something named carries its name and lets the panel say what it does; from the reader:
  "you should name the agents instead of just describing them". The legend gained the
  backward arrow. No existing requirement was modified or removed.

- `schedule-gantt-chart`: the program no longer carries one project's vocabulary. The
  document names its own performers in a `## The performers` table and the eight
  validated hues are dealt to them in that order (`GAN-C01`), so a chart of something
  other than that project's schedule is not forced into "Hess lab" and "Duke" or into
  grey; absent the table, the built-in categories apply unchanged. The chart's heading
  comes from the document's own H1, which leaves a project's schedule reading exactly as
  before. The counts panel shows a count only where the thing it counts exists, and its
  note is the document's `**What the counts leave out.**` rather than a sentence about a
  package freeze. The sentence naming the reader's blockers no longer asserts that each
  is a day's thought or one email. The note also wraps inside its panel: drawn as one
  unwrapped line it ran across the column beside it as soon as a document wrote a
  sentence. Found by drawing the agent architecture in this format.

- `schedule-gantt-chart`: the input diamonds were never measured when the arrows were
  drawn. `drawFeeds()` collected `.bar[data-step]`, and an input's mark is a diamond, so
  every input-to-step pair was in the page and silently skipped by the `if (!a || !b)`
  guard. It now measures every `[data-step]` mark, and two expectations pin it. From the
  reader: "the inputs don't connect to the steps below". `GAN-N03` already required those
  arrows; no rule changed, the program did.
- `schedule-gantt-chart`: a step's panel is now fixed at five parts and nothing else.
  `GAN-T01` is modified: it still names five things, but they are the title, the context,
  the input, the transformation and the output, with the tools folded into the
  transformation rather than standing as a part of their own. Added `GAN-T07` (those five
  are the whole panel; the state, the order, what it waits on, who runs it and a tool's
  version stay on the chart), `GAN-T08` (write the context as the problem the step solves,
  not a restatement of its name) and `GAN-T09` (call them input and output, not reads and
  writes). From the reader: "the popover context isn't very clear. it should briefly set
  up the problem that this step will solve", and "title, context describing the problem,
  input (not read), transformation including what tools were used for what, output (not
  write). that's it". The generator maps the labels a document writes today, warns about a
  step short of a part, and warns about a label the panel cannot show rather than dropping
  it in silence.
- `schedule-gantt-chart`: added `GAN-G01` — every word of the schedule and the chart is
  written under the `communication-style` skill. From the reader: "make sure the
  conversation skill is in effect for the writing. pls add that as a rule to the gantt
  chart skill."

- `communication-style`: added `COM-L05` (when a statement rests on a rule, decision,
  convention or specification the reader has not read, name the document that states it
  and say what it requires) and `COM-L06` (write what an identifier says, not the
  identifier; an ID, decision number, job name or file name follows the content as a
  locator and never stands in place of it), both under **Show rather than label**; and
  `COM-S11` (when more than one agent, file, document or component is under discussion,
  name the one you mean) under **Make sentences easy to parse**. From the reader: "no
  idea what you are referring to", about the sentence "The agent's own rule wants three
  completed runs behind any setting" — three agents were under discussion, the rule was
  `RES-C03` in the Resource Audit's `CLAUDE.md`, and the reply named neither. No existing
  requirement was modified or removed.

- `schedule-gantt-chart`: the generator, `schedule_gantt.py`, and its self-test now ship
  inside the skill, at `/skills/core/schedule-gantt-chart/`. They were in the Meta-Agent's
  own `tools/`, which no other agent binds, and the project managers draw their own
  projects' charts, so the program moves next to the rules it implements. A non-normative
  section, **The generator ships with this skill**, says how to run it and what its
  warnings mean. No requirement was added, modified or removed.

- `schedule-gantt-chart`: added the section **What a step says** — `GAN-T01` (a step says
  its context, what it reads, the transformation it performs, which tools and what each
  did, and what it writes), `GAN-T02` (the tools are named on the chart itself, not only
  in a description), `GAN-T03` (name each tool's role, not only its name), `GAN-T04` (say
  in words when a step uses no tool), `GAN-T05` (never write a tool's version in the
  schedule; read it from the record of what ran) and `GAN-T06` (keep versions off the
  chart's rows). From the reader: "gantt steps should name the tools they use as
  prominently as possible", then "please don't put the version for the tool name on the
  gantt charts". No existing requirement was modified or removed.
- `schedule-gantt-chart`: added the section **Inputs are a third kind** — `GAN-N01` to
  `GAN-N05` (the project's inputs go on the chart, in a form that is neither a task's nor
  a blocker's, naming the steps that read each one and drawing an arrow to them; an input
  that has not arrived stays in the same list with the blocker holding it named; each one
  says where it came from and when it arrived). From the reader: "can we show prep or
  inventory of inputs and connect those input to where they are used". Drawing them
  exposed eight finished steps that were on no row at all, which `GAN-K04` now catches.
  No existing requirement was modified or removed.
- `schedule-gantt-chart`: added the section **Draw the dependencies, do not only declare
  them** — `GAN-A01` to `GAN-A05` (an arrow from each step to the step that reads its
  output; only the feeds the document declares; a predecessor named exactly, with the
  generator warning about every name it cannot resolve; the arrows measured from the
  rendered marks; and a decision that changes what a step reads changes the dependency in
  the same edit). From the reader: "is there a way to show when the output from one step
  feed into anther". Nine references were shorthand and resolved to nothing, five of them
  the critical chain's own links; and a decision recorded in three places still left the
  dependency saying the opposite, which the reader caught by reading the new arrows. No
  existing requirement was modified or removed.
- `schedule-gantt-chart`: added `GAN-E06` (draw no glyph the renderer's font cannot draw)
  and `GAN-E07` (no second mark for a state the fill already carries). From the reader, on
  the check mark that drew as a blank gap: "the cehcks aren't visiabler in the gantt
  chart... just don't put any check there. filling in the step is enough". No existing
  requirement was modified or removed.
- `schedule-gantt-chart`: added `GAN-K04` (check what the project produced against what
  the chart draws, and treat anything produced that no row accounts for as a missing row),
  `GAN-K05` (one chart per schedule; delete a second drawing rather than maintain both)
  and `GAN-K06` (write a rule down when the chart teaches it, in the same sitting). The
  third came from the reader asking "any more rules we can add to the gantt chart skill?
  have you been adding them as we go?" — they had not been. No existing requirement was
  modified or removed.

## 2026-10-15

- `schedule-gantt-chart`: added `GAN-F06` (finished work goes on the chart as its own
  outputs, not only as a count) and `GAN-F07` (size the page to the work; when a
  readable row will not fit, the page gets taller, and the height is computed from the
  same row height the drawing uses). From the reader, on a chart that opened at the
  remaining work: "what have we been doing all this time if that doesn't go on there?"
  The second came from the first: four more outputs did not fit, and an estimate that
  assumed one row height while the drawing chose another ran the last row into the
  legend. No existing requirement was modified or removed.
- `schedule-gantt-chart`: added `GAN-D07` (a preparation task is scheduled against the
  thing it prepares for, not at the earliest date it could start). From the reader, on
  finding the work that makes an analysis auditable scheduled six weeks before the audit
  it prepares for: "that's when we need to audit, not before". No existing requirement
  was modified or removed.
- `schedule-gantt-chart`: added `GAN-C06` and `GAN-C07` (a state shown in colour is
  taken out of the categorical set and given a second, non-colour signal) and `GAN-R04`
  (ask for a run's stage list even when an open question looks as though it blocks it).
  All three come from the same afternoon: a reader asked for green to mean "taken care
  of" while green was still a performer's colour and sat within colour-blind reach of
  two others, and the RAFT assistant reported that a LENS run's stage list does not
  depend on the question that had looked like its blocker. No existing requirement was
  modified or removed.
- `schedule-gantt-chart`: new skill, in `core/`. Written from the Hess project's
  schedule and the chart generated from it, after a working session in which the reader
  rejected four successive versions. Every requirement comes from a chart that was wrong
  in practice, and the supporting prose names the failure behind each section.
  - `GAN-S01` to `GAN-S05`: the document owns the schedule, the chart is generated from
    it and never edited, and a finished task is marked rather than deleted.
  - `GAN-W01` to `GAN-W06`: everything the work waits on appears on the chart, whether
    or not it holds a task today, and `GAN-W06` makes the generator warn when an item
    the project records as open has no entry. This is the section that matters most: a
    calling rule sat undecided inside a task's description, the chart drew the task as
    ready, and a sweep for the same shape found five more, two of them holding a task on
    the critical path.
  - `GAN-B01` to `GAN-B05`: a blocker and a task are different kinds and are not drawn
    alike; a blocker shows on the task it holds, with a short label on the chart and the
    sentence in the key.
  - `GAN-E01` to `GAN-E05`: one mark, one meaning. Fill means done or not done; an
    emphasis does not get a second encoding; an encoding the reader cannot interpret is
    removed rather than re-explained.
  - `GAN-C01` to `GAN-C05`: categorical colour is assigned in a fixed order, validated
    with a tool rather than by eye, checked on the pairs that sit next to each other in
    the rendering, and never the only carrier of identity.
  - `GAN-D01` to `GAN-D06`: dates are computed, a wrong dependency is the finding rather
    than the new date, guesses about outside parties are named as guesses, and an
    order-only chart derives its order from the dependencies already encoded.
  - `GAN-F01` to `GAN-F05`: group by output, place a heading with its own rows, balance
    entry columns, and report what changed rather than what is affected by it.
  - `GAN-R01` to `GAN-R03`: a run that executes several modules is drawn as several
    tasks, and its stage list is asked of whoever owns that workflow rather than
    invented.
  - `GAN-K01` to `GAN-K03`: what keeps it true, including stating what is deliberately
    not on the chart so an absence reads as a decision.

## 2026-10-10

- `scientific-presentation`: from the user's reading of the CAR collaborators deck, "In
  the future never let the questions asked there to be simply 'What does this figure
  panel say or show?'" Added `PRS-A07` (a panel's question names its groups, its
  measurement and the relationship asserted between them; where no declared claim comes
  from the panel, the question still names the comparison and the answer says so) and
  `PRS-A08` (where a claim's reading depends on a comparison the figure does not plot,
  the panel is requested from whoever owns the analysis, not annotated as absent). Both
  worked examples were replaced: the old one, "the ranking before and after matching is
  not plotted; it is given under Results", was the deck's depth-matching slide, which
  stated that depth matching changes the ranking for 5 of 8 signatures while plotting
  only the scores after it (D-195). `PRS-A01` to `PRS-A06` are unchanged, `PRS-A02`
  included: a note that a calculation is not plotted still applies where the reading
  does not depend on it.

## 2026-10-08

- `download-provenance`: added `DLP-R09` and `DLP-R10`, the words that mark a directory
  or a loose file as something the project wrote rather than fetched ("not a download"),
  after the Binder project's first pass left three such places that the Meta-Agent's
  sweep went on reporting. A check that cannot be made quiet for a good reason teaches
  its reader to ignore it. Nothing modified and nothing removed.

- `communication-style`: the same day's second correction, "but those top level bullets
  need to be clear concise titles not a long sentence." Modified `COM-K12` and
  `COM-K13`: a top-level bullet is a short title that carries the finding, where the
  morning's wording had asked for a sentence stating it, which produced bullets as long
  as paragraphs. Added `COM-K16` (a title is one line; its explaining sentence goes
  below). `COM-K14` and `COM-K15` are unchanged and still apply: read the titles alone
  before sending, and keep in nested bullets only what the reader may skip.

- `communication-style`: from the user's instruction of 2026-10-08, "i need to be able
  to read your bullets and get the gist of what you are saying. i can't do that at the
  moment and it requires i go deeper into each bullet." Added `COM-K12` (a top-level
  bullet states the finding, not a topic label such as "What I wrote"), `COM-K13`
  (state the substance at the top level even when it repeats a word from the heading),
  `COM-K14` (before sending, read the top-level bullets as though the nested ones were
  deleted, and move the points up if the message is gone) and `COM-K15` (a nested
  bullet holds only what the reader may skip). `COM-K03` and `COM-K04` already required
  the substance at the top level; these name the failure mode that kept recurring
  anyway. Nothing modified and nothing removed.

- `download-provenance`: new, from the user's instruction of 2026-10-08 that every
  file an agent downloads sits in a folder with a README saying where it came from,
  why it was needed, when it was downloaded, and how to download it again. Added
  `DLP-S01` to `DLP-S04` (what counts as a download, and that an image's own
  installs, a collaborator's delivery and a file read but not kept do not),
  `DLP-D01` to `DLP-D03` (one download, one directory, named for its content and
  release), `DLP-R01` to `DLP-R08` (the README and its five facts, written by the
  same action that downloads, deferring to a store's own machine-readable record
  where one exists), and `DLP-U01` to `DLP-U03` (no undocumented download is
  declared, pinned or cited; a record found missing is reported; a replacement names
  what it supersedes). The architecture states the requirement as ARC-E28 to
  ARC-E34. Nothing modified and nothing removed.

## 2026-10-06

- `scientific-writing` and `scientific-presentation`: from the user's review of the
  Brudno decks, where cell groups were named after an artifact ("A12c-called") and
  artifact IDs appeared in slide titles and legends. Added `SCI-M06` (never name data,
  an analysis step or a group by an internal identifier in reader-facing prose; use a
  short descriptive name) and `PRS-L04` (the same for slide titles, questions,
  answers, legends, captions and findings; identifiers appear only on provenance pages
  and tables, each identifier beside the name the reader saw). Modified `PRS-A06`: artifact identifiers no longer follow the method
  names on a reader-facing slide. Nothing removed.

- `scientific-presentation`: added `PRS-S05` (write so the audience can follow the
  reasoning and judge the result themselves, rather than be impressed by technical
  apparatus), from the user's review of the Brudno decks. Nothing modified and nothing
  removed. The user's other comments of the same review were already covered:
  one term per concept by `COM-V07` and `PRS-L01`, jargon by `PRS-S03`.

- `presentation-citations`: added `PCI-V11` (leave the independent checks out of a
  deck whose audience the pinned contract excludes from them; from contract v0.1.50
  that is the `collaborators` deck, by the user's decision). The bundle keeps them.
  Nothing modified and nothing removed.

## 2026-10-02

- `scientific-presentation` and `scientific-writing`: from the user's second
  review of a reader-facing deck, which found a panel question answered by a
  calculation the panel did not plot, and operational terms used before they were
  defined. Added: `PRS-A01` (ask a panel only what it can answer from what it
  plots), `PRS-A02` (say "not plotted" where a result rests on a calculation the
  figure does not show), `PRS-A03` (a panel's answer is conceptual, with one or
  two anchor numbers), `PRS-A04` (order a panel statement: plotted, observation,
  what it permits, limitation), `PRS-A05` (a reader-facing slide is intelligible
  without the provenance slides), `PRS-A06` (why an analysis exists before its
  implementation), `PRS-M03` (say so where a threshold is relative or arbitrary),
  `PRS-M04` (keep observation, model inference and biological state apart),
  `PRS-T05` (an assumption sits beside the quantity it conditions), `SCI-E04`
  (describe rather than assert an effect where the design has one sample per
  condition), `SCI-M05` (define an operational term where it is first used),
  `SCI-O05` (repeat the noun where several candidates are in play), `SCI-Q08`
  (name the unit measured, never a neighbouring unit's name). Nothing modified
  and nothing removed. The project's own vocabulary stays in the project.

## 2026-09-28

- `communication-style` and `scientific-writing`: readability of scientific
  presentations, from the user's review of the CAR deck. Modified: `COM-U01`
  (an unclear explanation may gain a missing definition, comparison or reasoning
  step), `COM-U03` (keep established technical terms the reader understands;
  replace the words actually causing confusion), `COM-D05` (keep articles and
  connecting words that make a sentence grammatical or explicit), `COM-F02`
  (keep repetition that makes a Q&A step, slide, caption or summary stand alone),
  `SCI-Q02` (an opening answer may state direction in words when the quantities
  follow). Added: `SCI-Q05` (label each quantity's measurement and comparison;
  name ratios correctly), `SCI-Q06` (keep a material qualification beside its
  answer), `SCI-Q07` (split finding, interpretation and limitation when combined
  they are hard to parse). Nothing removed.

- `presentation-citations` takes over what the contract said about slide layout,
  so a wording change no longer needs a contract release (the user's decision of
  2026-09-28). Modified: `PCI-V01`, `PCI-V02`, `PCI-V04` (the form is given here,
  as an entry rather than one line), `PCI-V05` (the bundle carries the same
  checks in the audit record's wording, not the deck's lines). Added: `PCI-V06`
  (the entry: the user's heading "Independently verified observation by
  checking:" over `Checked` / `Compared with` / `Audit`), `PCI-V07` (wrap, or a
  linked continuation slide), `PCI-V08` (no ellipsis, no shrunk text),
  `PCI-V09` (the explanation may be reworded), `PCI-V10` (a failed or incomplete
  check is never shown as verification), and `PCI-R01`-`R04`, the result-slide
  note and provenance page moved from `presentation_provenance.md`.
  `scientific-presentation` adds `PRS-L01`-`L03`: one label per group, defined by
  its selecting rule; different rules, different labels; no property the rule
  does not establish.

## 2026-09-25

- Three new `presentation/` skills for the Scientific Presenter Agent (D-95),
  which takes the presentation responsibility off the analysis agent:
  `scientific-presentation` (`PRS-`) for narrative, slide hierarchy, figure
  selection, audience depth and speaker notes; `scientific-figure-assembly`
  (`PFA-`) for lettering, per-panel questions, label consistency and legends;
  `presentation-citations` (`PCI-`) for traceability, citation placement and
  carrying an independent check to the reader.

  Together they supersede `scientific-slide-refinement`, whose 50 requirements
  are preserved in full: `SLD-P02/P03`, `Q01-Q02`, `C01-C04`, `R01-R04`,
  `W01-W04`, `M01-M02`, `T01-T04`, `N01`, `V01-V02`, `G01`, `S01-S04`,
  `F01-F03` and `X01` keep their letter and number under `PRS-`; `A01-A05`,
  `L01-L04` and `E01-E04` do so under `PFA-`; and the workflow pair `SLD-K01`
  and `SLD-K02` became `PRS-B01` and `PRS-B02`, because `PRS-K` now holds the
  speaker-note requirements. Two checklist lines of `SLD-X01` about panel labels
  are not repeated in `PRS-X01`: they are requirements in their own right as
  `PFA-A01` and `PFA-L01`.

  What is new rather than carried over: figure selection (`PRS-D01-D05`),
  audience depth that changes explanation and never wording (`PRS-U01-U05`),
  speaker notes (`PRS-K01-K03`), a workflow section (`PRS-B01-B02`), the
  assemble-only boundary (`PFA-Z01-Z03`), panel ordering (`PFA-O01-O03`), a
  legend written from the figure's record rather than its appearance
  (`PFA-E05`), and the whole of `presentation-citations`.

  `scientific-slide-refinement` stays in the collection until the analysis agent
  has handed the responsibility over; nothing has been removed from it.

## 2026-09-22

- Every skill's requirements are now atomic bullets carrying stable IDs, as
  `instruction-file-maintenance` requires: `COM-` communication-style, `SCI-`
  scientific-writing, `EVA-` evaluator-conventions, `CMT-` write-commit-message,
  `RDM-` update-readme, `CHG-` update-changelog, `SLD-`
  scientific-slide-refinement. No requirement was removed; statements that had
  been buried in prose became requirements of their own, which is why each file
  now holds more IDs than it had bullets. Every agent's `CLAUDE.md` was
  converted the same way, with one prefix per agent (D-74).

- New core skill `instruction-file-maintenance`, written by the user: how to
  create, change, shorten or review a persistent instruction file (`SKILL.md`,
  an agent's `CLAUDE.md`, an agent specification) without losing requirements.
  Requirements are atomic bullets carrying stable IDs; an edit preserves every
  requirement it does not explicitly change, compares the ID sets before and
  after, and reports what was added, modified, superseded, removed or
  preserved. It is installed in each setup as a link and loaded when an edit
  triggers it, not imported into any `CLAUDE.md` (D-73). Its front matter was
  rewritten to the form the validator accepts.
- `instruction-file-maintenance`: removed `IFM-I05` (never reuse the ID of a
  removed requirement), the user's decision; reusing a freed ID does not matter
  here. `IFM-I03` and `IFM-I06` reworded to match: an ID refers to one
  requirement for as long as that requirement exists, and a new requirement
  takes an ID no current requirement uses. `IFM-I04` still forbids renumbering,
  so `IFM-I05` stays absent rather than closing the gap.

- `writing-style` is replaced by two skills the user wrote: `communication-style`
  (vocabulary, sentence structure, paragraphs, what to cut, the opening name
  line) and `scientific-writing` (prose that reports science, applied together
  with communication-style). Every agent's `CLAUDE.md` imported
  `@.claude/skills/writing-style/SKILL.md`, and that file no longer existed, so
  no session had loaded any style rules; each rule file now imports
  `communication-style`, and the analysis agent and the Scientific Context
  Review also import `scientific-writing`.
- Both new files' front matter was rewritten to the form the validator accepts
  (`name` and `description` between two `---` lines); as written, every skill
  in the collection failed validation.
- `communication-style`: a section on what to do when the reader says an
  explanation was unclear. Rewrite from the idea, replace each term the reader
  did not use with the sentence it stands for, and work one real example. A
  term used as a field name in a file or a column on a dashboard is not shared
  vocabulary.

## 2026-09-21

- `evaluator-conventions`: a subject's `verification/` scripts are the checks;
  an evaluator reruns them and writes new ones only when the subject has none,
  its declaration or inputs changed, or the catalog did, saying so in the
  result. In the held-out run of 2026-09-21 4:53 pm ET the figure audit wrote a
  fresh measuring script for every figure on the copy and, at the same commit,
  reran the old ones on production; the fresh scripts landed just over the 3 px
  tolerance on seven untouched figures, and after the baseline refresh fifteen
  of the figure audit's seventy-four control lines across all runs were false
  alarms (D-71).

## 2026-09-19

- New core skill `evaluator-conventions`: the channels with the Meta-Agent,
  where an evaluator writes, what its report is, and its protected files, which
  the six evaluators' rule files had each restated in forty lines (the
  Meta-Agent's review, R-13). Each evaluator's `CLAUDE.md` imports it beside
  `writing-style`.
- `writing-style`: the list of agent names leaves the skill; it had drifted (it
  named `Performance`, renamed Resource, and lacked four agents). The name comes
  from the agent's `CLAUDE.md`, which the sentence already said.

## 2026-09-18

- `writing-style`: the rules live in `SKILL.md` itself; `WRITING_STYLE.md` is
  removed and nothing refers to it. Each agent's `CLAUDE.md` imports
  `.claude/skills/writing-style/SKILL.md` directly, and the `WRITING_STYLE.md`
  link at each workspace root goes. The rules' text is unchanged.
- The collection is one live checkout, `agent_resources/skills/repo`, that every
  agent binds at `/skills`. `VERSION`, the release tags and the `versions/`
  worktrees are gone; `install_skills.py` no longer compares the collection with
  a lock version, and the lock's `skills` section keeps only `selected`. No
  skill's text changed.

## 0.4.1

- `writing-style`: the opening separator line now starts with the agent's short
  name (`Meta ====...`), so the user can tell which agent is talking in which
  window. Each agent's `CLAUDE.md` gives its name.

- `update-specs` is removed. Each agent has one rule file, `CLAUDE.md`; there
  is no `CLAUDE_SPECS.md` to maintain (contract v0.1.20).
- The collection's directory is `agent_resources/skills/` (formerly
  `agent_skills/`); README only, no skill changed.

## 0.4.0

- `writing-style` now requires every reply to open with a separator line of 67
  `=` characters, so a reader can find where each response starts when reading
  back through a session. The Brudno analysis agent carried this rule in its own
  `CLAUDE.md`; it now has one source for all agents. MINOR because it changes
  what every agent prints.

## 0.3.0

- New core skill `writing-style`: the prose rules every agent follows, moved here
  from the Brudno project's `workspace/WRITING_STYLE.md` so that all agents share
  one source. `SKILL.md` is the procedure; `WRITING_STYLE.md` beside it holds the
  rules and is what each agent's `CLAUDE.md` imports.

## 0.2.0

- `update-specs` maintains `CLAUDE_SPECS.md`, the file the Analysis Contract
  (`project_layout.md`) and the analysis projects use for the agent
  specification. It said `SPECS.md` since the seed, so an agent following it
  would have created a second specification file. MINOR because the procedure's
  target changed; nothing else about the procedure did.

## 0.1.1

- `tools/install_skills.py` gains `--mount-path`, so the installer can run where
  the lock is visible (the project host or the Meta-Agent) while writing links
  for the path the analysis agent mounts (`/skills`). Shared installs are now
  recognised by their link text, so links that dangle outside the agent's
  container are still managed (checked, relinked, removed) correctly.
- README: the installer runs at the project root against the pinned worktree,
  not inside the analysis agent, which cannot see `contract.lock.yaml`.
- No skill content changed. Installed skills are identical to 0.1.0.

## 0.1.0

- Initial shared skills collection, seeded verbatim from the Brudno_InVivoCART_2026
  project's `claude_home/.claude/skills/`:
  `core/update-changelog`, `core/update-readme`, `core/update-specs`,
  `core/write-commit-message`, `presentation/scientific-slide-refinement`.
- `tools/validate_skills.py` checks every `<category>/<name>/SKILL.md` for front
  matter whose `name` matches the directory and for unique names.
- `tools/install_skills.py` installs a project's selected skills from the mounted
  versioned collection into an agent's `.claude/skills/`, verifying the mounted
  version (and commit, when Git can see it) against the project lock.
- Known seed issues, left as they were so that 0.1.0 matches what the project ran
  with: `update-specs` names the file `SPECS.md`, while the analysis project keeps
  its specification in `CLAUDE_SPECS.md`.
