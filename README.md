<p align="center"><img src="logo.png" width="140" height="140" alt="Candyman in a purple fedora, holding a rainbow lollipop"></p>
<h1 align="center">Candyman</h1>
<p align="center"><strong>Your AI’s favorite dealer.</strong></p>
<p align="center"><a href="#install">Install</a> · <a href="#menu">Menu</a> · <a href="#mix-your-own">Mix your own</a> · <a href="evals/evidence/9d32524.json">Eval evidence</a></p>
<p align="center"><a href="https://github.com/paulodearaujo/candyman/actions/workflows/plugin-load-check.yml"><img alt="Claude Code and hook checks" src="https://github.com/paulodearaujo/candyman/actions/workflows/plugin-load-check.yml/badge.svg"></a> <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-8657ce"></a></p>

Same prompt, different headspace. Pick a Candyman mode or mix your own.

**Mescaline and MDMA are works in progress (WIP).** For Mescaline, review the rendered result and try the main interaction before shipping. For MDMA, give it your draft and, if you have one, a short sample in your own voice.

```sh
npx skills add paulodearaujo/candyman --skill candyman
```

This installs the skill and its references, not the full plugin. Select your client, start a new session, and ask “Use the Candyman skill in mushrooms mode.” For the native extension or plugin, [choose your client](#install) instead.

## Menu

| When you want to… | Order | What it does |
| --- | --- | --- |
| Think outside the box | [mushrooms](skills/candyman/references/mushrooms.md) | Finds possibilities the obvious answer hides. |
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

Choose one installation method per client. These commands do not require a manual clone unless you want to try the OpenCode adapter from a checkout.

<details>
<summary><strong>OMP</strong></summary>

```sh
omp install 'github:paulodearaujo/candyman#main'
```

Restart OMP and run `/candyman mushrooms`. The [Git install](https://omp.sh/docs/plugins#install-from-npm-git-or-a-local-folder) loads the extension and skill.

</details>

<details>
<summary><strong>Pi</strong></summary>

```sh
pi install 'git:github.com/paulodearaujo/candyman@main'
```

Start a new Pi session and run `/candyman mushrooms`. The [Git package](https://docs.pi.dev/latest/packages) loads the extension and skill.

</details>

In OMP and Pi, use `--candyman` to start with Mushrooms enabled. Each session saves its own selection. Switching modes keeps your conversation and removes superseded Candyman rules from the model's current input.

<details>
<summary><strong>Claude Code</strong></summary>

```sh
claude plugin marketplace add paulodearaujo/candyman
claude plugin install candyman@candyman
```

Start a new Claude Code session and run `/candyman:candyman mushrooms`.

</details>

<details>
<summary><strong>Codex</strong></summary>

```sh
codex plugin marketplace add paulodearaujo/candyman
codex plugin add candyman@candyman
```

Start a new Codex session and invoke `$candyman mushrooms`.

</details>

<details>
<summary><strong>GitHub Copilot CLI</strong></summary>

```sh
copilot plugin marketplace add paulodearaujo/candyman
copilot plugin install candyman@candyman
```

Start a new session and ask “Use the Candyman skill in mushrooms mode.” The CLI accepts the repo's [Claude-compatible marketplace catalog](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference#marketplacejson).

</details>

<details>
<summary><strong>OpenCode</strong></summary>

```sh
npx skills add paulodearaujo/candyman --skill candyman -a opencode
```

Run the command in the project where you want the skill. Start a new session and ask “Use the Candyman skill in mushrooms mode.” This does not register `/candyman`. To try the [native adapter](.opencode/plugins/candyman.mjs), start `opencode` from a Candyman checkout.

</details>

Outside the OMP and Pi extensions, mode changes rely on the client following the [skill instructions](skills/candyman/SKILL.md). Claude Code and Codex plugin users can opt into automatic activation by creating `~/.claude/.candyman-always`; remove it to disable automatic startup.

## Does it help?

At revision `9d32524`, we ran the full 25-case English catalog with and without Candyman. That run predates the current references for all three modes. The table separates quality preference from delivery. Exact controls check delivery only.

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
