# Checkbox at the reference commit: exploratory analysis

The 382 agent classifications, their 82/90 Gold benchmark comparison, the sample, and all design weights are unchanged. This post hoc analysis reads the exact-commit task artifact already preserved in each agent trace. A checkbox is assigned only when the cited path can be linked to one checkbox state within the retained excerpt. Unknown cases remain in every denominator.

## Audit coverage

Of 382 references, 203 have a checked task, 95 have an unchecked task, and 84 have an unverified checkbox at the anchor. The latter includes unavailable commits or artifacts, missing occurrences in the trace excerpt, path mentions without a linked checkbox, and occurrences with conflicting checkbox states.

The upstream `task_done` field and the exact-commit checkbox differ in 33/298 verifiable cases. The sample was stratified by the upstream field; its original sampling weights remain valid for this cross-analysis. A mismatch does not by itself identify an error in SpecMine: the field and the anchor artifact may represent different snapshots or occurrences.

## Agent label by anchor checkbox

Counts below are sampled references. Percentages in parentheses are weighted shares of the full 51,979-reference frame, including unknown checkbox states.

| Initial agent label | Checked | Unchecked | Unknown |
| --- | ---: | ---: | ---: |
| Creation requested | 47 (12.3%) | 70 (18.4%) | 14 (3.7%) |
| Move, replacement, or removal requested | 58 (15.2%) | 8 (2.1%) | 5 (1.3%) |
| Non-file reference | 56 (14.6%) | 9 (2.4%) | 7 (1.8%) |
| External repository | 25 (6.5%) | 2 (0.5%) | 5 (1.3%) |
| Inaccessible or invalid | 0 (0.0%) | 0 (0.0%) | 50 (13.1%) |
| Presumed pre-existing file absent | 9 (2.4%) | 4 (1.0%) | 0 (0.0%) |
| Confirmed exists | 8 (2.1%) | 2 (0.5%) | 3 (0.8%) |
| Ambiguous reference | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) |

Among 131 references labeled **creation requested**, 70 (18.4% of the frame after weighting) have an unchecked anchor task, 47 (12.3%) have a checked task, and 14 (3.7%) have no verifiable checkbox. These groups sum to the original 34.3% creation-requested estimate. The checked group indicates a task/path tension to inspect, not a demonstrated defect. Among the 13 cases labeled as presuming a pre-existing file, 9 have a checked and 4 an unchecked task at the anchor; completion is not part of the original semantic class rule.

## Interpretation limits

These are joint distributions of model-assigned labels and observed checkboxes. They do not validate the semantic labels, prove that the cited file was ultimately delivered, or establish a rate of software defects. `task_done` should not be substituted for the anchor checkbox. The analysis was designed after the original classification run, so the contrasts are exploratory. The released per-case CSV records the exact commit, task artifact, path, checkbox line, and trace-derived status; `src/extract_anchor_checkboxes_382.py` regenerates it without network access.
