# Evaluate Candyman

The [evidence directory](evidence/) contains the exact requests, responses, blind votes and delivery checks for published comparisons. Use the text runner for response quality and the browser protocol for working sites.

## Choose what to run

[evals.json](evals.json) contains English regression cases. Case IDs are stable; gaps are intentional. Run the smallest slice that covers the change. These known requests are for iteration, not independent evidence.

| Mode | Small regression slice | What to check |
| --- | --- | --- |
| Mushrooms | Text `17`, `18`, `125`, `126`, `130` | Creative reframing in nonfiction, a game, a demonstration, and troubleshooting; one exact edit as a negative control. |
| MDMA | Text `122`, `123`, `127`, `128` | Match informal and formal voices, preserve meaning with or without a sample, and leave unrelated wording alone in an exact edit. |
| Mescaline | Text `120`, `129`; browser `rentals`, `watch`, `loom` | Check the web and native design choices they exercise. Select the relevant browser task for a change; use all three only for changes that affect all three. Text briefs do not verify a running interface. |
| Mixed modes | Text `121` | Check a shared answer without losing the brief when two modes apply. |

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

Repeat `--case` for a small slice; omitting it runs the full text catalog. Reuse output files only to resume the same experiment. Use a new directory after changing a model, prompt or reference. Pin the `--model` value in the [runner config](runners.example.json) so the model does not change between arms.

Every generation and judgment starts in a fresh temporary directory with a temporary home and Claude config. Only `PATH`, `LANG`, `SYSTEMROOT` and `ANTHROPIC_API_KEY` can pass through from the parent. The provided runner disables tools, MCP servers, slash commands and session persistence. This isolates agent context, not the operating system. A custom runner can change these guarantees. To check actual session switching rather than answer quality, run `python3 scripts/check_pi_extension.py --runtime omp`.

## Compare text answers blind

Use the paired responses from the text runner. The generic score above checks broad regressions; use the criteria below to test whether a mode does its specific job.

1. Use the same prompt, generator, effort and tool access for both arms. Decide the success criteria before seeing answers. Judge creativity by the useful change in mechanism, not new wording on a generic idea. Judge voice against the author's sample or draft, with fidelity to the source checked separately. For any mode, check the requested deliverable independently; a failed deliverable cannot count as an overall win.
2. Give a judge the exact request, the criteria and the answers under neutral labels. A regression pass needs one blind review per pair; vary which answer is first across cases. Record the concrete reason for each preference or tie. Use direct checks for exact strings, JSON, or other mechanical contracts instead of asking the model to grade them.
3. For a release claim, use both presentation orders with two independent judges. Start each of the four reviews fresh; show the same brief and criteria but no previous verdict or condition labels. Count each request once: four candidate preferences are a win, four baseline preferences a loss, and four explicit ties a tie. Report any mixture as disagreement and any missing verdict as unjudged. Neither presentation orders nor judges increase the number of independent requests.

For Mushrooms, use the [creative preference rubric](rubric.md#mushrooms-creative-preference) rather than the generic weighted score. Judge cases `17`, `125`, `126`, and `130` blind. Check `126`'s raw JSON shape independently of whether the demonstration is inventive. Check `18` by exact text only and exclude it from the creativity tally. Save the prompt, both raw answers, label assignments, votes, and checks in the format consumed by `run_evals.py report`.

## Support a release claim

Freeze the intended population, coverage, primary outcome, smallest useful advantage and cost ceiling before generating held-out cases. Use new, representative English requests in each mode's meaningful task types. Sample within those types; keep exact-control cases and separate deliverable checks out of the preference test. Do not reuse prompts used to tune the reference or pool unrelated modes into one score.

Size the study by **decisive request pairs**, not by calls. As a planning example, a two-sided exact sign test at 5% has about 83% power for a 75/25 preference with 36 decisive pairs, and 86% power for a 70/30 preference with 56. Plan a fixed total above that number based on the expected fraction of decisive pairs. If the ceiling does not buy enough pairs, treat the results as diagnostic and make no superiority claim.

Report all request outcomes alongside the decisive-pair win rate and its 95% exact binomial interval. A high rate among a few decisive pairs cannot stand in for coverage or resolve disagreements. Two generation calls per text case are enough for a single matched sample; reuse those exact answers for every blind review. Budget browser builds and reviews separately. Rerun only the affected slice during iteration, then run the locked confirmation once for the release claim.

## Audit a published run

Open its JSON in [evidence/](evidence/). Each case keeps the original task, both text answers where applicable, the A/B assignment for each review, and the individual verdicts. Browser entries record what the judge tried and observed and link to the available artifacts. Runtime transcripts and credentials are not publication evidence.

Recompute the counts from the individual reviews without generating or judging anything:

```sh
python3 scripts/run_evals.py report evals/evidence/9d32524.json
```

Download the browser archive named in the evidence JSON to see the original captures or replay the sites. The archive contains the judged pages under `sites/<case>/A` and `sites/<case>/B`, and the raw captures under `captures/`. Verify its SHA-256 against the JSON. To replay, extract it, serve `sites/` from a loopback HTTP server and open the case's `A/index.html` and `B/index.html` in a disposable browser profile. Follow the review steps before reading the label mapping or verdicts.

## Browser artifact cases

Pick a case from `artifact_evals` in [evals.json](evals.json). The text runner does not run these cases.

1. **Generate a fresh with-skill/no-skill pair.** Start two coding agents with the same model, reasoning effort, tools, and time allowance. Give each the exact `prompt` and a separate output directory. Ask both to save a browser entry point at `index.html` and keep any local assets with it. The candidate receives the case's Candyman mode; the baseline receives no design skill. Neither sees `review`, supplied references, or the other output. Give both network, file and terminal tools, and access to a disposable browser so they can research and inspect their own work. Comparisons between revisions supplement this pair, not replace it. Regenerate both arms if the brief, model, effort, or tools change.
2. **Review the sites blind.** Give a separate judge the raw directories under neutral labels, the original brief, and `review`. The judge opens each page in a fresh browser session and performs the task on both before scoring. It checks desktop and mobile, plus reduced motion where called for. It records what changed on screen, failures and supporting captures. Source code, generator notes, and stills alone do not establish that a control or animation works. Never use a personal browser profile or submit a real booking.
3. **Apply separate gates before comparing.** Mark each site pass, fail, or unverified for task completion, task-specific composition, visual direction and finish, and scene-level motion where it matters. Check the arrangement independently of decor, then judge type, color, materials, imagery, framing and rhythm. If unrelated briefs repeat a visual language without a shared design-system requirement, fail visual direction even if the interactions differ. Motion must visibly change the subject or space; control feedback and stills alone do not prove it. Both sites can fail. Record visual preference separately and unblind only after the verdict. Keep working files and execution traces under `evals/results/` or `candyman-workspace/`. Publish reviewed outputs and evidence, not the execution traces.
