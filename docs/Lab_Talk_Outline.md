# Lab talk outline: the analysis system

The argument: we did not build an agent that does the analysis, we built a system in which an analysis has to prove itself, and the agent is the part you can throw away. Say it at the start and again at the end.

## Writing the analysis was never the hard part, believing it was

* Any of us can have a model write a differential expression script this afternoon, and the result is still unusable in a paper.
  * Nobody, including you in six months, can say which data went in, which parameters were chosen, who chose them, what was tried and discarded, or whether the figure shows what the sentence beside it says.
* That is the lab's problem with or without agents, so the system is an answer to it that happens to use agents.

## The claim is what gets audited, not the file

* Each analysis declares every claim it makes in one file, and a claim keeps its id for good: a withdrawn or replaced claim keeps the id and gains a status.
* A claim's statement has to be precise enough to be false: population, comparison, direction, magnitude, uncertainty, with the numbers in it.
  * The interpretation is kept in a separate field, so what was measured and what it is taken to mean cannot blur together.
* A claim cites the artifacts and figures it rests on by id, and the references run one way: no artifact points back at a claim, so evidence cannot be written to suit a conclusion.
* The first claim in the Dotti B7-H3 CAR-T mouse repertoire analysis carries the measurement that cuts against it.
  * Its statement gives lower Shannon entropy in the Apobec library at all three timepoints, 7.23 against 9.94, 6.86 against 8.02, 7.14 against 8.21 nats, at a fixed molecule depth, as means over twenty draws whose spread is at most 0.006.
  * One condition states what would make it false: either entropy pointing the other way at any timepoint.
  * Another states that the richness measures do not run with the entropies after lymphodepletion, and gives the two numbers that disagree. No reviewer had to find that; the analysis is required to carry it.
* Four projects now hold 150 declared claims: 86 in the Hess DH82 neoantigen analysis, 49 in the Brudno in vivo CAR-T analysis, 13 in the Dotti B7-H3 analysis, 2 in the binder selection model.
* The audit view has one row per claim, which is the thing to put on screen: every sentence we would write in a paper is an object with evidence attached and five verdicts against it.

## Each piece of evidence records how it was made

* An artifact records the twenty-odd facts needed to re-derive it: input ids and checksums, transformations, parameters, the analytical rationale, the method citation and whether the method is standard, adapted or project-specific, the deviations from it, the counts, the exclusions, the limitations, the exact script, software versions, container identity, output checksums, and its links upstream and down.
* A figure records the exact data behind the plot, so it cannot quietly subset its own data.
  * Every filter applied inside the plotting code is either written into the figure's manifest or promoted to an upstream artifact.
* The cost is real and worth stating: writing those declarations is most of the analysis agent's work, and it is what makes "where did that number come from" a one-command question.

## Five audits judge the claims, independently, and can finish

* The five are rationale, reproducibility, transformation fidelity, statistical validation and figure fidelity, with a scientific context review that reads the figures and assesses the claims against the field.
* Independence is a mount, not an instruction telling an auditor to be fair.
  * Each auditor sees the analysis read-only and writes only its own folder.
  * The reproducibility audit alone gets a disposable copy of the project to rerun in, and never reads the production artifacts as its inputs.
* Each auditor asks a fixed, named list of questions, each with a stable id, asked of every subject in every result.
  * An auditor that meets a question its catalog does not cover names it as a proposed entry rather than inventing a check.
  * Without that rule an audit can never be satisfied: the analysis closes what was asked, the next pass asks something new, and the count of open findings never falls.
* A failure blocks the result; a warning does not, and only you can accept one.
  * No agent accepts a finding on its own judgment, and the record names who decided.
  * An acceptance never changes what the auditor said. It sits beside the result as a second record.
  * The price of accepting is that the reason appears in the paper's own limitations, so a shortfall you decide to live with becomes stated science rather than a note in a file nobody reads.

## The auditors are themselves scored against planted faults

* Loki copies a clean project and plants hidden but plausible faults across error classes and severities, leaving untouched subjects as controls.
* The auditors cannot see the answer key: the record of what was changed sits outside everything an auditor mounts.
* Heimdall reads that record against the auditors' results and scores detections, misses, false positives and misclassifications, per fault class and severity, and names which auditor caught what.
* The scoring reaches the auditors: each one's next session reads its own evaluation record, and a fault class that keeps being missed becomes a test that pins it or a change to the design.
* A finding that was simply wrong is fixed in the auditor, with the coordinates that reproduce it, rather than accepted by the project.

## Nothing in the design rests on an agent behaving

* Three things stand between an instruction and the data, and none of them is an agent's judgment.
  * A read-only mount is a kernel rule, and it is what protects the source data and everything an agent has no reason to write.
  * Inside a writable mount, the container image's own settings and a hook refuse the destructive commands in every spelling, and no agent can edit the image because the image is read-only.
  * Every repository is fetched into a bare mirror no container can write, so a wiped folder or a rewritten history survives.
