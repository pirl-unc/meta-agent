# Changelog

One entry per released version, naming every file that changed in it, so that the reading `META-V08d` asks for before a version line is committed has something to read against. Versions before 0.2.100 are in the commits that touched this folder and in the `jobs-v*` tags; nothing is reconstructed here.

A change held back from a release goes under `## Unreleased` as a bolded item naming what must change and the decision that holds it (`META-V08b`, `META-V08c`): committing the change itself here ships it at the next release whatever this file says.

## Unreleased

Nothing held.

## 0.2.100

Released by the broker from the commit that raised the version, within a pass of reading it. Three of the four changes had been waiting for a version line since 0.2.99.

- `repo/JOBS_FOLDER.md`: the folder's map says what becomes of a release's own Slurm log. `release-<job id>.log` is the output of one run of `release`; the newest stays as the record of the version running and every older one goes into `.trash/`, because this folder is bound read-only into every agent's container and a finished release's log is work no agent can act on.
- `repo/registry.py`: the docstring's example of a domain definition folder is a name that says nothing about any domain's subject. The code is unchanged: the helper still tries both separators for a domain and both names for the general definitions.
- `repo/tests/test_definition_folder_names.py`: the same example, and the test's account of what it pins names a second machine rather than a domain's subject.
- `repo/broker.py` and `repo/tests/test_digests_pass.py`: the digest pass counts a digest in the agent's own folder, where the `session-digest` skill now places it and where Git keeps it, rather than in the agent's Claude home.
