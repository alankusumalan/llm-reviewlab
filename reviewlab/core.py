"""Pure-Python case validation, annotation rules, reports, and exports.

This module never calls an LLM and never executes the candidate answers.
"""

from __future__ import annotations

import csv
import io
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

CRITERIA = (
    "accuracy",
    "instruction_following",
    "relevance",
    "clarity",
    "calibration",
)
PREFERENCES = ("A", "B", "Tie", "Neither")
ERROR_TYPES = (
    "none",
    "unsupported_claim",
    "reasoning_error",
    "arithmetic_error",
    "code_bug",
    "instruction_violation",
    "irrelevant_answer",
    "overconfidence",
    "incomplete_answer",
    "other",
)
SEVERITIES = ("none", "minor", "major", "critical")
ISSUE_TARGETS = ("A", "B", "Both", "Neither")
CATEGORIES = (
    "Factual Grounding",
    "Quantitative Reasoning",
    "Instruction Following",
    "Code Review",
    "Answer Calibration",
)
MAX_UPLOAD_BYTES = 1_000_000
MAX_CASES = 200
MAX_TEXT_CHARS = 12_000
MAX_RECORD_TEXT = 20_000

REQUIRED_CASE_FIELDS = (
    "case_id", "category", "prompt", "source_title", "source_text", "answer_a", "answer_b"
)


class ReviewValidationError(ValueError):
    """Raised for invalid practice cases or human reviews."""


def _bounded_text(value: Any, field: str, *, limit: int = MAX_TEXT_CHARS) -> str:
    if not isinstance(value, str):
        raise ReviewValidationError(f"{field} must be text.")
    result = value.strip()
    if not result:
        raise ReviewValidationError(f"{field} cannot be blank.")
    if len(result) > limit:
        raise ReviewValidationError(f"{field} exceeds {limit:,} characters.")
    return result


def validate_case(case: Any) -> dict[str, str]:
    """Return a normalized safe-to-display case dictionary."""
    if not isinstance(case, dict):
        raise ReviewValidationError("Each case must be a JSON object.")
    record = {name: _bounded_text(case.get(name), name) for name in REQUIRED_CASE_FIELDS}
    if len(record["case_id"]) > 80 or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_:." for c in record["case_id"]):
        raise ReviewValidationError("case_id must be 1–80 characters: letters, digits, _, -, :, or .")
    if record["category"] not in CATEGORIES:
        raise ReviewValidationError(f"category must be one of: {', '.join(CATEGORIES)}")
    record["difficulty"] = _bounded_text(case.get("difficulty", "Intermediate"), "difficulty", limit=40)
    if record["difficulty"] not in ("Beginner", "Intermediate", "Advanced"):
        raise ReviewValidationError("difficulty must be Beginner, Intermediate, or Advanced.")
    return record


def validate_cases(raw: Any) -> list[dict[str, str]]:
    if isinstance(raw, dict) and "cases" in raw:
        raw = raw["cases"]
    if not isinstance(raw, list):
        raise ReviewValidationError("Provide a JSON array of cases, or an object with a 'cases' array.")
    if not 1 <= len(raw) <= MAX_CASES:
        raise ReviewValidationError(f"A dataset must contain 1–{MAX_CASES} cases.")
    cases = [validate_case(item) for item in raw]
    ids = [case["case_id"] for case in cases]
    if len(ids) != len(set(ids)):
        raise ReviewValidationError("Duplicate case_id values are not allowed.")
    return cases


def parse_uploaded_cases(content: bytes, filename: str) -> list[dict[str, str]]:
    """Parse JSON or JSONL; accept only review case fields, not executable code."""
    if len(content) > MAX_UPLOAD_BYTES:
        raise ReviewValidationError("The uploaded file exceeds 1 MB.")
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ReviewValidationError("Upload a UTF-8 file.") from exc
    suffix = Path(filename).suffix.lower()
    if suffix not in (".json", ".jsonl"):
        raise ReviewValidationError("Only .json and .jsonl files are supported.")
    try:
        if suffix == ".jsonl":
            lines = [line for line in text.splitlines() if line.strip()]
            raw = [json.loads(line) for line in lines]
        else:
            raw = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ReviewValidationError(f"Invalid JSON: {exc}") from exc
    return validate_cases(raw)


