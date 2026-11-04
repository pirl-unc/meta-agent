# Communicator: its type folder in the shared resources

The Communicator composes the prose a reader reads from the structured records the other agents write. One belongs to each project, as that project's analysis agent, auditors and presenter do: its folder is `<project>/communicator`, its binds are in that project's `meta_data/agent_registry.yaml`, and its project's manager commissions its passes. This folder is the type: the rules in `rules/AGENT_TYPE_RULES.md` and the code in `tools/`, both read-only to every instance, bound at `/agent_rules` and `/agent_lib/tools`.

It holds the full writing rules, which is the point of it: an agent whose output is a structured record carries a short set instead, and the prose a reader sees is written by the one session that holds every rule.

* `results_due.py` lists the audit results of one project whose text is missing, older than the result, or missing the passage for the reader who is shown no identifiers. No pass keeps a timestamp: a result is due because the text written for it records an older `evaluated_at`, so a run that stops halfway is continued rather than repeated. It searches `/project` and writes to `/project/communicator/output` unless told otherwise, and refuses a root that is no folder rather than reporting nothing due.
* `faithful.py` compares a result with the text written from it, in both directions, and refuses a text that drops a measurement, an identifier, a path or a negation the result carries, states one the result does not, names a status the check does not hold, or leaves a finding written up nowhere. With `--names` it also holds the reader's passage to three rules of its own: it names no identifier, every number in it is one the result states, and every subject name in it belongs to a subject the result names.
* `subject_names.py` lists what each of a project's subjects is called, one `kind<TAB>id<TAB>name` row each, from the manifests and the claims file. It is where the reader's passage takes its words, so one thing is named the same way wherever it appears.
* `test_faithful.py` and `test_results_due.py` are their checks.

`output/<audit_type>/<subject_id>.yaml` in the agent's own folder is the output: the prose for one result, with a `source` block naming the project, the `audit_id` and the `evaluated_at` it was written from, so a reader and a later pass can both tell which result it describes and whether it still matches. Each file carries two texts: one for a reader who sees the whole record, with its identifiers and its numbers, and `for_readers`, the passage for the audience that is shown no identifiers, which names each subject by the name the project stores for it. The agents that show those words arrange them and edit none of them. The audit type leads the path because one subject is audited by several audits; the project names no part of it, because the folder is one project's.

Nothing outside its own folder is writable to an instance. An audit result it rewrote would no longer be the auditor's own record, and a check's `expected` is hashed into the key a project's dispositions are filed under.

**In an agent session:** its own checks and a pass over its project, from `/project/communicator`.

```bash
python3 /agent_lib/tools/test_faithful.py
python3 /agent_lib/tools/test_results_due.py
python3 /agent_lib/tools/results_due.py
python3 /agent_lib/tools/subject_names.py --out names.tsv
```
