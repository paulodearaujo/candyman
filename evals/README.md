# Compare answers

Read the [release results](RESULTS.md). The portable runner below uses Claude Code and the [weighted rubric](rubric.md) from i-have-adhd. It runs a new text comparison; it does not replay the release judgments or render interfaces.

## One case catalog

[evals.json](evals.json) contains sample tasks for each mode and for the two-mode mix. The case IDs are stable; gaps are intentional. Use fresh tasks for an independent blind evaluation.

## Inspect without spending money

From the repository root with Python 3.10 or newer:

```sh
python3 scripts/run_evals.py validate
python3 scripts/run_evals.py plan
```

Each case starts with a command. The baseline gets only the task. The candidate gets the shared rules and the selected references before the same task. Neither sees `expected_output`; only the judge sees it.

## Run one pair

Install Claude Code and supply `ANTHROPIC_API_KEY` in your environment. These commands make paid requests. The generation budget applies separately to each condition. Judging costs extra; use a provider spending limit.

```sh
out=$(mktemp -d)
for arm in baseline candidate; do
  python3 scripts/run_evals.py run --runner claude --condition "$arm" \
    --case 1 --budget-usd 1 --output "$out/responses.jsonl" || break
done
python3 scripts/judge.py --runner claude --responses "$out/responses.jsonl" --output "$out/scores.jsonl"
python3 scripts/run_evals.py score "$out/scores.jsonl"
python3 scripts/run_evals.py measure "$out/responses.jsonl"
```

Remove `--case 1` for the full catalog. Reuse the output files to resume the same experiment. Use a new directory after changing a model, prompt or reference. For a stable model version, pin the `--model` value in the [runner config](runners.example.json) instead of using the moving `sonnet` alias.

Every generation and judgment starts in a fresh temporary directory with a temporary home and Claude config. Only `PATH`, `LANG`, `SYSTEMROOT` and `ANTHROPIC_API_KEY` can pass through from the parent. The provided runner disables tools, MCP servers, slash commands and session persistence. This isolates agent context, not the operating system. A custom runner can change these guarantees. To check actual session switching rather than answer quality, run `python3 scripts/check_pi_extension.py --runtime omp`.
