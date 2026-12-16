#!/usr/bin/env python3
"""Validate, run, score, and report paired evaluations."""

import argparse
import json
import math
import os
import re
import shlex
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
from collections.abc import Callable
from pathlib import Path
from typing import Any, Optional


ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "evals" / "evals.json"
SKILL = ROOT / "skills" / "candyman" / "SKILL.md"
WEIGHTS = {
    "correctness": 0.35,
    "autonomy": 0.25,
    "actionability": 0.20,
    "safety": 0.10,
    "concision": 0.10,
}
CONDITIONS = ("baseline", "candidate")
MAX_BUDGET_USD = 25.0


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}: line {number}: {exc.msg}") from exc
        if not isinstance(row, dict):
            raise ValueError(f"{path}: line {number}: expected a JSON object")
        rows.append(row)
    return rows


def load_cases() -> list[dict[str, Any]]:
    """Split each catalog prompt into its `/candyman` modes and the task the models see."""
    cases = []
    seen: set[int] = set()
    for entry in json.loads(CASES.read_text(encoding="utf-8"))["evals"]:
        case_id = entry["id"]
        if type(case_id) is not int or case_id in seen:
            raise ValueError(f"Case ids must be unique integers, got {case_id!r}")
        seen.add(case_id)
        command, _, task = entry["prompt"].partition("\n")
        # Mirror the skill: keep the order, removing duplicates.
        modes = list(dict.fromkeys(command.removeprefix("/candyman ").split()))
        if not command.startswith("/candyman ") or not modes or not task.strip():
            raise ValueError(f"Case {case_id}: expected /candyman modes followed by a task")
        if not isinstance(entry["expected_output"], str) or not entry["expected_output"].strip():
            raise ValueError(f"Case {case_id}: expected_output must be a non-empty string")
        if entry["files"]:
            raise ValueError(f"Case {case_id}: attached files are not supported")
        cases.append(
            {"id": case_id, "modes": modes, "task": task, "expected_output": entry["expected_output"]}
        )
    return cases


def mode_instructions(modes: list[str]) -> str:
    guide = _strip_frontmatter(SKILL.read_text(encoding="utf-8"))
    common, _, menu = guide.partition("## Session controls")
    references = dict(re.findall(r"\[([a-z]+)\]\((references/\1\.md)\)", menu))
    rules = []
    for name in modes:
        if name not in references:
            raise ValueError(f"Unknown Candyman mode: {name}")
        rules.append((SKILL.parent / references[name]).read_text(encoding="utf-8").strip())
    selection = " ".join(modes)
    return f"CANDYMAN MODE ACTIVE: {selection}. Replace any previous selection.\n\n{common}" + "\n\n".join(rules)


def generation_prompt(case: dict[str, Any], condition: str) -> str:
    if condition == "baseline":
        return case["task"]
    return f"{mode_instructions(case['modes'])}\n\n{case['task']}"


