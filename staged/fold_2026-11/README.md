# The fold of the nested repositories: what is drafted, and where it installs

The decisions are the one on how many repositories the system keeps (`MQ96`), the one on what a project pins (`MQ95`), the identity of the skills in a held-out run (`MQ97`), the released copies being read-only to this agent (`MQ98`) and the write window on the tool store (`MQ102`). This folder holds what is written but not installed, tracked in `meta` so that it survives an emptied `scratch/`. `WORKLIST.md` section 0d is the order of work.

## The analysis contract's release, drafted here

`contract_release.sh` replaces `analysis_agent_def/shared_resources/contracts/repo/tools/release.sh` at the fold. It is here rather than in that folder because the contract's own release refuses to run while its working folder has an uncommitted change, so a draft left in place would block the next contract release.

`test_contract_release.sh` builds a repository that holds a contract working folder as one folder of it, releases four times and checks what each release refuses: 20 checks, all passing.

**In an agent session**, in this folder:

    bash test_contract_release.sh

What changed from the released script: every check reads the one folder inside the repository that holds it rather than a repository of its own; the tag is `contract-vX.Y.Z`, since one repository now carries several resources' tags; the export is `git archive HEAD:<folder>`; the list of files changed since the previous release comes from the previous tag where the repository still has it and from a file-by-file comparison against the newest released copy where it does not, which is what the discarded histories leave (`MQ96`); the drift check compares the installed copy with a fresh export of the same commit, which a whole-repository `git diff --work-tree` can no longer do; the test suite runs with no cache written, because a release asked for straight after a `--check` run refused on the folders pytest had left; and the images folder is found beside the contracts folder or in the general domain's shared resources, the two having been split by the move.

The contract's `.gitignore` gains `.pytest_cache/` in the same change.

## The job system's release, drafted in its own folder

`proposed/tools/release.sh` and `proposed/tools/release_host.sh` in the job system are the drafts, with their checks in `proposed/tests/test_release_from_one_folder.sh` (23 checks) and `proposed/tests/test_release_host_paths.sh` (7 checks). They are left uncommitted on purpose: a release cut before the fold takes `proposed/`'s committed head, so an uncommitted draft cannot ship early, and the fold's own release is what commits them.

**In an agent session**, in `/workspace/agent_def/shared_resources/jobs/proposed/tests`:

    bash test_release_from_one_folder.sh
    bash test_release_host_paths.sh

What changed: the source folder is one folder of the repository that holds it, so `proposed/` goes and the review is between the released copy and the committed source; the release refuses an uncommitted or untracked file in that folder, because neither would be in the export; the tag is `jobs-vX.Y.Z`; the three location files (`site.yaml`, `mirror.yaml`, `notify.yaml`) keep being taken from the working folder, since they are not committed with the code; a released copy whose `RELEASE_COMMIT` the repository no longer has is reported and the release carries on; every released copy but the new one and the one it replaces is removed, which is the two copies the decision keeps, and `--keep-all` leaves them; and the host side binds the whole repository into the image, not the jobs folder alone, because Git answers nothing about a folder whose repository it cannot see.

Both scripts find the source folder as `source/` or `repo/`, so the rename of that folder can happen whenever it happens rather than with the fold.

## What is not written yet

* The path changes the fold carries: the job tuning records to `agent_def/resource_audit/output/tuning/` and the broker's paths with them, in one release.
* The sixteen entries in the job system's `mirror.yaml` that name folders under `archive/pre_tree_layout`, which no longer exists.
* A checksum of the skills folder in a held-out run, and of each auditor's files (`MQ97`).
* Whether `repo/` is renamed to `source/` in all four resources, which is 60 references in `meta` and one row in each project's registry.
