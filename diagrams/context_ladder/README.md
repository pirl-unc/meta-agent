# The context ladder

What it costs to read this agent's own record four ways, and one real point traced from the roll-up back to the transcript entry it came from. Both panels are measured from the files when the figure is drawn: the sizes, the counts and the four versions of the point are read, never typed in.

```bash
python3 /workspace/diagrams/context_ladder/draw_context_ladder.py
```

Page one is what each rung costs and one point traced back through its ids. Page two is what each rung keeps: a long passage from each of two sessions, with the lines marked that survive into the digest, and marked more deeply where a line is quoted on the roll-up itself two rungs up. What is dropped stays on the page, greyed, so the reduction can be read rather than taken on trust. A line counts as surviving when twenty-four characters of it, in order, are found in the page above.

It writes `CONTEXT_LADDER.svg`, `CONTEXT_LADDER_TWO_SESSIONS.svg` and the two-page `CONTEXT_LADDER.pdf` beside itself and prints the four rungs it measured. Redraw it when the question comes up; the number to watch week by week is `tools/context_load.py`, which the job system's weekly pass appends to `state/context_load.tsv`.

This is a measured figure, not a chart of the architecture. The two charts of the architecture are the adversarial loop and the analysis, under `diagrams/adversarial_loop/` and `diagrams/analysis/`, and this folder adds no third (`META-D09`, `META-D10`).
