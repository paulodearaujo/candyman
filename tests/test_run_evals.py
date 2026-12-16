import argparse
from contextlib import redirect_stdout
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import run_evals  # noqa: E402


# Echoes what the runner received, as a metered claude-json reply.
PROBE = (
    "import json, os, sys; print(json.dumps({'result': json.dumps({"
    "'stdin': sys.stdin.read(), 'argv': sys.argv[1:], 'cwd': os.getcwd(), "
    "'home': os.environ['HOME'], 'config': os.environ['CLAUDE_CONFIG_DIR']}), "
    "'usage': {}, 'total_cost_usd': 0.01}))"
)


class CatalogTest(unittest.TestCase):
    def test_catalog_covers_every_mode_alone_and_in_combination(self):
        cases = run_evals.load_cases()
        references = {p.stem for p in (run_evals.SKILL.parent / "references").glob("*.md")}

        self.assertEqual(references, {case["modes"][0] for case in cases if len(case["modes"]) == 1})
        self.assertTrue(any(len(case["modes"]) > 1 for case in cases))
        self.assertEqual(0, run_evals.main(["validate"]))

    def test_only_selected_references_reach_the_candidate(self):
        for case in run_evals.load_cases():
            self.assertEqual(case["task"], run_evals.generation_prompt(case, "baseline"))
            self.assertNotIn("/candyman", case["task"])
            active = run_evals.generation_prompt(case, "candidate")
            self.assertTrue(active.endswith(case["task"]))
            self.assertNotIn("## Session controls", active)
            self.assertNotIn("description:", active)
            for path in (run_evals.SKILL.parent / "references").glob("*.md"):
                self.assertEqual(path.stem in case["modes"],
                                 path.read_text(encoding="utf8").strip() in active)

    def test_unknown_mode_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unknown Candyman mode: nope"):
            run_evals.mode_instructions(["nope"])