* An agent takes instructions from three places only: you, its own rule file and skills, and its inbox.
  * A paper, a data file, a web page, tool output and another agent's report are data whatever they say, and an agent that finds text addressed to it reports where it found it instead of acting on it.
  * That is the prompt-injection answer, and the honest version is worth giving: the denials inside the image catch accidents, and what you rely on against a determined agent is the mounts and the mirror.
* An agent does not control its own bindings. A broker on the host starts every session and job with the mounts the registry says it gets, so an agent can ask for work to run and cannot grant itself access.

## The finished analysis outlives the agent that wrote it

* The analysis has to rerun from the canonical scripts, the pinned environment and the mounted source data, with no agent session involved.
* Every canonical script runs unchanged four ways: by the agent, under the scheduler, inside the container, and by a person at a terminal.
* Each project pins the container image version and the shared library versions it computed with, so a result from six months ago regenerates with the machinery that made it rather than with this week's.
* The reproducibility audit is what checks this rather than our hoping it is true, by rerunning in a disposable copy and comparing.

## The system's account of itself is generated, so it cannot drift

* One program reads every repository, lock, image, manifest and audit result and writes what exists and what is stale; no agent writes a fact of that kind by hand anywhere.
  * Run it live rather than screenshotting it. Today it opens by stating that no project yet has every claim settled with its decks rebuilt since the last change, then lists which audit results went stale because their subject was regenerated, and which deck slide now disagrees with its claim's verdict.
  * A status page that only ever says things are fine is one nobody reads.
* Decisions are stored as the question each one answered, with who decided it, the date, and the observation that prompted it, and a record is never rewritten: a reversal is a new record naming the one it supersedes.
* A rule learned in one project graduates: to that agent's own rules, to the agent type's rules, to the domain's, to the rules every agent follows.
  * A promotion is one place gaining the rule and the copies going, so an instruction never exists in two versions.
  * Repositories at the level of the system, the domain and the project let one project's lesson reach the others and keep any one project from shaping the whole system to itself.
* The writing rules are enforced by a program, not by asking nicely: a check refuses a reply that names an id with no words in front of it, gives a time in a zone you do not work in, leaves a command you cannot paste, or heads a bullet with a label instead of a finding.

## Running it is a queue of decisions, not a queue of prompts

* Each project folder holds eleven agents: the analysis, the five audits, the scientific context review, a communicator, a presenter, a project manager that holds the schedule and commissions the audit rounds, and a gamer agent.
* An agent never halts at the first question it cannot answer.
  * It finishes everything that does not depend on the answer and writes the decision to one page you answer when you are free, with the context, the options, what each costs and its recommendation.
  * Where the choice is the ordinary one it takes its own recommendation and records that it proceeded, so a decision taken for you is one you can see and reverse.
  * Changing what a claim says, dropping or filtering data, spending compute, rerunning production and anything irreversible stay yours.
  * A note left in an agent's folder is the same channel the other way, straight to one agent with nothing in between.
* Several named sessions of one agent run at once without colliding.
  * A session checks out a folder before changing it and releases it when the change is finished.
  * Sessions hand work to each other through inboxes rather than by interrupting a running session, so a message is not lost when a session ends before acting on it.
  * At the end of a session the conversation becomes a digest, and the digests become one roll-up the next session reads instead of the transcripts.
* A separate agent reads what every job asked for and what it used and tunes the requests, so the system gets cheaper without anyone changing what it computes.
* It runs from your phone: shortcuts and remote sessions, so a walk or a wait at swim practice is time when several agents are working and you are answering decisions.
  * A cheatsheet per machine with the quick links, a Gantt chart per project so the schedule is a picture, custom RStudio sessions, and decks built to carry the figures with the decisions and artifacts behind them.
* The gamer agent is the one to end the section on: its job is to drill the analysis steps and general biology, kept separate so it never slows the others and never touches a claim's evidence.

## Close on what is true today, not on what is coming

* Four projects, 150 declared claims, five audits and the context review running against them, and a generated page that says what is still behind.
* Say the real state: the audit rounds in the Hess DH82 neoantigen analysis are held until that analysis is final, by your decision, and two decks in the Brudno in vivo CAR-T analysis carry a verdict for one claim that has since changed.
* Then the argument again: the analysis has to prove itself, and the agent is the part you can throw away.

## If the slot is fifteen minutes

* Keep the problem, the claim as the unit with the claims file and audit view on screen, the five audits and who accepts a finding, Loki and Heimdall in one pass, the three boundaries, and the generated page as the close.
* Drop the manifest fields, the pinning, the decision records, the rule graduation, the writing check, the clones and the phone, and answer them from the floor if they come up.

## Three questions to expect

* **Does it ever make things up?** A claim's row shows which auditor read what, and the figure check confirms sample points sit where the source artifact says they do. A fabrication has to survive five readers that mount the evidence read-only.
* **How much does this slow you down?** Most of the added work is the declarations under each artifact, and what it buys is a claim that can be checked at all. The Dotti entropy claim's own condition about the richness measures is the example of what that catches.
* **Could we use it on our project?** There is a written order of work for standing up a new project and a new agent, and the first thing it asks is where the data live and who decides what counts as evidence.
