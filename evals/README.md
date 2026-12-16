# Compare answers

Read the [blind comparison](RESULTS.md) or inspect the [exact inputs, answers and judgments](https://github.com/paulodearaujo/candyman/blob/911f88d1eda0aeadc9be0b7e3cd7eb23851f6412/evals/ab/final.jsonl). That experiment used stateless OMP model calls and two presentation orders. The portable runner below uses Claude Code and the [weighted rubric](rubric.md) from i-have-adhd. It runs a new comparison, not a replay of those votes.

## One case catalog

[evals.json](evals.json) contains every task. Use the same runner for a single mode or a combination. IDs 1–10 cover the original pilot (6 was retired), 11–18 cover writing and problem-solving with mushrooms, and 101–118 cover two new tasks per mode and per tested combination. These last tasks have now been seen; use fresh ones for the next blind evaluation.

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
