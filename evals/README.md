# Evaluate Candyman

Read the [release results](RESULTS.md) for the recorded release comparisons. Use the text runner for response quality and the artifact protocol below when the answer is a working site.

## Text cases

[evals.json](evals.json) contains sample tasks for each mode and a mixed-mode example. The case IDs are stable; gaps are intentional. Use fresh tasks for an independent blind evaluation.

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

## Compare text answers blind

Use the paired responses from the text runner. The generic score above checks broad regressions; use a direct comparison to test whether a mode does its specific job.

1. Freeze a set of fresh, realistic requests and decide what success looks like before reading any answers. For `mushrooms`, look for a feasible idea whose mechanism fits the brief. New wording on the same generic idea does not count. For `mdma`, include writing samples from the author, and judge voice separately from whether the rewrite preserves what the author actually said.
2. Give two independent judges the exact request, the case criteria, and the candidate and baseline responses under neutral labels. Give each judge a fresh review with the order reversed. Each review records one preferred answer or an explicit tie, with a short reason. Neither review sees the other verdicts or knows which answer used the skill.
3. Map the labels back to the candidate and control. Count each request once: four candidate preferences are a win, four baseline preferences a loss, and four explicit ties a tie. Report any mixture as disagreement and any missing verdict as unjudged. Report all five counts. Don't infer a tie or a win from the average scores.

## Browser artifact cases

Pick a case from `artifact_evals` in [evals.json](evals.json). The text runner does not run these cases.

1. **Generate a fresh with-skill/no-skill pair.** Start two coding agents with the same model, reasoning effort, tools, and time allowance. Give each the exact `prompt` and a separate output directory. Ask both to save a browser entry point at `index.html` and keep any local assets with it. The candidate receives the case's Candyman mode; the baseline receives no design skill. Neither sees `review`, supplied references, or the other output. Give both network, file and terminal tools, and access to a disposable browser so they can research and inspect their own work. Comparisons between revisions supplement this pair, not replace it. Regenerate both arms if the brief, model, effort, or tools change.
2. **Review the sites blind.** Give a separate judge the raw directories under neutral labels, the original brief, and `review`. The judge opens each page in a fresh browser session and performs the task on both before scoring. It checks desktop and mobile, plus reduced motion where called for. It records what changed on screen, failures and supporting captures. Source code, generator notes, and stills alone do not establish that a control or animation works. Never use a personal browser profile or submit a real booking.
3. **Apply separate gates before comparing.** Mark each site pass, fail, or unverified for task completion, task-specific composition, visual direction and finish, and scene-level motion where it matters. Check the arrangement independently of decor, then judge the actual type, color fields, materials, imagery, framing and rhythm on their own. Compare finished views across unrelated briefs when available: if they repeat the same visual language without a shared design-system requirement, fail visual direction even if their interactions differ. Motion must visibly change the subject or space; control feedback and stills alone do not prove it. Both sites can fail. Report preference separately and unblind only after the verdict. Keep raw sites, traces, judging notes and evidence under `evals/results/` or `candyman-workspace/`; reserve `RESULTS.md` for release findings.