def load_builtin_cases(root: Path) -> list[dict[str, str]]:
    with (root / "sample_data" / "cases.json").open(encoding="utf-8") as fh:
        return validate_cases(json.load(fh))


def load_practice_key(root: Path, cases: list[dict[str, str]]) -> dict[str, dict[str, str]]:
    with (root / "sample_data" / "practice_key.json").open(encoding="utf-8") as fh:
        raw = json.load(fh)
    if not isinstance(raw, dict) or set(raw) != {case["case_id"] for case in cases}:
        raise ReviewValidationError("Practice key does not match built-in cases.")
    for case_id, entry in raw.items():
        if not isinstance(entry, dict) or entry.get("preference") not in PREFERENCES:
            raise ReviewValidationError(f"Invalid practice preference for {case_id}.")
        _bounded_text(entry.get("explanation"), "explanation")
    return raw


def _validate_scores(scores: Any) -> dict[str, dict[str, int]]:
    if not isinstance(scores, Mapping) or set(scores) != {"A", "B"}:
        raise ReviewValidationError("Provide rubric scores for both A and B.")
    cleaned: dict[str, dict[str, int]] = {}
    for candidate in ("A", "B"):
        group = scores[candidate]
        if not isinstance(group, Mapping) or set(group) != set(CRITERIA):
            raise ReviewValidationError(f"Candidate {candidate} requires every rubric criterion.")
        cleaned[candidate] = {}
        for criterion in CRITERIA:
            value = group[criterion]
            if type(value) is not int or not 1 <= value <= 5:
                raise ReviewValidationError("All rubric scores must be integers from 1 to 5.")
            cleaned[candidate][criterion] = value
    return cleaned


def make_review(
    *,
    case: Mapping[str, str],
    reviewer_id: str,
    preference: str,
    issue_target: str,
    scores: Mapping[str, Mapping[str, int]],
    error_type: str,
    severity: str,
    rationale: str,
    evidence_note: str,
    corrected_answer: str,
    reviewed_at: str | None = None,
) -> dict[str, Any]:
    """Validate a human review; no AI-generated quality judgments are implied."""
    case_data = validate_case(dict(case))
    reviewer_id = _bounded_text(reviewer_id, "reviewer_id", limit=60)
    if preference not in PREFERENCES:
        raise ReviewValidationError("Choose A, B, Tie, or Neither.")
    if issue_target not in ISSUE_TARGETS:
        raise ReviewValidationError("Issue target must be A, B, Both, or Neither.")
    if error_type not in ERROR_TYPES:
        raise ReviewValidationError("Choose a known error type.")
    if severity not in SEVERITIES:
        raise ReviewValidationError("Choose a known severity.")
    if (error_type == "none") != (issue_target == "Neither"):
        raise ReviewValidationError("Specify A/B/Both for an issue, or Neither when no issue exists.")
    if preference == "Neither" and error_type == "none":
        raise ReviewValidationError("Choosing Neither requires an identified issue and a correction.")
    if (error_type == "none") != (severity == "none"):
        raise ReviewValidationError("Set both error type and severity to 'none', or set both to an issue.")
    rationale = _bounded_text(rationale, "rationale", limit=MAX_RECORD_TEXT)
    if len(rationale) < 20:
        raise ReviewValidationError("Explain your preference in at least 20 characters.")
    if not isinstance(evidence_note, str) or len(evidence_note) > MAX_RECORD_TEXT:
        raise ReviewValidationError("evidence_note must be text under 20,000 characters.")
    if not isinstance(corrected_answer, str) or len(corrected_answer) > MAX_RECORD_TEXT:
        raise ReviewValidationError("corrected_answer must be text under 20,000 characters.")
    if error_type != "none" and not corrected_answer.strip():
        raise ReviewValidationError("Provide a corrected answer whenever you report an error.")
    if severity in ("major", "critical") and not evidence_note.strip():
        raise ReviewValidationError("Major and critical findings require an evidence note.")
    if reviewed_at is None:
        reviewed_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if not isinstance(reviewed_at, str) or not reviewed_at:
        raise ReviewValidationError("reviewed_at must be a timestamp string.")
    return {
        "case_id": case_data["case_id"],
        "category": case_data["category"],
        "reviewer_id": reviewer_id,
        "preference": preference,
        "issue_target": issue_target,
        "scores": _validate_scores(scores),
        "error_type": error_type,
        "severity": severity,
        "rationale": rationale.strip(),
        "evidence_note": evidence_note.strip(),
        "corrected_answer": corrected_answer.strip(),
        "reviewed_at": reviewed_at,
        "review_method": "human",
    }


