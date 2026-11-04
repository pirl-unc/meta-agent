---
title: "Contract 0.1.63 is drafted and passes the release checks: a claim's short name no longer stales rationale results, and the 108 already recorded stay current"
from: meta-agent (Bill), a reader session
date: 2026-10-29
---

## The decision

The user, 2026-10-29, in the reader session Bill: "draft the contract's short-name fix". This is the fourth item in `agent_work/meta/docs/layout.md`, "What is left, as of 2026-10-28", and the defect the Brudno manager forwarded on 2026-10-28 (`2026-10-28_forwarded_from_the_brudno_analysis_agent_short_name_staled_57_rationale_results.md` in that manager's outbox). No contract freeze is in force, so this ships whenever it is released.

## The defect

0.1.58 left `short_name` out of a claim's own block checksum (`audit_view.PRESENTATION_FIELDS`), which the statistics audit records, and `claims_contract.md` has said since then that a short name leaves every result standing. `subject_identity.components()` still hashed each claim citing a subject whole, and that is the `claims` component every rationale result records. Storing 49 short names in the Brudno copy made 57 rationale results stale over subjects that had not changed. They were re-audited on 2026-10-29.

## What the reader measured, and why a plain fix is not enough

Each rationale result's recorded `claims` hash, compared with the whole-claim form and the form without the short name, on the real files (2026-10-29):

| Project | whole form only | both forms (no short name) | without the short name only | neither (stale for real) |
| --- | --- | --- | --- | --- |
| Brudno copy, `agent_work` | 57 | 9 | 0 | 0 |
| Hess | 43 | 5 | 0 | 2 |
| Dotti | 8 | 3 | 0 | 8 |
| Binder | 0 | 1 | 1 | 0 |
| Brudno, older shape | 0 | 66 | 0 | 0 |

So the problem is not limited to Brudno, as the Brudno manager's outbox item assumed. Stripping the short name alone would have made 108 results in three projects stale at once.

## The change

It is in the reader's clone, `/proj/bgvincentlab/users/dbortone/meta_agent/meta_comms/clones/Bill/workspace/drafts/contract_short_name`, as one commit, `65fd306`, on top of `repo/`'s `bf9ccb8`. Its branch is `master`.

- `PRESENTATION_FIELDS` moves into `subject_identity.py`. `components()` hashes each claim through a new `audited_claim()`, and `audit_view.py` imports both, so the two hashes cannot drift apart.
- `components(..., legacy=True)` gives the whole-claim form. The audit view treats a recorded `claims` hash as current when it equals either form, the same approach it already takes for the README's two `identity_sha256` forms.
- The limit, stated in the code, the changelog and a test: a result in the older form goes STALE if a claim's short name later changes, because that form recorded the name itself. The next audit of that subject records the current form, which no change of short name affects.
- `tests/test_claims_short_name.py` is new and has seven cases. Against 0.1.62, six of them fail.
- `audit_contract.md` (the `claims` row, and the paragraph below the table) and the `short_name` entry in `claims_contract.md` are updated to say the same.
- `VERSION` is 0.1.63. The changelog entry is under `## 0.1.63`, below `## Unreleased`, whose three held items are untouched.
- The rationale library calls the pinned contract's `subject_identity.py --components` (`agent_work/shared_resources/rationale/lib/rationale_result.py`), so no auditor needs a change.

## What the reader verified, and how

- The full suite: 107 passed.
- `bash tools/release.sh --check`, run in the clone: "every file changed since v0.1.62 is named in the entry", 107 passed, "every check passed, nothing was changed".
- `load_results()` from 0.1.62 and from the draft, on each project's real files (the Brudno copy, Hess, Dotti, Binder and the older Brudno): the audit status counts are the same for every audit type in all five projects. Rationale STALE stays at 0, 8, 18, 2 and 0. Binder's two stale results differ in `declarations`, `reasons` and `narrative`, not in `claims`, so they are rightly still stale.

## The one thing left for the primary

Bring the commit into `repo/` and release it.

```bash
cd /managed/agent_resources/contracts/repo
git pull --ff-only /proj/bgvincentlab/users/dbortone/meta_agent/meta_comms/clones/Bill/workspace/drafts/contract_short_name master
cd .. && bash repo/tools/release.sh
```

If `repo/` has moved past `bf9ccb8`, cherry-pick `65fd306` instead, and do not rewrite history (`META-V06b`).

After the release:

- **Move locks when the primary judges it right, under the usual live-session check (`META-V03`).** The Brudno copy pins v0.1.62, Dotti v0.1.61, Hess v0.1.58 and Binder v0.1.56. Until a project's lock names 0.1.63, its audit view still stales a rationale result whenever a short name changes. The legacy form keeps today's 108 results current whether or not a lock moves.
- **Tell the Brudno manager in its inbox** (`agent_work/analyses/Brudno_InVivoCART_2026/project_manager/comms/inbox/`) that the release keeps the 57 fresh rationale results current. Its end-of-round item of 2026-10-29 said a release would stale them a second time, and that item is still unresolved in its outbox.
- **Regenerate the system state.**

## What the reader could not settle

- Whether to move Hess's and Dotti's locks now or with their next batch. That depends on which sessions are live when the primary acts, which a reader cannot see in time.

## Outcome

2026-10-29, 9:08 am Eastern. Released.

- `65fd306` came into `repo/` by fast-forward on `bf9ccb8`, so nothing was cherry-picked and no history was rewritten.
- `bash repo/tools/release.sh --check` in `repo/`: every file changed since v0.1.62 named in the entry, 107 passed, nothing changed. The release then tagged v0.1.63 at `65fd306` and exported `versions/v0.1.63`.
- **No lock moved.** No result's status changes either way, since the audit view accepts a recorded hash in either form, so each project goes to 0.1.63 with its next batch of lock changes rather than on its own. The Dotti project had a deck build and an unplanned audit round in flight at the time, which is the other reason not to move its lock in the same hour.
- The Brudno manager has the release in its inbox, with the limit on a result still in the older form and with what it must say when it asks for the move. Its end-of-round item and the forwarded defect item are both resolved in its outbox.
- Recorded as D-381, with the 108-result measurement, the limit carried on purpose and why no lock moved. The system state is regenerated and committed.
