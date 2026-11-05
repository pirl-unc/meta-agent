# Per-job settings

One file per agent, named after the agent's spool folder (`settings/<agent>.yaml`
for `spool/<agent>/`). The host program reads the file on every loop. A job is
looked up by the name the agent gave it (`jobs.py submit --name`, or the script's
file name when no name is given); an entry sets the CPUs, memory and time that job
gets, and wins over the kind's defaults in `policy.yaml` and over what the agent
asked for, so tuning is not undone by the next request. `basis` says what the
numbers rest on. The performance agent writes these files; an agent never does.

```yaml
jobs:
  08_structure.R:
    cpus: 8
    mem: 48G
    time: "02:30:00"
    basis: "9 runs to 2026-09-25: max RSS 31.4G, longest 1h41; +50% memory, +50% time"
    updated: 2026-09-25
```
