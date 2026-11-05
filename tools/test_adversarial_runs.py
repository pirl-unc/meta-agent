#!/usr/bin/env python3
"""Self-test for adversarial_runs.py: what each level removes, and what it refuses.

The hazards are three. A removal that takes a scored run's scorecard while its trust
records stay turns every catch of that run into its own subject, so the ARC-H13 bar of
two faults on separate subjects is met by one fault: `delete` must refuse that. A
removal while an auditor is still working in the run destroys the work: both levels must
refuse it. And an unscored run's results are the only copy of what the auditors
produced, so `shrink` must refuse one.

    python3 /workspace/tools/test_adversarial_runs.py
"""
import json
import pathlib
import subprocess
import sys
import tempfile
import time

TOOL = pathlib.Path(__file__).resolve().parent / "adversarial_runs.py"
FAILED = []


def expect(ok, what, detail=""):
    print(("ok    " if ok else "FAIL  ") + what)
    if not ok:
        FAILED.append(what)
        if detail:
            print("      " + detail.strip().replace("\n", " | ")[:400])


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def run_folder(runs, name, scored=True, live=False, homes=True):
    """One run with its records, the material its score was made from, and its homes."""
    d = runs / name
    write(d / "truth.yaml", "set: held_out\nrun_id: " + name + "\nmutations:\n- id: M01\ncontrols: []\n")
    write(d / "mutations" / "M01.yaml", "id: M01\n")
    write(d / "snapshot.yaml", "x: 1\n")
    write(d / "MUTATED_COPY.md", "# the copy\n")
    if scored:
        write(d / "scores" / "scorecard.yaml", "run_id: " + name + "\nset: held_out\nlines: []\n")
    write(d / "baseline.yaml", "b: 1\n" * 500)
    write(d / "held_out_results" / "statistics" / "audit.yaml", "status: pass\n" * 500)
    write(d / "project" / "README.md", "the copy\n")
    if homes:
        write(d / "homes" / "statistics" / ".claude" / "projects" / "p" / "s.jsonl", "{}\n")
        if live:
            write(d / "homes" / "statistics" / ".claude" / "sessions" / "123.json",
                  json.dumps({"pid": 123, "status": "busy", "sessionId": "abcdef12",
                              "updatedAt": int(time.time() * 1000)}))
    return d


def tree(scored=True, live=False, records=True, open_finding=False):
    """A runs folder and a definition repository that keeps Heimdall's trust records."""
    root = pathlib.Path(tempfile.mkdtemp())
    runs = root / "adversarial_runs"
    runs.mkdir(parents=True)
    run_folder(runs, "P_2026-01-01_000000", scored=scored, live=live)
    run_folder(runs, "P_2026-02-02_000000", scored=False)
    if records:
        for auditor in ("statistics", "rationale"):
            write(root / "x_agent_def" / "heimdall" / "trust" / auditor / "P_2026-01-01_000000.yaml",
                  "run_id: P_2026-01-01_000000\nauditor: " + auditor + "\n")
        write(root / "x_agent_def" / "heimdall" / "trust" / "statistics" / "P_2026-01-01_000000.2.yaml",
              "run_id: P_2026-01-01_000000\nauditor: statistics\n")
    write(root / "x_agent_def" / "heimdall" / "auditor_improvements.yaml",
          yaml_entries(open_finding))
    return root, runs


def yaml_entries(open_finding):
    """Heimdall's improvement entries for the scored run: one fixed, one still open."""
    text = ("entries:\n"
            "- auditor: statistics\n  found_on: 2026-01-02\n"
            "  runs: [P_2026-01-01_000000]\n  found: a missed fault\n  status: fixed\n")
    if open_finding:
        text += ("- auditor: rationale\n  found_on: 2026-01-03\n"
                 "  runs: [P_2026-01-01_000000]\n  found: unstable warnings\n"
                 "  status: commissioned\n")
    return text


def run(root, runs, *args):
    return subprocess.run([sys.executable, str(TOOL), *args, "--runs", str(runs),
                           "--trees", str(root)], capture_output=True, text=True)