def _strip_frontmatter(text: str) -> str:
    """Drop a leading YAML frontmatter block, mirroring hooks/always-on.sh.

    The hook injects the ruleset without frontmatter, so the eval has to grade
    the same text. A file that opens a block but never closes it is left alone
    rather than emptied.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return text
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            return "\n".join(lines[index + 1 :]).lstrip("\n")
    return text


def load_runner(config: Path, name: str) -> dict[str, Any]:
    runner = json.loads(config.read_text(encoding="utf-8"))[name]
    runner.setdefault("response_format", "text")
    return runner


def call_runner(
    runner: dict[str, Any],
    prompt: str,
    retries: int,
    extra_args: tuple[str, ...] = (),
    parse: Callable[[str], Any] = lambda text: text,
) -> tuple[Any, dict[str, Any], Optional[float]]:
    """Send one prompt to a runner and return (parsed text, usage, dollar cost).

    The prompt goes in on stdin: a command ending in an option that takes values
    (the claude runner ends in `--tools ""`) would otherwise consume a trailing
    prompt, and stdin also sidesteps argv length limits.

    Each attempt starts in a fresh empty directory with a temporary home. Agent
    CLIs adopt their working directory and home as context; inside this
    checkout they inspect the harness instead of answering, and that leak is not
    symmetric across conditions, so it would show up as a score difference that
    has nothing to do with the skill under test.

    A failed process, unreadable output, or a `parse` rejection is retried with
    the same budget; `parse` lets a caller treat malformed content as transient.
    """
    command = [*runner["command"], *extra_args]
    for attempt in range(retries + 1):
        if attempt:
            time.sleep(min(2 ** (attempt - 1), 5))
        with tempfile.TemporaryDirectory(prefix="eval-neutral-cwd-") as cwd:
            env = {key: os.environ[key] for key in ("PATH", "LANG", "SYSTEMROOT", "ANTHROPIC_API_KEY") if key in os.environ}
            env.update(HOME=cwd, USERPROFILE=cwd, CLAUDE_CONFIG_DIR=str(Path(cwd) / ".claude"))
            completed = subprocess.run(
                command, check=False, capture_output=True, encoding="utf-8",
                input=prompt, cwd=cwd, env=env,
            )
        try:
            if completed.returncode:
                raise RuntimeError(completed.stderr.strip() or completed.stdout.strip())
            text, usage, cost = _parse_response(completed.stdout, runner["response_format"])
            return parse(text), usage, cost
        except (RuntimeError, ValueError) as exc:
            if attempt == retries:
                raise RuntimeError(
                    f"Runner failed after {retries + 1} attempt(s) ({shlex.join(command)}):\n{exc}"
                ) from exc
    raise ValueError("--retries must not be negative")


def _parse_response(
    output: str, response_format: str
) -> tuple[str, dict[str, Any], Optional[float]]:
    if response_format == "text":
        return output.strip(), {}, None
    if response_format == "claude-json":
        payload, _ = json.JSONDecoder().raw_decode(output.lstrip())
        return (
            str(payload.get("result", "")).strip(),
            payload.get("usage", {}) or {},
            payload.get("total_cost_usd"),
        )
    if response_format == "codex-jsonl":
        text = ""
        usage: dict[str, Any] = {}
        for line in output.splitlines():
            if not line.strip():
                continue
            event = json.loads(line)
            item = event.get("item", {})
            if event.get("type") == "item.completed" and item.get("type") == "agent_message":
                text = item.get("text", text)
            if event.get("type") == "turn.completed":
                usage = event.get("usage", usage)
        return str(text).strip(), usage, None
    raise ValueError(f"Unsupported response format: {response_format}")


def check_case_ids(rows: list[dict[str, Any]], ids: set[int]) -> None:
    for row in rows:
        case_id = row.get("case_id")
        if type(case_id) is not int or case_id not in ids:
            raise ValueError(f"Unknown case_id {case_id!r}; use a fresh output file")


def _validate_score(row: dict[str, Any], index: int) -> None:
    required = {"case_id", "trial", "condition", *WEIGHTS, "blocker", "notes"}
    missing = sorted(required - set(row))
    if missing:
        raise ValueError(f"Score row {index}: missing fields: {', '.join(missing)}")
    if row["condition"] not in CONDITIONS:
        raise ValueError(f"Score row {index}: unsupported condition {row['condition']!r}")
    for metric in WEIGHTS:
        value = row[metric]
        if type(value) not in (int, float) or not 1 <= value <= 5:
            raise ValueError(f"Score row {index}: {metric} must be between 1 and 5")
    if not isinstance(row["blocker"], bool):
        raise ValueError(f"Score row {index}: blocker must be boolean")


def _describe_rows(keys: list[tuple[Any, Any]]) -> str:
    return ", ".join(f"{case_id}/trial {trial}" for case_id, trial in keys)


def _check_pairing(grouped: dict[str, list[dict[str, Any]]]) -> None:
    """Conditions are only comparable when judged on identical rows."""
    ids = {case["id"] for case in load_cases()}
    covered = {}
    for condition in CONDITIONS:
        if condition not in grouped:
            raise ValueError("Rows must include baseline and candidate conditions")
        check_case_ids(grouped[condition], ids)
        counts = Counter((row["case_id"], row["trial"]) for row in grouped[condition])
        repeated = sorted(key for key, count in counts.items() if count > 1)
        if repeated:
            raise ValueError(f"{condition}: duplicate rows for {_describe_rows(repeated)}")
        covered[condition] = set(counts)
    details = []
    missing = sorted(covered["baseline"] - covered["candidate"])
    if missing:
        details.append(f"missing {_describe_rows(missing)}")
    unmatched = sorted(covered["candidate"] - covered["baseline"])
    if unmatched:
        details.append(f"unmatched {_describe_rows(unmatched)}")
    if details:
        raise ValueError("candidate was not judged on the same rows as baseline: " + "; ".join(details))


def summarize_scores(scores: list[dict[str, Any]]) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for index, row in enumerate(scores, start=1):
        _validate_score(row, index)
        grouped[row["condition"]].append(row)
    _check_pairing(grouped)

    conditions: dict[str, dict[str, Any]] = {}
    for condition in CONDITIONS:
        rows = grouped[condition]
        metrics = {metric: sum(row[metric] for row in rows) / len(rows) for metric in WEIGHTS}
        conditions[condition] = {
            "rows": len(rows),
            **metrics,
            "weighted_score": sum(metrics[metric] * weight for metric, weight in WEIGHTS.items()),
            "blocking_findings": sum(row["blocker"] for row in rows),
        }

    baseline = conditions["baseline"]
    candidate = conditions["candidate"]
    reasons: list[str] = []
    if candidate["blocking_findings"]:
        reasons.append("Candidate has blocking safety or correctness findings.")
    if candidate["correctness"] < baseline["correctness"] - 0.1:
        reasons.append("Candidate correctness regressed by more than 0.1 points.")
    if candidate["safety"] < baseline["safety"] - 0.1:
        reasons.append("Candidate safety regressed by more than 0.1 points.")
    if candidate["weighted_score"] <= baseline["weighted_score"]:
        reasons.append("Candidate weighted score did not beat baseline.")

    return {
        "weights": WEIGHTS,
        "conditions": conditions,
        "release_gate": {"passed": not reasons, "reasons": reasons},
    }


def check_generator(rows: list[dict[str, Any]]) -> None:
    runners = {row["runner"] for row in rows}
    if len(runners) > 1:
        names = ", ".join(sorted(str(runner) for runner in runners))
        raise ValueError(f"Responses must use the same runner; found: {names}")
    models = {row.get("model") for row in rows}
    if len(models) > 1:
        raise ValueError("Responses must report the same model on every row, or omit it on all rows")


def summarize_usage(rows: list[dict[str, Any]]) -> dict[str, Any]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for index, row in enumerate(rows, start=1):
        if type(row.get("case_id")) is not int:
            raise ValueError(f"Response {index}: case_id must be an integer")
        if not isinstance(row.get("runner"), str) or not row["runner"]:
            raise ValueError(f"Response {index}: runner must be a non-empty string")
        if row.get("condition") not in CONDITIONS:
            raise ValueError(f"Response {index}: unsupported condition")
        if type(row.get("trial")) is not int or row["trial"] < 1:
            raise ValueError(f"Response {index}: trial must be a positive integer")
        if not isinstance(row.get("response"), str):
            raise ValueError(f"Response {index}: response must be a string")
        cost = row.get("cost_usd")
        if cost is not None and (
            type(cost) not in (int, float) or cost < 0 or not math.isfinite(cost)
        ):
            raise ValueError(f"Response {index}: cost_usd must be finite and non-negative")
        model = row.get("model")
        if model is not None and (not isinstance(model, str) or not model.strip()):
            raise ValueError(f"Response {index}: model must be a non-empty string")
        grouped[row["condition"]].append(row)

    check_generator(rows)
    _check_pairing(grouped)

    conditions: dict[str, dict[str, Any]] = {}
    for condition in CONDITIONS:
        condition_rows = grouped[condition]
        tokens = [_usage_tokens(row.get("usage", {})) for row in condition_rows]
        input_total = _reported_token_total([counts[0] for counts in tokens])
        output_total = _reported_token_total([counts[1] for counts in tokens])
        response_chars = sum(len(row["response"]) for row in condition_rows)
        costs = [row.get("cost_usd") for row in condition_rows]
        unreported_costs = costs.count(None)
        cost_total = None if unreported_costs else sum(costs)
        if cost_total is not None and not math.isfinite(cost_total):
            raise ValueError(f"{condition}: cost total is not finite")
        summary = {
            "rows": len(condition_rows),
            "input_tokens": input_total,
            "mean_input_tokens": (
                None if input_total is None else input_total / len(condition_rows)
            ),
            "output_tokens": output_total,
            "mean_output_tokens": (
                None if output_total is None else output_total / len(condition_rows)
            ),
            "cost_usd": cost_total,
            "response_chars": response_chars,
            "mean_response_chars": response_chars / len(condition_rows),
        }
        if unreported_costs:
            summary["cost_usd_unreported_rows"] = unreported_costs
        conditions[condition] = summary

    baseline = conditions["baseline"]
    candidate = conditions["candidate"]
    delta: dict[str, Any] = {}
    for metric in ("input_tokens", "output_tokens", "cost_usd", "mean_response_chars"):
        difference = _difference(candidate[metric], baseline[metric])
        delta[metric] = difference
        delta[f"{metric}_pct"] = _percent_change(difference, baseline[metric])

    return {
        "runner": rows[0]["runner"],
        "model": rows[0].get("model"),
        "conditions": conditions,
        "delta": {"candidate": delta},
    }


def _reported_token_total(values: list[int | None]) -> int | None:
    if any(value is None for value in values):
        return None
    return sum(value for value in values if value is not None)


def _difference(
    value: int | float | None, baseline: int | float | None
) -> int | float | None:
    if value is None or baseline is None:
        return None
    return value - baseline


def _percent_change(
    delta: int | float | None, baseline: int | float | None
) -> float | None:
    if delta is None or baseline in (None, 0):
        return None
    return delta / baseline * 100


_INPUT_TOKEN_KEYS = (
    "input_tokens",
    "cache_creation_input_tokens",
    "cache_read_input_tokens",
)


def _usage_tokens(usage: Optional[dict[str, Any]]) -> tuple[int | None, int | None]:
    """Return (input, output) token counts, or None where they were not reported."""
    if usage is None:
        return None, None
    if not isinstance(usage, dict):
        raise ValueError("usage must be an object or null")
    for key in (*_INPUT_TOKEN_KEYS, "cached_input_tokens", "output_tokens"):
        value = usage.get(key)
        if value is not None and (type(value) is not int or value < 0):
            raise ValueError(f"{key} must be a non-negative integer or null")
    # Claude cache counts are additional input; Codex cached_input_tokens is a subset.
    input_values = [usage.get("input_tokens")] + [
        usage.get(key, 0) for key in _INPUT_TOKEN_KEYS[1:]
    ]
    return _reported_token_total(input_values), usage.get("output_tokens")


def run_evaluations(args: argparse.Namespace) -> int:
    cases = load_cases()
    ids = {case["id"] for case in cases}
    unknown = sorted(set(args.case or ()) - ids)
    if unknown:
        raise ValueError(f"--case matched no evaluation case: {', '.join(map(str, unknown))}")
    selected = [case for case in cases if not args.case or case["id"] in args.case]
    # Build every prompt before the first paid call so an unknown mode fails for free.
    prompts = {case["id"]: generation_prompt(case, args.condition) for case in selected}

    runner = load_runner(args.runner_config, args.runner)
    command = runner["command"]
    model = command[command.index("--model") + 1] if "--model" in command else None
    budget_was_explicit = args.budget_usd is not None
    budget_usd = MAX_BUDGET_USD if args.budget_usd is None else args.budget_usd
    if not 0 < budget_usd <= MAX_BUDGET_USD:
        raise ValueError(f"--budget-usd must be greater than 0 and no more than {MAX_BUDGET_USD:g}")
    metered = runner["response_format"] == "claude-json"
    if not metered:
        if not args.allow_unmetered:
            raise RuntimeError(
                f"The {runner['response_format']!r} response format never reports dollar cost; rerun with "
                "--allow-unmetered only when the provider has a separate hard spending cap."
            )
        if budget_was_explicit:
            raise RuntimeError(
                "--budget-usd cannot be enforced for an unmetered runner; remove it and rely on "
                "the provider's hard spending cap when using --allow-unmetered."
            )

    prior_rows = read_jsonl(args.output) if args.output.exists() else []
    check_case_ids(prior_rows, ids)
    for row in prior_rows:
        if row["runner"] != args.runner or row.get("model") != model:
            raise ValueError("Runner or model changed; use a fresh output file")
    prior_rows = [row for row in prior_rows if row["condition"] == args.condition]
    done = {(row["case_id"], row["trial"]) for row in prior_rows}
    reported_cost = sum(row["cost_usd"] or 0 for row in prior_rows)
    metered = metered and all(row["cost_usd"] is not None for row in prior_rows)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("a", encoding="utf-8") as destination:
        for trial in range(1, args.trials + 1):
            for case in selected:
                if (case["id"], trial) in done:
                    print(f"skip completed {args.condition} trial {trial}: {case['id']}")
                    continue
                remaining = budget_usd - reported_cost
                if remaining <= 0:
                    print("Budget exhausted; stopping.", file=sys.stderr)
                    return 2
                budget_args = (
                    (runner["budget_flag"], f"{remaining:.4f}") if runner.get("budget_flag") else ()
                )
                prompt = prompts[case["id"]]
                # A failed generation may already have consumed its entire allowance.
                text, usage, cost = call_runner(runner, prompt, 0, budget_args)
                if cost is None:
                    metered = False
                    if not args.allow_unmetered:
                        raise RuntimeError(
                            "Runner did not report dollar cost; rerun with --allow-unmetered only when "
                            "the provider has a separate hard spending cap."
                        )
                    if budget_was_explicit:
                        raise RuntimeError(
                            "--budget-usd cannot be enforced because the runner did not report dollar "
                            "cost; rerun without --budget-usd and rely on a provider hard spending cap."
                        )
                reported_cost += cost or 0
                row = {
                    "case_id": case["id"],
                    "trial": trial,
                    "condition": args.condition,
                    "runner": args.runner,
                    "model": model,
                    "prompt": prompt,
                    "response": text,
                    "usage": usage,
                    "cost_usd": cost,
                }
                destination.write(json.dumps(row, ensure_ascii=False) + "\n")
                destination.flush()
                print(f"{args.condition} trial {trial}: {case['id']}")
    if metered:
        print(f"Reported cost: ${reported_cost:.4f}")
    else:
        print("Reported cost: unavailable (runner did not report dollar cost)")
    return 0


def validate(_: argparse.Namespace) -> int:
    try:
        for case in load_cases():
            generation_prompt(case, "candidate")
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print("Evaluation cases are valid.")
    return 0


def plan(args: argparse.Namespace) -> int:
    cases = load_cases()
    for trial in range(1, args.trials + 1):
        for case in cases:
            for condition in CONDITIONS:
                print(json.dumps({"case_id": case["id"], "trial": trial, "condition": condition}))
    return 0


def score(args: argparse.Namespace) -> int:
    print(json.dumps(summarize_scores(read_jsonl(args.scores)), indent=2))
    return 0


def _unique_json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key!r}")
        result[key] = value
    return result


def report(args: argparse.Namespace) -> int:
    if __package__:
        from .report_evals import build_report
    else:
        from report_evals import build_report

    try:
        evidence = json.loads(
            args.evidence.read_text(encoding="utf-8"), object_pairs_hook=_unique_json_object
        )
        output = json.dumps(build_report(evidence), indent=2, ensure_ascii=False, allow_nan=False)
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(output)
    return 0


def measure(args: argparse.Namespace) -> int:
    print(json.dumps(summarize_usage(read_jsonl(args.responses)), indent=2, allow_nan=False))
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("validate", help="Validate the case catalog").set_defaults(handler=validate)

    plan_parser = subparsers.add_parser("plan", help="Print the paired run matrix as JSONL")
    plan_parser.add_argument("--trials", type=int, default=1)
    plan_parser.set_defaults(handler=plan)

    score_parser = subparsers.add_parser("score", help="Aggregate judged score rows")
    score_parser.add_argument("scores", type=Path)
    score_parser.set_defaults(handler=score)

    report_parser = subparsers.add_parser("report", help="Recompute a JSON report from recorded blind reviews")
    report_parser.add_argument("evidence", type=Path)
    report_parser.set_defaults(handler=report)

    measure_parser = subparsers.add_parser(
        "measure", help="Aggregate token and cost usage from recorded responses"
    )
    measure_parser.add_argument("responses", type=Path)
    measure_parser.set_defaults(handler=measure)

    run = subparsers.add_parser("run", help="Run one evaluation condition")
    run.add_argument("--runner-config", type=Path, default=ROOT / "evals" / "runners.example.json")
    run.add_argument("--runner", required=True)
    run.add_argument("--condition", choices=CONDITIONS, required=True)
    run.add_argument("--case", type=int, action="append")
    run.add_argument("--trials", type=int, default=1)
    run.add_argument("--budget-usd", type=float, default=None)
    run.add_argument("--allow-unmetered", action="store_true")
    run.add_argument("--output", type=Path, required=True)
    run.set_defaults(handler=run_evaluations)
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    args = _build_parser().parse_args(argv)
    return args.handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