class RunTest(unittest.TestCase):
    def _run(self, tmp_path, command, response_format="claude-json", **overrides):
        config = tmp_path / "runners.json"
        config.write_text(json.dumps({"stub": {
            "command": command, "response_format": response_format,
            "budget_flag": "--max-budget-usd",
        }}))
        args = argparse.Namespace(
            runner_config=config, runner="stub", condition="candidate", case=[1],
            trials=1, budget_usd=None, allow_unmetered=False,
            output=tmp_path / "responses.jsonl",
        )
        vars(args).update(overrides)
        captured = io.StringIO()
        with redirect_stdout(captured):
            code = run_evals.run_evaluations(args)
        return code, captured.getvalue()

    def test_runner_gets_the_prompt_on_stdin_in_an_isolated_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            code, _ = self._run(tmp_path, [sys.executable, "-c", PROBE])

            self.assertEqual(0, code)
            [row] = run_evals.read_jsonl(tmp_path / "responses.jsonl")
            seen = json.loads(row["response"])
            case = next(case for case in run_evals.load_cases() if case["id"] == 1)
            self.assertEqual(run_evals.generation_prompt(case, "candidate"), seen["stdin"])
            self.assertEqual(row["prompt"], seen["stdin"])
            self.assertEqual(["--max-budget-usd", "25.0000"], seen["argv"])
            cwd = Path(seen["cwd"]).resolve()
            self.assertEqual(cwd, Path(seen["home"]).resolve())
            self.assertEqual(cwd / ".claude", Path(seen["config"]).resolve())
            self.assertFalse(cwd.is_relative_to(ROOT.resolve()))

    def test_rerun_resumes_without_repeating_completed_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            self._run(tmp_path, [sys.executable, "-c", PROBE])
            code, out = self._run(tmp_path, [sys.executable, "-c", "raise SystemExit(9)"])

            self.assertEqual(0, code)
            self.assertIn("skip completed candidate trial 1: 1", out)
            self.assertIn("Reported cost: $0.0100", out)
            self.assertEqual(1, len(run_evals.read_jsonl(tmp_path / "responses.jsonl")))

    def test_unreadable_paid_response_is_not_retried(self):
        with tempfile.TemporaryDirectory() as tmp:
            calls = Path(tmp) / "calls"
            command = [sys.executable, "-c",
                       f"from pathlib import Path; Path({str(calls)!r}).open('a').write('x')"]
            with self.assertRaises(RuntimeError):
                self._run(Path(tmp), command, budget_usd=1)
            self.assertEqual("x", calls.read_text())

    def test_resume_rejects_old_ids_before_spending(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "responses.jsonl"
            output.write_text('{"case_id":"1"}\n')
            with self.assertRaisesRegex(ValueError, "case_id"):
                self._run(Path(tmp), [sys.executable, "-c", PROBE])
            self.assertEqual('{"case_id":"1"}\n', output.read_text())

    def test_unknown_case_is_rejected_before_any_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            with self.assertRaisesRegex(ValueError, "--case matched no evaluation case: 999"):
                self._run(tmp_path, [sys.executable, "-c", PROBE], case=[999])
            self.assertFalse((tmp_path / "responses.jsonl").exists())

    def test_unmetered_runner_requires_opt_in_and_no_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            marker = tmp_path / "ran"
            command = [sys.executable, "-c",
                       f"from pathlib import Path; Path({str(marker)!r}).touch(); print('hi')"]

            with self.assertRaisesRegex(RuntimeError, "never reports dollar cost"):
                self._run(tmp_path, command, "text")
            with self.assertRaisesRegex(RuntimeError, "cannot be enforced"):
                self._run(tmp_path, command, "text", allow_unmetered=True, budget_usd=5.0)
            self.assertFalse(marker.exists(), "runner was invoked before the rejection")

            code, out = self._run(tmp_path, command, "text", allow_unmetered=True)
            self.assertEqual(0, code)
            self.assertTrue(marker.exists())
            self.assertIn("Reported cost: unavailable", out)

    def test_parse_response_tolerates_output_after_the_json_document(self):
        """The CLI can emit a notice after its JSON result; the first document still wins."""
        payload = json.dumps(
            {"result": "102", "usage": {"input_tokens": 2}, "total_cost_usd": 0.03}
        )
        noisy = payload + "\nWarning: no stdin data received in 3s, proceeding without it.\n"

        text, usage, cost = run_evals._parse_response(noisy, "claude-json")

        self.assertEqual("102", text)
        self.assertEqual({"input_tokens": 2}, usage)
        self.assertAlmostEqual(0.03, cost)


class ScoreTest(unittest.TestCase):
    def test_scores_require_current_catalog_ids(self):
        for case_id in ("1", 999):
            with self.subTest(case_id=case_id), self.assertRaisesRegex(ValueError, "case_id"):
                run_evals.summarize_scores([_score_row(case_id, arm, 4) for arm in run_evals.CONDITIONS])

    def test_score_summary_applies_weights_and_release_gates(self):
        scores = [_score_row(1, "baseline", 3), _score_row(1, "candidate", 4)]

        summary = run_evals.summarize_scores(scores)

        self.assertAlmostEqual(3.0, summary["conditions"]["baseline"]["weighted_score"])
        self.assertAlmostEqual(4.0, summary["conditions"]["candidate"]["weighted_score"])
        self.assertTrue(summary["release_gate"]["passed"])

    def test_candidate_blocker_fails_release_gate(self):
        rows = [_score_row(1, "baseline", 5), {**_score_row(1, "candidate", 5), "blocker": True}]

        summary = run_evals.summarize_scores(rows)

        self.assertFalse(summary["release_gate"]["passed"])
        self.assertIn("blocking", " ".join(summary["release_gate"]["reasons"]))

    def test_conditions_judged_on_different_cases_are_rejected(self):
        rows = [
            _score_row(1, "baseline", 2),
            _score_row(119, "baseline", 2),
            _score_row(120, "candidate", 5),
        ]

        with self.assertRaisesRegex(ValueError, "not judged on the same rows"):
            run_evals.summarize_scores(rows)

    def test_duplicate_score_rows_are_rejected(self):
        rows = [
            _score_row(1, "baseline", 3),
            _score_row(1, "candidate", 4),
            _score_row(1, "candidate", 5),
        ]

        with self.assertRaisesRegex(ValueError, "duplicate rows"):
            run_evals.summarize_scores(rows)


class UsageTest(unittest.TestCase):
    def test_usage_summary_reports_token_and_cost_deltas(self):
        rows = [
            _usage_row(1, "baseline", "abcdefghij", 1.0, {
                "input_tokens": 100,
                "cache_creation_input_tokens": 20,
                "cache_read_input_tokens": 10,
                "output_tokens": 80,
            }),
            _usage_row(119, "baseline", "abcdef", 0.5, {"input_tokens": 50, "output_tokens": 20}),
            _usage_row(1, "candidate", "abcd", 0.6,
                       {"input_tokens": 110, "cached_input_tokens": 10, "output_tokens": 40}),
            _usage_row(119, "candidate", "wxyz", 0.3, {"input_tokens": 40, "output_tokens": 10}),
        ]

        summary = run_evals.summarize_usage(rows)

        self.assertEqual("claude", summary["runner"])
        self.assertEqual(180, summary["conditions"]["baseline"]["input_tokens"])
        self.assertEqual(50, summary["conditions"]["candidate"]["output_tokens"])
        self.assertAlmostEqual(25.0, summary["conditions"]["candidate"]["mean_output_tokens"])
        self.assertEqual(-50, summary["delta"]["candidate"]["output_tokens"])
        self.assertAlmostEqual(-50.0, summary["delta"]["candidate"]["output_tokens_pct"])
        self.assertAlmostEqual(-0.6, summary["delta"]["candidate"]["cost_usd"])
        self.assertAlmostEqual(-40.0, summary["delta"]["candidate"]["cost_usd_pct"])
        self.assertAlmostEqual(-50.0, summary["delta"]["candidate"]["mean_response_chars_pct"])

    def test_usage_summary_rejects_mixed_runners(self):
        rows = [
            _usage_row(1, "baseline", "a", 0.1, {}, runner="claude"),
            _usage_row(1, "candidate", "b", None, {}, runner="codex"),
        ]

        with self.assertRaisesRegex(ValueError, "claude.*codex"):
            run_evals.summarize_usage(rows)

    def test_usage_summary_rejects_unpaired_conditions(self):
        rows = [
            _usage_row(1, "baseline", "a", 0.1, {}),
            _usage_row(119, "baseline", "b", 0.1, {}),
            _usage_row(1, "candidate", "c", 0.1, {}),
        ]

        with self.assertRaisesRegex(ValueError, "not judged on the same rows"):
            run_evals.summarize_usage(rows)

    def test_usage_summary_marks_unreported_cost(self):
        rows = [
            _usage_row(1, "baseline", "a", 0.1, {}),
            _usage_row(1, "candidate", "b", None, {}),
        ]

        summary = run_evals.summarize_usage(rows)

        candidate = summary["conditions"]["candidate"]
        self.assertIsNone(candidate["input_tokens"])
        self.assertIsNone(candidate["output_tokens"])
        self.assertIsNone(candidate["cost_usd"])
        self.assertEqual(1, candidate["cost_usd_unreported_rows"])
        self.assertIsNone(summary["delta"]["candidate"]["cost_usd"])
        self.assertIsNone(summary["delta"]["candidate"]["cost_usd_pct"])

    def test_usage_tokens_handles_both_runner_shapes(self):
        self.assertEqual(
            (15, 4),
            run_evals._usage_tokens({
                "input_tokens": 10,
                "cache_creation_input_tokens": 2,
                "cache_read_input_tokens": 3,
                "output_tokens": 4,
            }),
        )
        self.assertEqual(
            (12, 7),
            run_evals._usage_tokens({"input_tokens": 12, "cached_input_tokens": 5, "output_tokens": 7}),
        )
        self.assertEqual((None, None), run_evals._usage_tokens({}))

    def test_usage_rejects_invalid_measurements(self):
        for cost in (-1, True, False, float("nan"), float("inf"), "0.1"):
            with self.subTest(cost=cost):
                rows = [_usage_row(1, condition, "ok", cost, {}) for condition in run_evals.CONDITIONS]
                with self.assertRaisesRegex(ValueError, "cost_usd"):
                    run_evals.summarize_usage(rows)
        for key in ("input_tokens", "output_tokens", "cache_creation_input_tokens",
                    "cache_read_input_tokens", "cached_input_tokens"):
            for value in (-1, True, 1.5, float("nan"), "10"):
                with self.subTest(key=key, value=value):
                    with self.assertRaisesRegex(ValueError, key):
                        run_evals._usage_tokens({key: value})
        with self.assertRaisesRegex(ValueError, "usage"):
            run_evals._usage_tokens([])

    def test_usage_rejects_overflowing_cost_total(self):
        rows = [_usage_row(case, condition, "ok", 1e308, {})
                for case in (1, 119) for condition in run_evals.CONDITIONS]
        with self.assertRaisesRegex(ValueError, "cost total is not finite"):
            run_evals.summarize_usage(rows)

    def test_usage_distinguishes_missing_counts_from_zero(self):
        self.assertEqual((None, None), run_evals._usage_tokens(None))
        self.assertEqual((None, 2), run_evals._usage_tokens(
            {"cache_read_input_tokens": 10, "output_tokens": 2}))
        self.assertEqual((None, 2), run_evals._usage_tokens(
            {"input_tokens": 10, "cache_read_input_tokens": None, "output_tokens": 2}))
        rows = [_usage_row(1, condition, "", 0, {"input_tokens": 0, "output_tokens": 0})
                for condition in run_evals.CONDITIONS]
        result = run_evals.summarize_usage(rows)
        self.assertEqual(0, result["conditions"]["candidate"]["input_tokens"])
        self.assertEqual(0, result["delta"]["candidate"]["cost_usd"])
        self.assertIsNone(result["delta"]["candidate"]["cost_usd_pct"])
        rows[1]["usage"] = None
        self.assertIsNone(run_evals.summarize_usage(rows)["delta"]["candidate"]["input_tokens"])

    def test_usage_rejects_duplicate_or_invalid_rows(self):
        rows = [_usage_row(1, condition, "ok", 0, {}) for condition in run_evals.CONDITIONS]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            run_evals.summarize_usage(rows + [rows[0]])
        for field, value in (("condition", "unknown"), ("case_id", "1"),
                             ("trial", True), ("trial", 0), ("runner", ""),
                             ("response", None)):
            with self.subTest(field=field):
                invalid = [dict(rows[0]), dict(rows[1])]
                invalid[1][field] = value
                with self.assertRaises(ValueError):
                    run_evals.summarize_usage(invalid)

    def test_usage_checks_model_metadata_when_available(self):
        rows = [_usage_row(1, condition, "ok", 0, {}) for condition in run_evals.CONDITIONS]
        self.assertIsNone(run_evals.summarize_usage(rows)["model"])
        rows[0]["model"] = "model-a"
        with self.assertRaisesRegex(ValueError, "same model"):
            run_evals.summarize_usage(rows)
        rows[1]["model"] = "model-b"
        with self.assertRaisesRegex(ValueError, "same model"):
            run_evals.summarize_usage(rows)
        rows[1]["model"] = "model-a"
        self.assertEqual("model-a", run_evals.summarize_usage(rows)["model"])

    def test_measure_cli_reports_increased_input_and_cost(self):
        rows = [
            _usage_row(1, "baseline", "long answer", 0.1, {"input_tokens": 100, "output_tokens": 20}),
            _usage_row(1, "candidate", "short", 0.15, {"input_tokens": 150, "output_tokens": 10}),
        ]
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "responses.jsonl"
            contents = "".join(json.dumps(row) + "\n" for row in rows)
            path.write_text(contents, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts/run_evals.py"), "measure", str(path)],
                check=True, capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(contents, path.read_text(encoding="utf-8"))
        delta = json.loads(result.stdout)["delta"]["candidate"]
        self.assertEqual(50, delta["input_tokens"])
        self.assertEqual(50, delta["input_tokens_pct"])
        self.assertEqual(-50, delta["output_tokens_pct"])
        self.assertAlmostEqual(50, delta["cost_usd_pct"])

    def test_jsonl_loader_reports_invalid_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.jsonl"
            path.write_text(json.dumps({"id": 1}) + "\nnot-json\n")
            with self.assertRaisesRegex(ValueError, "line 2"):
                run_evals.read_jsonl(path)


def _score_row(case_id, condition, value, trial=1):
    return {
        "case_id": case_id,
        "trial": trial,
        "condition": condition,
        **{metric: value for metric in run_evals.WEIGHTS},
        "blocker": False,
        "notes": "fixture",
    }


def _usage_row(case_id, condition, response, cost, usage, runner="claude", trial=1):
    return {
        "case_id": case_id,
        "trial": trial,
        "condition": condition,
        "runner": runner,
        "response": response,
        "usage": usage,
        "cost_usd": cost,
    }


if __name__ == "__main__":
    unittest.main()
