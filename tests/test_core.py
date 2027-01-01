"""Unit tests for dataset contracts and human-authored annotations."""
import csv
import io
import json
import unittest
from pathlib import Path

from reviewlab.core import (
    CATEGORIES, CRITERIA, ERROR_TYPES, PREFERENCES, SEVERITIES,
    ReviewValidationError, csv_safe, load_builtin_cases, load_practice_key,
    make_review, parse_uploaded_cases, records_to_csv, records_to_jsonl,
    score_totals, summarize, validate_case, validate_cases,
)

ROOT = Path(__file__).resolve().parents[1]


class CasesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = load_builtin_cases(ROOT)
        cls.key = load_practice_key(ROOT, cls.cases)

    def test_valid_builtin_examples(self):
        self.assertEqual(len(self.cases), 15)
        self.assertEqual(len(self.key), 15)

    def test_all_categories_represented(self):
        self.assertEqual({case["category"] for case in self.cases}, set(CATEGORIES))

    def test_examples_have_all_preference_types(self):
        self.assertEqual({item["preference"] for item in self.key.values()}, set(PREFERENCES))

    def test_blank_field_rejected(self):
        case = dict(self.cases[0], answer_a="   ")
        with self.assertRaisesRegex(ReviewValidationError, "answer_a cannot be blank"):
            validate_case(case)

    def test_non_string_field_rejected(self):
        case = dict(self.cases[0], prompt=4)
        with self.assertRaises(ReviewValidationError):
            validate_case(case)

    def test_invalid_case_id_rejected(self):
        case = dict(self.cases[0], case_id="a b")
        with self.assertRaises(ReviewValidationError):
            validate_case(case)

    def test_long_case_id_rejected(self):
        case = dict(self.cases[0], case_id="a" * 81)
        with self.assertRaises(ReviewValidationError):
            validate_case(case)

    def test_category_rejected(self):
        with self.assertRaises(ReviewValidationError):
            validate_case(dict(self.cases[0], category="Other"))

    def test_invalid_difficulty_rejected(self):
        with self.assertRaises(ReviewValidationError):
            validate_case(dict(self.cases[0], difficulty="Expert"))

    def test_missing_field_rejected(self):
        case = dict(self.cases[0]); del case["source_text"]
        with self.assertRaises(ReviewValidationError):
            validate_case(case)

    def test_duplicate_ids_rejected(self):
        with self.assertRaisesRegex(ReviewValidationError, "Duplicate"):
            validate_cases([self.cases[0], self.cases[0]])

    def test_list_required(self):
        with self.assertRaises(ReviewValidationError):
            validate_cases("not a list")

    def test_max_case_count(self):
        with self.assertRaises(ReviewValidationError):
            validate_cases([self.cases[0]] * 201)

    def test_empty_cases_rejected(self):
        with self.assertRaises(ReviewValidationError):
            validate_cases([])

    def test_json_import(self):
        raw = json.dumps({"cases": [self.cases[0]]}).encode("utf-8")
        self.assertEqual(len(parse_uploaded_cases(raw, "examples.json")), 1)

    def test_jsonl_import(self):
        raw = json.dumps(self.cases[0]).encode() + b"\n"
        self.assertEqual(len(parse_uploaded_cases(raw, "examples.jsonl")), 1)

    def test_utf8_bom_import(self):
        raw = b"\xef\xbb\xbf" + json.dumps([self.cases[0]]).encode()
        self.assertEqual(len(parse_uploaded_cases(raw, "examples.json")), 1)

    def test_invalid_extension_rejected(self):
        with self.assertRaises(ReviewValidationError):
            parse_uploaded_cases(b"[]", "examples.py")

    def test_upload_limit_rejected(self):
        with self.assertRaisesRegex(ReviewValidationError, "exceeds"):
            parse_uploaded_cases(b" " * 1_000_001, "examples.json")

    def test_invalid_json_rejected(self):
        with self.assertRaises(ReviewValidationError):
            parse_uploaded_cases(b"{not json}", "examples.json")

    def test_invalid_utf8_rejected(self):
        with self.assertRaises(ReviewValidationError):
            parse_uploaded_cases(b"\xff", "examples.json")

    def test_answer_key_needs_every_case(self):
        self.assertEqual(set(self.key), {item["case_id"] for item in self.cases})


class ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.case = load_builtin_cases(ROOT)[0]

    def setUp(self):
        self.scores = {answer: {crit: 3 for crit in CRITERIA} for answer in ("A", "B")}
        self.kwargs = dict(
            case=self.case, reviewer_id="sample_reviewer", preference="B", issue_target="A",
            scores=self.scores, error_type="unsupported_claim", severity="major",
            rationale="Answer A contradicts the supplied product specification.",
            evidence_note="The source says light showers only.",
            corrected_answer="The jacket is water resistant for light showers.",
            reviewed_at="2027-01-01T00:00:00+00:00",
        )

    def make(self, **kwargs):
        return make_review(**(self.kwargs | kwargs))

    def test_valid_review(self):
        record = self.make()
        self.assertEqual(record["case_id"], "G001")
        self.assertEqual(record["review_method"], "human")

    def test_valid_no_issue_review(self):
        record = self.make(issue_target="Neither", error_type="none", severity="none", corrected_answer="", evidence_note="")
        self.assertEqual(record["error_type"], "none")

    def test_missing_correction_with_issue(self):
        with self.assertRaisesRegex(ReviewValidationError, "corrected answer"):
            self.make(corrected_answer="")

    def test_major_issue_needs_evidence(self):
        with self.assertRaisesRegex(ReviewValidationError, "evidence note"):
            self.make(evidence_note="")

    def test_minor_issue_can_skip_evidence(self):
        self.assertEqual(self.make(severity="minor", evidence_note="")["severity"], "minor")

    def test_critical_issue_needs_evidence(self):
        with self.assertRaises(ReviewValidationError):
            self.make(severity="critical", evidence_note="")

    def test_error_severity_mismatch_fails(self):
        with self.assertRaises(ReviewValidationError):
            self.make(severity="none")

    def test_none_error_with_severity_fails(self):
        with self.assertRaises(ReviewValidationError):
            self.make(error_type="none")

    def test_invalid_preference(self):
        with self.assertRaises(ReviewValidationError):
            self.make(preference="C")

    def test_both_tie_and_neither_allowed(self):
        for preference in ("Tie", "Neither"):
            with self.subTest(preference=preference):
                self.assertEqual(self.make(preference=preference)["preference"], preference)

    def test_neither_without_issue_rejected(self):
        with self.assertRaises(ReviewValidationError):
            self.make(preference="Neither", issue_target="Neither", error_type="none", severity="none", corrected_answer="")

    def test_error_cannot_have_neither_target(self):
        with self.assertRaises(ReviewValidationError):
            self.make(issue_target="Neither")

    def test_no_issue_cannot_target_response(self):
        with self.assertRaises(ReviewValidationError):
            self.make(issue_target="A", error_type="none", severity="none", corrected_answer="")

    def test_invalid_issue_target(self):
        with self.assertRaises(ReviewValidationError):
            self.make(issue_target="C")

    def test_invalid_error_type(self):
        with self.assertRaises(ReviewValidationError):
            self.make(error_type="very_bad")

    def test_invalid_severity(self):
        with self.assertRaises(ReviewValidationError):
            self.make(severity="moderate")

    def test_rationale_must_be_long_enough(self):
        with self.assertRaises(ReviewValidationError):
            self.make(rationale="Wrong.")

    def test_long_rationale_rejected(self):
        with self.assertRaises(ReviewValidationError):
            self.make(rationale="a" * 20_001)

    def test_blank_reviewer_rejected(self):
        with self.assertRaises(ReviewValidationError):
            self.make(reviewer_id=" ")

    def test_bool_score_rejected(self):
        scores = {a: dict(g) for a, g in self.scores.items()}; scores["A"]["accuracy"] = True
        with self.assertRaises(ReviewValidationError):
            self.make(scores=scores)

    def test_score_outside_range_rejected(self):
        scores = {a: dict(g) for a, g in self.scores.items()}; scores["B"]["accuracy"] = 6
        with self.assertRaises(ReviewValidationError):
            self.make(scores=scores)

    def test_missing_score_rejected(self):
        scores = {a: dict(g) for a, g in self.scores.items()}; del scores["A"]["accuracy"]
        with self.assertRaises(ReviewValidationError):
            self.make(scores=scores)

    def test_score_totals(self):
        totals = score_totals(self.make())
        self.assertEqual(totals, {"A": 15, "B": 15})

    def test_review_result_not_based_on_score_total(self):
        scores = {a: dict(g) for a, g in self.scores.items()}
        scores["A"]["accuracy"] = 5
        record = self.make(scores=scores, preference="B")
        self.assertEqual(record["preference"], "B")
        self.assertGreater(score_totals(record)["A"], score_totals(record)["B"])

    def test_review_method_human_only(self):
        self.assertEqual(self.make()["review_method"], "human")

    def test_current_timestamp_exists(self):
        self.assertIn("+00:00", self.make(reviewed_at=None)["reviewed_at"])

    def test_trimmed_strings(self):
        record = self.make(corrected_answer=" Corrected. ")
        self.assertEqual(record["corrected_answer"], "Corrected.")


