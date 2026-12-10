"""Extract task checkboxes from the frozen, exact-commit Silver traces.

This is a post hoc descriptive analysis. It does not alter the model labels or
infer implementation success from a checked task. If the cited path cannot be
linked unambiguously to a checkbox in the retained trace excerpt, status is
unknown. The source SpecMine task_done field is kept separately for comparison.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "data/population_sample_382/specpath_population_sample_382.csv"
PREDICTIONS = ROOT / "outputs/population_382_agentic/predictions.jsonl"
TRACES = ROOT / "outputs/population_382_agentic/traces"
OUTPUT = ROOT / "data/population_sample_382/specpath_checkbox_at_anchor_382.csv"
CHECKBOX = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+\[([ xX])\]\s*")
HEADING = re.compile(r"^\s*#{1,6}\s")
NUMBERED_LINE = re.compile(r"^(\d+): ?(.*)$")
PATH_CHARACTER = re.compile(r"[A-Za-z0-9_./\\*?\-]")
FIELDS = [
    "sample_id", "repo_name", "anchor_sha", "artifact_path", "code_path",
    "agent_label_original", "task_done_specmine", "checkbox_at_anchor",
    "assessment_reason", "evidence_source", "checkbox_line_numbers",
    "path_line_numbers", "sampling_weight",
]


def token_hit(line: str, path: str) -> bool:
    """Reject a path that is only a substring of a longer path or token."""
    start = 0
    while (position := line.find(path, start)) >= 0:
        before = line[position - 1] if position else ""
        after = line[position + len(path): position + len(path) + 1]
        if not PATH_CHARACTER.search(before) and not PATH_CHARACTER.search(after):
            return True
        start = position + 1
    return False


def trace_lines(sample_id: str, repository: str, anchor_sha: str, artifact_path: str) -> tuple[str, dict[int, str]]:
    events = [json.loads(line) for line in (TRACES / f"{sample_id}.jsonl").read_text(encoding="utf-8").splitlines() if line]
    reads = [
        event["result"] for event in events
        if event.get("event") == "function_result"
        and event.get("name") == "read_file"
        and event.get("result", {}).get("path") == artifact_path
    ]
    for read in reads:
        if read.get("repository") != repository or read.get("anchor_sha") != anchor_sha:
            raise ValueError(f"Trace does not match the sampled repository and anchor: {sample_id}")
    found = [read for read in reads if read.get("status") == "found"]
    if not found:
        status = reads[0].get("status", "unavailable") if reads else "unavailable"
        return status, {}
    lines: dict[int, str] = {}
    for read in found:
        for raw in read.get("content", "").splitlines():
            match = NUMBERED_LINE.match(raw)
            if match:
                lines[int(match.group(1))] = match.group(2)
    return "found", lines


def assess(path: str, lines: dict[int, str]) -> tuple[str, str, list[int], list[int]]:
    hits: list[tuple[int, tuple[int, str] | None]] = []
    for number, line in sorted(lines.items()):
        if not token_hit(line, path):
            continue
        owner = None
        same_block = not bool(HEADING.match(line))
        for preceding in range(number, max(0, number - 12) - 1, -1):
            text = lines.get(preceding)
            if text is None:
                break  # The retained trace excerpt has a gap.
            checkbox = CHECKBOX.match(text)
            if checkbox:
                if same_block:
                    owner = (preceding, "checked" if checkbox.group(1).lower() == "x" else "unchecked")
                break
            if preceding < number and (not text.strip() or HEADING.match(text)):
                break
        hits.append((number, owner))

    path_lines = [number for number, _ in hits]
    direct = [(number, owner) for number, owner in hits if owner and number == owner[0]]
    usable = [(number, owner) for number, owner in hits if owner]
    checkbox_lines = sorted({owner[0] for _, owner in usable})
    states = {owner[1] if owner else "no_checkbox" for _, owner in hits}
    if not hits:
        return "unknown", "occurrence_not_in_trace", [], []
    if not usable:
        return "unknown", "no_linked_checkbox", [], path_lines
    if len(states) > 1:
        return "unknown", "multiple_or_unlinked_occurrences", checkbox_lines, path_lines
    return states.pop(), "direct_checkbox" if direct else "same_block_continuation", checkbox_lines, path_lines


def main() -> None:
    with SAMPLE.open(newline="", encoding="utf-8") as handle:
        samples = list(csv.DictReader(handle))
    predictions = {
        row["review_id"]: row["classification"]
        for row in (json.loads(line) for line in PREDICTIONS.read_text(encoding="utf-8").splitlines() if line)
    }
    if len(samples) != 382 or len(predictions) != 382 or len({r["sample_id"] for r in samples}) != 382:
        raise ValueError("Expected 382 unique sample cases and predictions")
    rows = []
    for case in samples:
        sample_id = case["sample_id"]
        access, lines = trace_lines(sample_id, case["repo_name"], case["anchor_sha"], case["artifact_path"])
        if access == "found":
            status, reason, checkbox_lines, path_lines = assess(case["code_path"], lines)
        else:
            status = "unknown"
            reason = "artifact_not_found_at_anchor" if access == "not_found_at_anchor" else "anchor_unavailable"
            checkbox_lines, path_lines = [], []
        rows.append({
            "sample_id": sample_id,
            "repo_name": case["repo_name"],
            "anchor_sha": case["anchor_sha"],
            "artifact_path": case["artifact_path"],
            "code_path": case["code_path"],
            "agent_label_original": predictions[sample_id],
            "task_done_specmine": case["task_done"],
            "checkbox_at_anchor": status,
            "assessment_reason": reason,
            "evidence_source": "frozen_agent_trace",
            "checkbox_line_numbers": ";".join(map(str, checkbox_lines)),
            "path_line_numbers": ";".join(map(str, path_lines)),
            "sampling_weight": case["sampling_weight"],
        })
    with OUTPUT.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({"cases": len(rows), "output": str(OUTPUT.relative_to(ROOT))}))


if __name__ == "__main__":
    main()