def main():
    print("listing")
    root, runs = tree()
    r = run(root, runs, "list")
    expect("P_2026-01-01_000000" in r.stdout and "P_2026-02-02_000000" in r.stdout,
           "both runs are listed", r.stdout + r.stderr)
    expect("scored" in r.stdout and "not scored" in r.stdout,
           "the listing says which run Heimdall has scored", r.stdout)
    expect("trust records: 3" in r.stdout,
           "and how many trust records name the scored run", r.stdout)

    print("\nshrinking, with nothing removed until --go")
    r = run(root, runs, "shrink", "P_2026-01-01_000000")
    expect("would remove" in r.stdout and "Nothing was removed" in r.stdout,
           "a shrink with no --go says what would go", r.stdout + r.stderr)
    expect((runs / "P_2026-01-01_000000" / "held_out_results").is_dir(),
           "and removes nothing")

    print("\nshrinking for real")
    r = run(root, runs, "shrink", "P_2026-01-01_000000", "--go")
    d = runs / "P_2026-01-01_000000"
    expect(not (d / "held_out_results").exists() and not (d / "baseline.yaml").exists()
           and not (d / "project").exists(),
           "the material the score was made from is gone", r.stdout + r.stderr)
    expect((d / "scores" / "scorecard.yaml").is_file() and (d / "truth.yaml").is_file()
           and (d / "mutations").is_dir() and (d / "snapshot.yaml").is_file(),
           "every record the dashboard and the trust table read is kept")
    expect((d / "homes" / "statistics").is_dir(),
           "the auditors' transcripts are kept, as META-M24 requires")
    expect("prune_transcripts.py" in r.stdout,
           "and the command that shrinks them is given", r.stdout)
    expect("shrank" in (runs / "removed.md").read_text(),
           "the removal is written into removed.md", (runs / "removed.md").read_text())
    r = run(root, runs, "shrink", "P_2026-01-01_000000", "--go")
    expect("nothing to remove" in r.stdout,
           "shrinking the same run again removes nothing", r.stdout)

    print("\nshrinking a run Heimdall has not scored")
    root, runs = tree()
    r = run(root, runs, "shrink", "P_2026-02-02_000000", "--go")
    expect("REFUSED" in r.stdout and (runs / "P_2026-02-02_000000" / "held_out_results").is_dir(),
           "an unscored run is refused and keeps its results", r.stdout + r.stderr)

    print("\nshrinking every scored run at once")
    root, runs = tree()
    r = run(root, runs, "shrink", "--scored", "--go")
    expect(not (runs / "P_2026-01-01_000000" / "held_out_results").exists()
           and (runs / "P_2026-02-02_000000" / "held_out_results").is_dir(),
           "--scored takes the scored run and leaves the unscored one", r.stdout + r.stderr)

    print("\ndeleting a run that trust records name")
    root, runs = tree()
    r = run(root, runs, "delete", "P_2026-01-01_000000", "--go")
    expect("REFUSED" in r.stdout and (runs / "P_2026-01-01_000000").is_dir(),
           "the delete is refused and the run stays", r.stdout + r.stderr)
    expect("ARC-H13" in r.stdout and "own subject" in r.stdout,
           "and the refusal says what deleting it alone would do to the trust bar", r.stdout)
    expect(all("trust" in line for line in r.stdout.splitlines() if ".yaml" in line and "    /" in line),
           "every record that blocks it is named", r.stdout)

    print("\ndeleting it with its records")
    r = run(root, runs, "delete", "P_2026-01-01_000000", "--with-records", "--go")
    trust = root / "x_agent_def" / "heimdall" / "trust"
    expect(not (runs / "P_2026-01-01_000000").exists(), "the run folder is gone", r.stdout + r.stderr)
    expect(not list(trust.rglob("P_2026-01-01_000000*.yaml")),
           "and so are the three records that named it")
    expect((trust / "statistics").is_dir(), "the other auditors' record folders stay")
    expect((root / "x_agent_def" / "heimdall" / "auditor_improvements.yaml").is_file()
           and "auditor_improvements.yaml" in r.stdout,
           "the improvement entries that name the run are kept and reported", r.stdout)
    expect("deleted" in (runs / "removed.md").read_text() and
           "3 trust record" in (runs / "removed.md").read_text(),
           "and removed.md says what the run held", (runs / "removed.md").read_text())

    print("\ndeleting a run no record names")
    root, runs = tree()
    r = run(root, runs, "delete", "P_2026-02-02_000000", "--go")
    expect(not (runs / "P_2026-02-02_000000").exists(),
           "an unscored run with no records is removed", r.stdout + r.stderr)

    print("\nwhile a finding of the run is not fixed yet")
    root, runs = tree(open_finding=True)
    shrunk = run(root, runs, "shrink", "--scored", "--go")
    deleted = run(root, runs, "delete", "P_2026-01-01_000000", "--with-records", "--go")
    expect("REFUSED" in shrunk.stdout and (runs / "P_2026-01-01_000000" / "held_out_results").is_dir(),
           "the shrink is refused and the auditors' output stays", shrunk.stdout + shrunk.stderr)
    expect("rationale" in shrunk.stdout and "commissioned" in shrunk.stdout,
           "and the unfinished finding is named", shrunk.stdout)
    expect("REFUSED" in deleted.stdout and (runs / "P_2026-01-01_000000").is_dir(),
           "the delete is refused too", deleted.stdout + deleted.stderr)
    expect("OPEN FINDING" in run(root, runs, "list").stdout,
           "and the listing marks the run as held back")
    forced = run(root, runs, "shrink", "--scored", "--go", "--even-with-open-findings")
    expect(not (runs / "P_2026-01-01_000000" / "held_out_results").exists(),
           "--even-with-open-findings shrinks it anyway", forced.stdout + forced.stderr)

    print("\nwhile a session of the run looks live")
    root, runs = tree(live=True)
    shrunk = run(root, runs, "shrink", "P_2026-01-01_000000", "--go")
    deleted = run(root, runs, "delete", "P_2026-01-01_000000", "--with-records", "--go")
    expect("REFUSED" in shrunk.stdout and (runs / "P_2026-01-01_000000" / "held_out_results").is_dir(),
           "the shrink is refused", shrunk.stdout + shrunk.stderr)
    expect("REFUSED" in deleted.stdout and (runs / "P_2026-01-01_000000").is_dir(),
           "and so is the delete", deleted.stdout + deleted.stderr)
    expect("LIVE" in run(root, runs, "list").stdout,
           "and the listing marks the run as in use")

    print("\na name that is not one run's folder")
    root, runs = tree()
    for bad in ("../x_agent_def", "P_2026-01-01_000000/scores", "nothing"):
        r = run(root, runs, "delete", bad, "--go")
        expect(r.returncode != 0 and "not a run folder" in (r.stdout + r.stderr),
               f"{bad!r} is refused", r.stdout + r.stderr)
    expect((root / "x_agent_def").is_dir(), "and the definition repository is untouched")

    print()
    print(f"{len(FAILED)} expectation(s) failed")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
