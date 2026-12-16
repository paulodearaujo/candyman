<p align="center"><img src="logo.png" width="140" height="140" alt="Candyman in a purple fedora, holding a rainbow lollipop"></p>
<h1 align="center">Candyman</h1>
<p align="center"><strong>Your AI’s favorite dealer.</strong></p>
<p align="center"><a href="#install">Install</a> · <a href="#menu">Menu</a> · <a href="#mix-your-own">Mix your own</a> · <a href="evals/RESULTS.md">Blind test</a></p>
<p align="center"><a href="https://github.com/paulodearaujo/candyman/actions/workflows/plugin-load-check.yml"><img alt="Claude Code and hook checks" src="https://github.com/paulodearaujo/candyman/actions/workflows/plugin-load-check.yml/badge.svg"></a> <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-8657ce"></a></p>

> My essays stay online when I change my mind. Give me one homepage line under ten words.

| Without Candyman | With Candyman (pilot) |
| --- | --- |
| Change your mind. Your essays stay online. | **I change my mind. The essays stay.** |

[Same model, same request.](evals/RESULTS.md#case-1) One sounds like a hosting service. The other sounds like the person who wrote the essays.

Candyman gives your agent seven ways to approach a task. Pick one before the first question or switch halfway through a conversation.

```sh
npx skills add paulodearaujo/candyman --skill candyman
```

Start a new session. Send `/candyman`, then your task. For the full plugin, [choose your client](#install).

## Menu

| When you want to… | Order | What it does |
| --- | --- | --- |
| Escape a generic answer | [mushrooms](skills/candyman/references/mushrooms.md) | Starts with the detail that makes this request different. |
| Steal a good idea from another field | [lsd](skills/candyman/references/lsd.md) | Borrows a working mechanism, not just a metaphor. |
| Say the hard thing | [mdma](skills/candyman/references/mdma.md) | Keeps the point clear and gives the other person room to disagree. |
| Decide whether to scrap a year of work | [ketamine](skills/candyman/references/ketamine.md) | Compares what happens next without defending past effort. |
| Catch a misleading number | [amphetamine](skills/candyman/references/amphetamine.md) | Follows one detail through every handoff. |
| Rethink the whole product | [dmt](skills/candyman/references/dmt.md) | Removes the central object, then brings the constraints back. |
| Sound like yourself again | [alcohol](skills/candyman/references/alcohol.md) | Cuts the corporate polish from a draft. |

The names are shorthand for reasoning and writing strategies. No intoxication roleplay.

## Mix your own

```text
/candyman lsd mdma
```

Ask how to make reporting a mistake less intimidating. In [our test](evals/RESULTS.md#case-9), both answers borrowed aviation’s near-miss reports. The mix also let people report anonymously and correct the summary before anyone shared it.

| Try this | For this |
| --- | --- |
| `/candyman ketamine amphetamine` | Challenge a launch decision, then check which failures got left out of the numbers. |
| `/candyman dmt ketamine` | Imagine the service without an app, then decide whether that would actually help. |
| `/candyman alcohol mdma` | Write a direct apology, then check it from the recipient’s side. |

The first mode leads. Each additional mode challenges or changes the same answer. A new selection replaces the old one. Repeated names count once. A typo leaves the selection intact.

**Controls:** `/candyman` starts mushrooms. `/candyman status` shows the selection. `/candyman off` or “normal mode” stops it. Changing the topic doesn’t.

## Install

<details>
<summary><strong>OMP or Pi</strong></summary>

From a local checkout, run `omp -e .` or `pi -e .` to try it. For a persistent installation from the checkout, use `omp install .` or `pi install .`. Use `--candyman` to start enabled. The extension saves your selection per session and injects only selected sections when needed. Switching does not erase earlier conversation history.

</details>

<details>
<summary><strong>Claude Code</strong></summary>

```text
/plugin marketplace add paulodearaujo/candyman
/plugin install candyman@candyman
```

Use the plugin command `/candyman:candyman lsd mdma` if your client namespaces skills.

</details>

<details>
<summary><strong>Codex</strong></summary>

```sh
codex plugin marketplace add paulodearaujo/candyman
codex plugin add candyman@candyman
```

Invoke `$candyman lsd mdma`. The [session guide](skills/candyman/SKILL.md) tells the agent to read only the selected files in [references](skills/candyman/references/). Skill-only clients rely on the model following those instructions rather than the OMP/Pi parser.

</details>

<details>
<summary><strong>Other clients</strong></summary>

OpenCode and Copilot commands are in [the OpenCode plugin](.opencode/plugins/candyman.mjs) and [Copilot integration](com.github.copilot/commands/candyman.md). Claude Code and Codex users can opt into automatic activation by creating `~/.claude/.candyman-always`; remove that file to disable automatic startup.

</details>

## Does it help?

In the [first ten comparisons](evals/RESULTS.md), Candyman won five, lost three and tied twice. We revised two modes and removed one after it repeatedly made simple tasks harder. The examples come from that pilot. They do not establish an advantage on new tasks.

[Inspect the raw answers](https://github.com/paulodearaujo/candyman/blob/911f88d1eda0aeadc9be0b7e3cd7eb23851f6412/evals/ab/final.jsonl) · [Run your own comparison](evals/README.md)

## Check the package

Run `npm test` for adapter checks. With OMP installed, run `python3 scripts/check_pi_extension.py --runtime omp` to exercise the actual session without model calls. [Example tasks](evals/evals.json) cover each mode and two combinations.

Plugin infrastructure adapted from [i-have-adhd](https://github.com/ayghri/i-have-adhd/tree/658a9d0ff51e087300d864d8fa3569426337f997). Catalog inspired by [DOSED](https://github.com/KrishnaShettyDev/dosed). See [LICENSE](LICENSE).
