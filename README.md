# Candyman

Pick how your agent thinks before the first question. Switch when the work changes.

```text
/candyman lsd mdma
```

Now ask how to make reporting a mistake less intimidating. LSD borrows a working mechanism from another field. MDMA checks whether a person would feel comfortable using it. You get one proposal, not two monologues.

## Session controls

| Command | Effect |
| --- | --- |
| `/candyman` | Start with psilocybin. |
| `/candyman ketamine amphetamine` | Replace the selection. The first mode leads, the next checks or changes the same answer. |
| `/candyman status` | Show the selection without changing it. |
| `/candyman off` | Stop. You can also say “stop candyman mode” or “normal mode”. |

Send the command, then the task. Pick any number of modes, separated by spaces. Repeated names count once. A typo leaves your previous selection intact. The mode survives topic changes. Exact requests still get exact answers.

## Menu

| Mode | What changes |
| --- | --- |
| psilocybin | Look at a familiar problem through the detail everyone missed. |
| lsd | Borrow a mechanism from an unrelated field. |
| mdma | Look for what makes a request hard to accept or decline. |
| ketamine | Reconsider a decision without defending sunk work. |
| amphetamine | Follow a consequential detail across handoffs. |
| cannabis | Follow a tangent to uncover a useful side effect. |
| dmt | Imagine the central object never existed, then bring back the constraints. |
| alcohol | Recover the human voice under a polished draft. |

The names describe writing and reasoning strategies. No intoxication roleplay or claims about drug effects.

## Install

### OMP or Pi

From a local checkout, run `omp -e .` or `pi -e .` to try it. For a persistent installation from the checkout, use `omp install .` or `pi install .`. Use `--candyman` to start enabled. The extension saves your selection per session and injects only selected sections when needed. Switching does not erase earlier conversation history.

### Claude Code

```text
/plugin marketplace add paulodearaujo/candyman
/plugin install candyman@candyman
```

Use the plugin command `/candyman:candyman lsd mdma` if your client namespaces skills.

### Codex

```sh
codex plugin marketplace add paulodearaujo/candyman
codex plugin add candyman@candyman
```

Invoke `$candyman lsd mdma`. The [session guide](skills/candyman/SKILL.md) tells the agent to read only the selected files in [references](skills/candyman/references/). Skill-only clients rely on the model following those instructions rather than the OMP/Pi parser.

### Other clients

For a standalone skill, run `npx skills add paulodearaujo/candyman --skill candyman`. OpenCode and Copilot commands are in [the OpenCode plugin](.opencode/plugins/candyman.mjs) and [Copilot integration](com.github.copilot/commands/candyman.md). Claude Code and Codex users can opt into automatic activation by creating `~/.claude/.candyman-always`; remove that file to disable automatic startup.

## Check the package

Run `npm test` for adapter checks. With OMP installed, run `python3 scripts/check_pi_extension.py --runtime omp` to exercise the actual session without model calls. [Example tasks](evals/evals.json) cover each mode and two combinations.

Plugin infrastructure adapted from [i-have-adhd](https://github.com/ayghri/i-have-adhd/tree/658a9d0ff51e087300d864d8fa3569426337f997). Catalog inspired by [DOSED](https://github.com/KrishnaShettyDev/dosed). See [LICENSE](LICENSE).
