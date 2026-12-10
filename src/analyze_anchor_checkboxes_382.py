"""Summarize the post hoc checkbox analysis without changing Silver labels."""

from __future__ import annotations

import csv
import json
import math
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "data/population_sample_382/specpath_checkbox_at_anchor_382.csv"
SAMPLE = ROOT / "data/population_sample_382/specpath_population_sample_382.csv"
RESULTS = ROOT / "results/population_382_agentic"
N = 51_979
STATUS = ("checked", "unchecked", "unknown")
LABELS = {
    "expected_absence_create": "Creation requested",
    "expected_absence_move_or_delete": "Move, replacement, or removal requested",
    "non_file_reference": "Non-file reference",
    "external_repository_reference": "External repository",
    "inaccessible_or_invalid": "Inaccessible or invalid",
    "confirmed_missing_problematic": "Presumed pre-existing file absent",
    "confirmed_exists": "Confirmed exists",
    "ambiguous_reference": "Ambiguous reference",
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def summarize() -> dict:
    audit = read_csv(AUDIT)
    sample = read_csv(SAMPLE)
    by_id = {row["sample_id"]: row for row in sample}
    if len(audit) != 382 or len(by_id) != 382 or {r["sample_id"] for r in audit} != set(by_id):
        raise ValueError("Checkbox audit must contain exactly the frozen 382 sample IDs")
    if set(row["checkbox_at_anchor"] for row in audit) - set(STATUS):
        raise ValueError("Unknown checkbox status")
    if set(row["agent_label_original"] for row in audit) - set(LABELS):
        raise ValueError("Unexpected agent label")
    rows = []
    for row in audit:
        case = by_id[row["sample_id"]]
        for column, audit_column in (("repo_name", "repo_name"), ("anchor_sha", "anchor_sha"),
                                     ("artifact_path", "artifact_path"), ("code_path", "code_path"),
                                     ("task_done", "task_done_specmine")):
            if case[column] != row[audit_column]:
                raise ValueError(f"Audit/sample mismatch: {row['sample_id']} {column}")
        weight = float(case["sampling_weight"])
        if not math.isclose(weight, float(row["sampling_weight"]), rel_tol=1e-12):
            raise ValueError(f"Changed design weight: {row['sample_id']}")
        rows.append({**row, "weight": weight})
    if not math.isclose(sum(row["weight"] for row in rows), N, rel_tol=1e-12):
        raise ValueError("Design weights do not sum to the population size")

    class_status = []
    for label, display in LABELS.items():
        class_rows = [row for row in rows if row["agent_label_original"] == label]
        class_weight = sum(row["weight"] for row in class_rows)
        for state in STATUS:
            group = [row for row in class_rows if row["checkbox_at_anchor"] == state]
            group_weight = sum(row["weight"] for row in group)
            class_status.append({
                "agent_label_original": label,
                "display_label": display,
                "checkbox_at_anchor": state,
                "sample_n": len(group),
                "weighted_frame_percent": 100 * group_weight / N,
                "weighted_within_class_percent": 100 * group_weight / class_weight if class_weight else 0,
            })

    status_counts = Counter(row["checkbox_at_anchor"] for row in rows)
    reason_counts = Counter(row["assessment_reason"] for row in rows)
    mismatch = [row for row in rows if row["checkbox_at_anchor"] != "unknown"
                and (row["checkbox_at_anchor"] == "checked") != (row["task_done_specmine"] == "1")]
    source_vs_anchor = [
        {"task_done_specmine": done, "checkbox_at_anchor": state,
         "sample_n": sum(row["task_done_specmine"] == done and row["checkbox_at_anchor"] == state for row in rows)}
        for done in ("0", "1") for state in STATUS
    ]
    creation = [entry for entry in class_status if entry["agent_label_original"] == "expected_absence_create"]
    return {
        "design": "post_hoc_descriptive_exact_anchor_checkbox_analysis",
        "sample_n": len(rows),
        "population_n": N,
        "original_agent_labels_and_weights_changed": False,
        "checkbox_counts": dict(status_counts),
        "assessment_reason_counts": dict(reason_counts),
        "task_done_specmine_vs_anchor_checkbox": source_vs_anchor,
        "mismatch_among_verifiable": {"n": len(mismatch), "denominator": len(rows) - status_counts["unknown"],
                                      "case_ids": [row["sample_id"] for row in mismatch]},
        "class_by_checkbox": class_status,
        "creation_requested_by_checkbox": creation,
    }


def write_outputs(summary: dict) -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "checkbox_at_anchor_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    with (RESULTS / "checkbox_at_anchor_by_class.csv").open("w", newline="", encoding="utf-8") as handle:
        fields = ("agent_label_original", "display_label", "checkbox_at_anchor", "sample_n",
                  "weighted_frame_percent", "weighted_within_class_percent")
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(summary["class_by_checkbox"])

    cells = {(row["agent_label_original"], row["checkbox_at_anchor"]): row for row in summary["class_by_checkbox"]}
    creation = {state: cells[("expected_absence_create", state)] for state in STATUS}
    problematic = {state: cells[("confirmed_missing_problematic", state)] for state in STATUS}
    lines = [
        "# Checkbox at the reference commit: exploratory analysis",
        "",
        "The 382 agent classifications, their 82/90 Gold benchmark comparison, the sample, and all design weights are unchanged. This post hoc analysis reads the exact-commit task artifact already preserved in each agent trace. A checkbox is assigned only when the cited path can be linked to one checkbox state within the retained excerpt. Unknown cases remain in every denominator.",
        "",
        "## Audit coverage",
        "",
        f"Of 382 references, {summary['checkbox_counts'].get('checked', 0)} have a checked task, {summary['checkbox_counts'].get('unchecked', 0)} have an unchecked task, and {summary['checkbox_counts'].get('unknown', 0)} have an unverified checkbox at the anchor. The latter includes unavailable commits or artifacts, missing occurrences in the trace excerpt, path mentions without a linked checkbox, and occurrences with conflicting checkbox states.",
        "",
        "The upstream `task_done` field and the exact-commit checkbox differ in "
        f"{summary['mismatch_among_verifiable']['n']}/{summary['mismatch_among_verifiable']['denominator']} verifiable cases. "
        "The sample was stratified by the upstream field; its original sampling weights remain valid for this cross-analysis. A mismatch does not by itself identify an error in SpecMine: the field and the anchor artifact may represent different snapshots or occurrences.",
        "",
        "## Agent label by anchor checkbox",
        "",
        "Counts below are sampled references. Percentages in parentheses are weighted shares of the full 51,979-reference frame, including unknown checkbox states.",
        "",
        "| Initial agent label | Checked | Unchecked | Unknown |",
        "| --- | ---: | ---: | ---: |",
    ]
    for label, display in LABELS.items():
        values = [cells[(label, state)] for state in STATUS]
        lines.append("| " + display + " | " + " | ".join(f"{v['sample_n']} ({v['weighted_frame_percent']:.1f}%)" for v in values) + " |")
    lines += [
        "",
        "Among 131 references labeled **creation requested**, "
        f"{creation['unchecked']['sample_n']} ({creation['unchecked']['weighted_frame_percent']:.1f}% of the frame after weighting) have an unchecked anchor task, "
        f"{creation['checked']['sample_n']} ({creation['checked']['weighted_frame_percent']:.1f}%) have a checked task, and "
        f"{creation['unknown']['sample_n']} ({creation['unknown']['weighted_frame_percent']:.1f}%) have no verifiable checkbox. "
        "These groups sum to the original 34.3% creation-requested estimate. The checked group indicates a task/path tension to inspect, not a demonstrated defect. "
        f"Among the 13 cases labeled as presuming a pre-existing file, {problematic['checked']['sample_n']} have a checked and "
        f"{problematic['unchecked']['sample_n']} an unchecked task at the anchor; completion is not part of the original semantic class rule.",
        "",
        "## Interpretation limits",
        "",
        "These are joint distributions of model-assigned labels and observed checkboxes. They do not validate the semantic labels, prove that the cited file was ultimately delivered, or establish a rate of software defects. `task_done` should not be substituted for the anchor checkbox. The analysis was designed after the original classification run, so the contrasts are exploratory. The released per-case CSV records the exact commit, task artifact, path, checkbox line, and trace-derived status; `src/extract_anchor_checkboxes_382.py` regenerates it without network access.",
    ]
    (RESULTS / "checkbox_at_anchor_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    output = summarize()
    write_outputs(output)
    print(json.dumps({"sample_n": output["sample_n"], "checkbox_counts": output["checkbox_counts"],
                      "mismatch_n": output["mismatch_among_verifiable"]["n"]}, indent=2))
