import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import report_evals  # noqa: E402
import run_evals  # noqa: E402


def review(reviewer, candidate_label, quality, candidate_status="pass", baseline_status="pass"):
    baseline_label = "B" if candidate_label == "A" else "A"
    return {
        "reviewer": reviewer,
        "order": {candidate_label: "candidate", baseline_label: "baseline"},
        "output": "raw reviewer text",
        "verdict": {
            "quality": quality,
            "reason": "why",
            "delivery": {
                candidate_label: {"status": candidate_status, "reason": "c"},
                baseline_label: {"status": baseline_status, "reason": "b"},
            },
        },
    }


def case(case_id, reviews, expected=2, **extra):
    return {
        "id": case_id,
        "mode": "mushrooms + mescaline",
        "kind": "text",
        "task": "Homepage line",
        "prompt": "full prompt evidence",
        "reviews_expected": expected,
        "reviews": reviews,
        **extra,
    }


def evidence(*cases):
    return {"schema_version": 1, "method": "blind paired review", "cases": list(cases)}


def by_id(report):
    return {row["id"]: row for row in report["cases"]}


class OutcomeTest(unittest.TestCase):
    def test_swapped_orders_resolve_to_the_candidate_arm(self):
        # Candidate is A in one review and B in the other; both prefer the candidate.
        report = report_evals.build_report(evidence(
            case(1, [review("r1", "A", "A"), review("r1", "B", "B")], note="kept"),
        ))

        row = by_id(report)[1]
        self.assertEqual("win", row["quality"])
        self.assertEqual({"candidate": "pass", "baseline": "pass"}, row["delivery"])
        self.assertEqual("full prompt evidence", row["prompt"])
        self.assertEqual("raw reviewer text", row["reviews"][0]["output"])
        self.assertEqual("kept", row["note"])

    def test_failed_check_fails_delivery_without_erasing_quality(self):
        report = report_evals.build_report(evidence(
            case(1, [review("r1", "A", "A"), review("r2", "B", "B")], checks={"candidate": False}),
        ))

        row = by_id(report)[1]
        self.assertEqual("win", row["quality"])
        self.assertEqual({"candidate": "fail", "baseline": "pass"}, row["delivery"])

    def test_missing_review_or_unjudged_vote_is_unjudged_and_unverified(self):
        report = report_evals.build_report(evidence(
            case(1, [review("r1", "A", "A")]),
            case(2, [review("r1", "A", "tie"), review("r2", "B", "unjudged")]),
        ))

        rows = by_id(report)
        self.assertEqual("unjudged", rows[1]["quality"])
        self.assertEqual({"candidate": "unverified", "baseline": "unverified"}, rows[1]["delivery"])
        self.assertEqual("unjudged", rows[2]["quality"])
        summary = report["summary"][0]
        self.assertEqual(0, summary["quality"]["ties"])
        self.assertEqual(2, summary["quality"]["unjudged"])
        self.assertEqual(1, summary["delivery"]["candidate"]["pass"])
        self.assertEqual(1, summary["delivery"]["candidate"]["unverified"])

    def test_conflicting_votes_and_statuses_are_disagreement_and_split(self):
        report = report_evals.build_report(evidence(
            case(1, [review("r1", "A", "A", candidate_status="fail"), review("r1", "B", "A")]),
        ))

        row = by_id(report)[1]
        self.assertEqual("disagreement", row["quality"])
        self.assertEqual({"candidate": "split", "baseline": "pass"}, row["delivery"])

    def test_exact_control_takes_direct_checks(self):
        report = report_evals.build_report(evidence(
            case(1, [], expected=0, kind="browser", checks={"candidate": True, "baseline": False}),
        ))

        row = by_id(report)[1]
        self.assertEqual("exact_control", row["quality"])
        self.assertEqual({"candidate": "pass", "baseline": "fail"}, row["delivery"])

    def test_summary_rows_split_by_mode_and_kind(self):
        report = report_evals.build_report(evidence(
            case(1, [review("r1", "A", "B"), review("r2", "B", "A")]),
            case(2, [review("r1", "A", "B"), review("r2", "B", "A")], kind="browser"),
            case(3, [review("r1", "A", "tie"), review("r2", "B", "tie")], mode="mushrooms"),
        ))

        rows = {(row["mode"], row["kind"]): row for row in report["summary"]}
        self.assertEqual(
            {("mushrooms + mescaline", "text"), ("mushrooms + mescaline", "browser"), ("mushrooms", "text")},
            set(rows),
        )
        self.assertEqual(1, rows[("mushrooms + mescaline", "browser")]["quality"]["losses"])
        self.assertEqual(1, rows[("mushrooms", "text")]["quality"]["ties"])
        self.assertEqual("blind paired review", report["method"])


class ContractTest(unittest.TestCase):
    def assertRejected(self, data, message):
        with self.assertRaisesRegex(ValueError, message):
            report_evals.build_report(data)

    def test_same_reviewer_cannot_vote_twice_in_one_order(self):
        self.assertRejected(
            evidence(case(1, [review("r1", "A", "A"), review("r1", "A", "B")])),
            "duplicate review by r1",
        )

    def test_malformed_evidence_is_rejected(self):
        bad_order = review("r1", "A", "A")
        bad_order["order"] = {"A": "candidate", "B": "candidate"}
        malformed_order = {**bad_order, "order": {"A": "candidate", "B": None}}
        bad_status = review("r1", "A", "A", baseline_status="ok")
        too_many = [review("r1", "A", "A"), review("r1", "B", "B"), review("r2", "A", "A")]
        for data, message in (
            (evidence(case(1, []), case("1", [])), "Duplicate case id"),
            (evidence(case(1, [], expected=0)), "exact control needs"),
            (evidence(case(1, [bad_order])), "order must map"),
            (evidence(case(1, [malformed_order])), "order must map"),
            (evidence(case(1, [bad_status])), "status must be one of"),
            (evidence(case(1, too_many)), "exceed reviews_expected"),
            (evidence(case(1, [], expected=True)), "reviews_expected must be"),
            ({**evidence(), "schema_version": 2}, "schema_version"),
            ({**evidence(), "schema_version": True}, "schema_version"),
        ):
            with self.subTest(message=message):
                self.assertRejected(data, message)

    def test_cli_reports_contract_errors_without_output(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "evidence.json"
            path.write_text(json.dumps(evidence(case(1, [], expected=0))), encoding="utf-8")
            stdout, stderr = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                code = run_evals.main(["report", str(path)])

        self.assertEqual(1, code)
        self.assertEqual("", stdout.getvalue())
        self.assertIn("ERROR:", stderr.getvalue())

    def test_module_cli_rejects_duplicate_keys_in_raw_votes(self):
        raw = json.dumps(evidence(case(1, [review("r1", "A", "A")])))
        raw = raw.replace('"quality": "A"', '"quality": "A", "quality": "B"')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "evidence.json"
            path.write_text(raw, encoding="utf-8")
            completed = subprocess.run(
                [sys.executable, "-m", "scripts.run_evals", "report", str(path)],
                cwd=ROOT, capture_output=True, text=True,
            )
        self.assertEqual(1, completed.returncode)
        self.assertEqual("", completed.stdout)
        self.assertIn("Duplicate JSON key: 'quality'", completed.stderr)


if __name__ == "__main__":
    unittest.main()
