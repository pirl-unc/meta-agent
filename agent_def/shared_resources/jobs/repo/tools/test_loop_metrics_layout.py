#!/usr/bin/env python3
"""The dashboard reads the adversarial runs where the one-folder-per-agent layout keeps
them: every run in agent_work/adversarial_runs/, its scorecard in scores/, each auditor's
records in Heimdall's trust/; and a run's copy of either project shape."""
import sys
import tempfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import loop_metrics as m  # noqa: E402

failed = 0


def expect(cond, what):
    global failed
    print(("ok   " if cond else "FAIL ") + what)
    failed += 0 if cond else 1


with tempfile.TemporaryDirectory() as td:
    root = Path(td) / "agent_work"
    shared = root / "meta" / "shared_resources"
    (shared / "heimdall" / "trust" / "statistics").mkdir(parents=True)
    run = root / "adversarial_runs" / "P_2026-10-29_000000"
    (run / "scores").mkdir(parents=True)
    (run / "truth.yaml").write_text(yaml.safe_dump({"run_id": run.name, "set": "held_out", "created_at": "2026-10-29T00:00:00+0000"}))
    (run / "scores" / "scorecard.yaml").write_text(yaml.safe_dump({"run_id": run.name, "set": "held_out", "lines": []}))
    m.layout_root = lambda: root
    where = m.adversarial_places()
    expect([p.parent.name for p in where["truths"]] == [run.name], "runs are read from adversarial_runs/")
    expect([p.parent.parent.name for p in where["cards"]] == [run.name], "a run's scorecard from its scores/")
    expect(where["records"] == shared / "heimdall" / "trust" and where["results"] == root / "adversarial_runs",
           "the trust table from Heimdall's trust/, with the runs for the held-out subjects")

    copy = Path(td) / "copy_layout"
    (copy / "analysis" / "output").mkdir(parents=True)
    trees = m.audited_trees(copy)
    expect(trees["transforms"] == copy / "transformation_fidelity" / "output" and trees["figures"] == copy / "figure_fidelity" / "output",
           "a copy with one folder per agent: each auditor's output/, under the subtree names the dashboard shows")
    old = Path(td) / "copy_old"
    (old / "workspace" / "audit" / "rationale").mkdir(parents=True)
    expect(m.audited_trees(old) == {"rationale": old / "workspace" / "audit" / "rationale"},
           "a copy of the older shape: workspace/audit/<subtree>")

    m.layout_root = lambda: None
    m.setup_of = lambda agent: None
    expect(m.adversarial_places() is None, "with neither place, no runs rather than an error")

print(f"\n{failed} expectation(s) failed")
sys.exit(1 if failed else 0)
