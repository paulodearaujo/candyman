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
| Find a hook for a post, lesson or product | [mushrooms](skills/candyman/references/mushrooms.md) | Imagines a slightly different client and spots the pitch that could go to either one. |
| Share scarce time, equipment or attention | [lsd](skills/candyman/references/lsd.md) | Borrows a handoff rule from another field and checks whether it works at peak demand. |
| Set a boundary or give difficult feedback | [mdma](skills/candyman/references/mdma.md) | Writes for someone who may have a good reason and someone who may hear a loophole. |
| Choose between options with incomplete evidence | [ketamine](skills/candyman/references/ketamine.md) | Finds what would reverse the choice and how to check it cheaply. |
| Debug code or audit a calculation | [amphetamine](skills/candyman/references/amphetamine.md) | Checks a small example against the requirement, then challenges the diagnosis with a nearby case. |
| Redesign a process without a key resource | [dmt](skills/candyman/references/dmt.md) | Looks for an existing action that could do the missing job. |
| Turn rough notes into a personal draft | [alcohol](skills/candyman/references/alcohol.md) | Keeps the words a stranger telling the same story would never use. |

The names describe ways of working. A mode stays selected when you change topics, but it sits out unrelated tasks and exact answers.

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

The first relevant mode leads. Other relevant modes check the same answer. A new selection replaces the old one. Repeated names count once. A typo leaves the selection intact.

**Controls:** `/candyman` starts mushrooms. `/candyman status` shows the selection. `/candyman off` or “normal mode” stops it. Changing the topic doesn’t.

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
