<p align="center"><img src="logo.png" width="140" height="140" alt="Candyman in a purple fedora, holding a rainbow lollipop"></p>
<h1 align="center">Candyman</h1>
<p align="center"><strong>Your AI’s favorite dealer.</strong></p>
<p align="center"><a href="#install">Install</a> · <a href="#menu">Menu</a> · <a href="#mix-your-own">Mix your own</a> · <a href="evals/evidence/9d32524.json">Eval evidence</a></p>
<p align="center"><a href="https://github.com/paulodearaujo/candyman/actions/workflows/plugin-load-check.yml"><img alt="Claude Code and hook checks" src="https://github.com/paulodearaujo/candyman/actions/workflows/plugin-load-check.yml/badge.svg"></a> <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-8657ce"></a></p>

Use `mushrooms` when the first idea could belong to anyone. Try `mescaline` when the first screen could belong to any product.

**Mescaline and MDMA are works in progress (WIP).** For Mescaline, review the rendered result and try the main interaction before shipping. For MDMA, give it your draft and, if you have one, a short sample in your own voice.

Pick a mode before your first question or switch halfway through a conversation.

```sh
npx skills add paulodearaujo/candyman --skill candyman
```

Start a new session. Send `/candyman`, then your task. For the full plugin, [choose your client](#install).

## Menu

| When you want to… | Order | What it does |
| --- | --- | --- |
| Find a hook for a post, lesson or product | [mushrooms](skills/candyman/references/mushrooms.md) | Imagines a slightly different client and spots the pitch that could go to either one. |
| Design an interface with a point of view | [mescaline](skills/candyman/references/mescaline.md) (WIP) | Consults platform guidance, explores visual directions, and checks the result on its target platform. |
| Rewrite a draft so it still sounds like you | [mdma](skills/candyman/references/mdma.md) (WIP) | Keeps the writer's rhythm and details while cutting filler. Start with `/candyman mdma`. |

The names describe ways of working. A mode stays selected when you change topics, but it sits out unrelated tasks and exact answers.

## Mix your own

```text
/candyman mushrooms mescaline
```

Try: “Design a page for a zine library where visitors trade an issue they brought for one they want to read.” Look for a concept specific to the exchange, then use references to give that idea a form.

The first relevant mode leads. Other relevant modes check the same answer. A new selection replaces the old one. Repeated names count once. A typo leaves the selection intact.

**Controls:** `/candyman` starts mushrooms. `/candyman status` shows the selection. `/candyman off` or “normal mode” stops it. Changing the topic doesn’t.

**Upgrading from 1.x:** If your saved mode is no longer in the menu, pick an available one.

## Install

<details>
<summary><strong>OMP or Pi</strong></summary>

From a local checkout, run `omp -e .` or `pi -e .` to try it. For a persistent installation from the checkout, use `omp install .` or `pi install .`. Use `--candyman` to start enabled.

Each session saves its own selection. When you switch modes, the extension removes earlier Candyman rule messages from the model's input without deleting your conversation. Resuming a session refreshes the selected rules if the files have changed.

</details>

<details>
<summary><strong>Claude Code</strong></summary>

```text
/plugin marketplace add paulodearaujo/candyman
/plugin install candyman@candyman
```

Use the plugin command `/candyman:candyman mushrooms mescaline` if your client namespaces skills.

</details>

<details>
<summary><strong>Codex</strong></summary>

```sh
codex plugin marketplace add paulodearaujo/candyman
codex plugin add candyman@candyman
```

Invoke `$candyman mushrooms mescaline`. The [session guide](skills/candyman/SKILL.md) tells the agent to read only the selected files in [references](skills/candyman/references/). Skill-only clients rely on the model following those instructions rather than the OMP/Pi parser.

</details>

<details>
<summary><strong>Other clients</strong></summary>

OpenCode and Copilot commands are in [the OpenCode plugin](.opencode/plugins/candyman.mjs) and [Copilot integration](com.github.copilot/commands/candyman.md). Claude Code and Codex users can opt into automatic activation by creating `~/.claude/.candyman-always`; remove that file to disable automatic startup.

</details>

## Does it help?

We ran the full 25-case English catalog with and without Candyman. The table separates quality preference from delivery. Exact controls check delivery only.

| Mode | Cases | Wins | Losses | Ties | Disagreements | Exact controls | Delivery passes: with / without |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mushrooms | 14 | 4 | 1 | 0 | 8 | 1 | 11 / 9 |
| MDMA | 4 | 0 | 0 | 2 | 1 | 1 | 3 / 3 |
| Mescaline: design briefs | 3 | 2 | 1 | 0 | 0 | 0 | 2 / 2 |
| Mescaline: browser sites | 3 | 2 | 1 | 0 | 0 | 0 | 3 / 3 |
| Mushrooms + Mescaline | 1 | 1 | 0 | 0 | 0 | 0 | 1 / 1 |

The catalog is a regression check, not evidence of a general advantage. The [raw JSON](evals/evidence/9d32524.json) contains the paired answers, individual votes, label mappings, and checks. The [browser archive](evals/evidence/9d32524-browser.tar.gz) contains the six judged sites and original screenshots.

[Run your own comparison](evals/README.md)

## Check the package

Run `npm test` for adapter checks. With OMP installed, run `python3 scripts/check_pi_extension.py --runtime omp` to exercise the actual session without model calls. [Example tasks](evals/evals.json) cover each mode and the mix.

Plugin infrastructure adapted from [i-have-adhd](https://github.com/ayghri/i-have-adhd/tree/658a9d0ff51e087300d864d8fa3569426337f997). Catalog inspired by [DOSED](https://github.com/KrishnaShettyDev/dosed). See [LICENSE](LICENSE).

Mescaline adapts visual direction selection, prototype fidelity, and finish review from [Impeccable by Paul Bakaus](https://github.com/pbakaus/impeccable/tree/637e3adaa1adc72a38bbb80c82e1f200f239ceec). Candyman does not bundle its runner, hooks, or assets.
