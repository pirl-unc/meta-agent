
## 2026-10-16

- [2026-10-16 17:4x] "I don't ever want to see you or any other agent produce an em
  dash on anything ever."
  Done. `COM-F11` in the shared `communication-style` skill, which every agent loads
  at every session start, with what to use instead. `validate_skills.py` now fails any
  `SKILL.md` that contains one, so the rule is enforced and not only stated. Cleared
  from the skills collection, the chart generator's output strings, this repository's
  README, specification and registry, and the architecture chart. Left in
  `docs/decisions.md`, where 79 sit inside 247 historical records that are never
  rewritten (META-D04), and in the parsers, which must still read a dash a document
  uses to mean "empty".

- [2026-10-16] "I don't feel like we have a good handle on how many changes you are
  making and whether those changes are having a positive impact. Is there a place you
  are logging the changes you make...?"
  Answered: no, there is no such place. Four partial records exist (`docs/decisions.md`
  for why a change was made, `docs/system_state.yaml` for what exists right now, the
  job system's `auditor_improvements.yaml` for auditor fixes, and Git history per
  repository), and none of them puts a count of changes beside a measure of whether
  detection improved or of what the work costs in runtime and tokens. The raw data for
  all three is already on disk: 4,518 job records with elapsed time and peak memory,
  per-session token totals in the transcripts, and the audit and Loki outcomes. Proposed
  joining them into the loop dashboard as a trend, generated and never hand-written
  (META-D06). Waiting on the user's yes and on where it should live.

- [2026-10-29] "please make it so cluster agents that need me to run srun commands
  write them as sbatch instead so i don't have to use another interactive cpu.
  i'm limited to 8."
  Done in the shared style skill, which every agent loads at its next session start.
  `COM-C18` sent anything that computes to an interactive session, including every
  container run, so a build, an install, a test suite or a release reached you as an
  `srun` shell. An interactive session is now only for what needs you at the keyboard:
  an agent session you drive, a shell or REPL you type into, work you watch and answer.
  The new `COM-C21` asks for the work as a script with the one `sbatch` line that
  submits it, and for the line above it to say where the output lands. Enforced where
  it cannot drift: `check_identifiers.py`, which every agent's `Stop` hook runs on the
  message it is about to send, refuses a handed-over block that runs work under `srun`
  or inside a shell opened with `srun --pty` or `salloc`; seven cases pin it, exempting
  a block whose allocation only starts an agent session, an `srun` line inside a
  heredoc, which is a job script's content, and a block nothing hands over.
