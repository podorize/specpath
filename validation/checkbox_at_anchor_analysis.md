# Checkbox status at the reference commit

This is a post hoc, exploratory second analysis of the frozen 382-case Silver
sample. It does not change the LLM's eight machine-readable labels, the Gold
comparison, the sampling weights, or the original class distribution. The
display names `Creation requested`, `Move, replacement, or removal requested`,
and `Presumed pre-existing file absent` describe the same original classes
without asserting that a task was completed or that an absence is a defect.

## Evidence and decision rule

`src/extract_anchor_checkboxes_382.py` reads each case's frozen agent trace,
which records repository reads at the exact `anchor_sha`. It collects the
numbered lines returned when the agent read that case's `artifact_path`. A
literal `code_path` must appear as a separate path token; a substring of a
longer filename or identifier does not count. A checkbox is assigned only
when the path appears on a checkbox task line or in a contiguous block of
that task. Blank lines and Markdown headings break the association. If a path
occurs more than once with different checkbox states, or once with a checkbox
and once without one, the case is `unknown`: the released SpecMine row has no
source line offset that would identify which occurrence was extracted.

The statuses are `checked`, `unchecked`, and `unknown`. `unknown` also covers
unavailable commits, an artifact absent at the anchor, a path not shown in the
retained trace excerpt, and a path mention without a linked checkbox. We do
not infer a checkbox from the source `task_done` field. The per-case CSV lists
the repository, commit, task artifact, path, evidence line numbers, result,
and reason. The source `task_done` value is retained in a separate column for
comparison. Anyone can rerun the extraction offline from the released traces.

## Analysis and scope

`src/analyze_anchor_checkboxes_382.py` joins the checkbox observations to
the original LLM labels and uses the original task-status design weights.
Unknown checkbox cases remain in the full-frame denominator. The report and
tables are in `results/population_382_agentic/checkbox_at_anchor_*`.

The original sample was stratified by SpecMine's `task_done`, which is why
that field still determines the design weight. Its value should not be
silently substituted for the checkbox in the reference-commit artifact.
The joint analysis describes agent-assigned classes and observed checkboxes;
it does not establish whether a task was successfully implemented, whether
an absent path persisted in later commits, or whether a defect occurred.