def score_totals(review: Mapping[str, Any]) -> dict[str, int]:
    return {answer: sum(review["scores"][answer][criterion] for criterion in CRITERIA) for answer in ("A", "B")}


def summarize(reviews: Mapping[str, Mapping[str, Any]], case_ids: list[str], practice_key: Mapping[str, Mapping[str, str]]) -> dict[str, Any]:
    """Practice-key agreement is NOT human inter-annotator agreement or model accuracy."""
    visible = [reviews[case_id] for case_id in case_ids if case_id in reviews]
    keyed = [record for record in visible if record["case_id"] in practice_key]
    matches = sum(record["preference"] == practice_key[record["case_id"]]["preference"] for record in keyed)
    return {
        "total_cases": len(case_ids),
        "reviewed": len(visible),
        "remaining": len(case_ids) - len(visible),
        "practice_key_cases": len(keyed),
        "practice_key_matches": matches,
        "practice_key_agreement_percent": round(matches / len(keyed) * 100, 1) if keyed else None,
        "error_types": dict(Counter(record["error_type"] for record in visible)),
        "categories": dict(Counter(record["category"] for record in visible)),
        "preferences": dict(Counter(record["preference"] for record in visible)),
    }


def records_to_jsonl(reviews: Mapping[str, Mapping[str, Any]], selected_case_ids: list[str]) -> str:
    return "".join(json.dumps(reviews[case_id], ensure_ascii=False, sort_keys=True) + "\n" for case_id in selected_case_ids if case_id in reviews)


def csv_safe(value: Any) -> str:
    """Prevent spreadsheet formula execution when opening an exported CSV."""
    rendered = str(value)
    if rendered.lstrip(" \t\r\n").startswith(("=", "+", "-", "@")):
        return "'" + rendered
    return rendered


def records_to_csv(reviews: Mapping[str, Mapping[str, Any]], selected_case_ids: list[str]) -> str:
    output = io.StringIO(newline="")
    headers = ["case_id", "category", "reviewer_id", "preference", "issue_target", "error_type", "severity", "rationale", "evidence_note", "corrected_answer", "reviewed_at", "review_method"] + [f"{answer}_{criterion}" for answer in ("A", "B") for criterion in CRITERIA]
    writer = csv.DictWriter(output, fieldnames=headers, lineterminator="\n")
    writer.writeheader()
    for case_id in selected_case_ids:
        if case_id not in reviews:
            continue
        record = reviews[case_id]
        row: dict[str, Any] = {field: csv_safe(record.get(field, "")) for field in headers if not field.startswith(("A_", "B_"))}
        for answer in ("A", "B"):
            for criterion in CRITERIA:
                row[f"{answer}_{criterion}"] = record["scores"][answer][criterion]
        writer.writerow(row)
    return output.getvalue()


def case_is_reviewed(case_id: str, reviews: Mapping[str, Any]) -> bool:
    return case_id in reviews