class ReportsTests(unittest.TestCase):
    def setUp(self):
        review_harness = ReviewTests()
        review_harness.case = load_builtin_cases(ROOT)[0]
        review_harness.setUp()
        self.make = review_harness.make
    def test_zero_reviews(self):
        result = summarize({}, ["G001"], {})
        self.assertEqual(result["reviewed"], 0)
        self.assertIsNone(result["practice_key_agreement_percent"])

    def test_key_agreement_match(self):
        review = self.make(preference="B")
        result = summarize({"G001": review}, ["G001"], {"G001": {"preference": "B"}})
        self.assertEqual(result["practice_key_agreement_percent"], 100.0)

    def test_key_agreement_mismatch(self):
        review = self.make(preference="A")
        result = summarize({"G001": review}, ["G001"], {"G001": {"preference": "B"}})
        self.assertEqual(result["practice_key_agreement_percent"], 0.0)

    def test_custom_cases_not_counted_in_key_agreement(self):
        review = self.make()
        result = summarize({"G001": review}, ["G001"], {})
        self.assertEqual(result["practice_key_cases"], 0)
        self.assertIsNone(result["practice_key_agreement_percent"])

    def test_only_selected_ids_in_export(self):
        review = self.make()
        self.assertEqual(records_to_jsonl({"G001": review}, ["G002"]), "")

    def test_jsonl_round_trip(self):
        review = self.make()
        raw = records_to_jsonl({"G001": review}, ["G001"])
        self.assertEqual(json.loads(raw)["case_id"], "G001")

    def test_csv_round_trip(self):
        review = self.make()
        raw = records_to_csv({"G001": review}, ["G001"])
        rows = list(csv.DictReader(io.StringIO(raw)))
        self.assertEqual(rows[0]["case_id"], "G001")
        self.assertEqual(rows[0]["B_calibration"], "3")

    def test_csv_formula_injection_guard(self):
        review = self.make(rationale="=HYPERLINK(\"danger\") is invalid here")
        raw = records_to_csv({"G001": review}, ["G001"])
        row = next(csv.DictReader(io.StringIO(raw)))
        self.assertTrue(row["rationale"].startswith("'="))

    def test_csv_formula_injection_leading_whitespace(self):
        for value in ("=1+1", " +2", "\t@SUM(1)", "-1", "\n=CMD"):
            with self.subTest(value=value):
                self.assertTrue(csv_safe(value).startswith("'"))

    def test_csv_normal_text_not_prefixed(self):
        self.assertEqual(csv_safe("Normal explanation"), "Normal explanation")

    def test_preference_breakdown(self):
        review = self.make(preference="Neither")
        result = summarize({"G001": review}, ["G001"], {})
        self.assertEqual(result["preferences"]["Neither"], 1)


if __name__ == "__main__":
    unittest.main()
