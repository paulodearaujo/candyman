# Candyman 2.0 evaluation

| Mode | Control | Requests | Wins | Losses | Ties |
| --- | --- | ---: | ---: | ---: | ---: |
| `mushrooms` | No skill | 20 | 8 | 5 | 7 |
| `mescaline` | No skill | 4 | 2 | 1 | 1 |
| `mescaline` | `frontend-design` | 4 | 4 | 0 | 0 |

## Brainstorming

We screened 20 English brainstorming requests from [Allen AI's WildChat-1M](https://huggingface.co/datasets/allenai/WildChat-1M). Both arms used the same generator tier and request, with no tools, history, or other skills. Only the candidate received Candyman's shared rules and the `mushrooms` reference. Two configured judge roles compared blinded answers in both presentation orders for useful originality, feasibility, and fidelity to the brief. Disagreement counted as a tie. The screened sample is not representative of all use.

## Interface design

The four briefs asked for a night-bus editorial, a traffic incident desk, a park comparison, and an art print picker. All three arms received the same reference notes and generated standalone HTML with the same generator tier. We rendered each at 390 and 1280 pixels with network access and JavaScript disabled. A model judge compared the screenshots in both orders for composition, fit to the brief, and legibility. Disagreement counted as a tie.

`mescaline` won against no skill on the incident desk and the park comparison. It tied on the night-bus editorial and lost on the print picker: the no-skill version put more of the options in view on a phone. The `frontend-design` control used the full locally installed reference.

These comparisons used the release's mode instructions in isolated model calls. The visual test measures what the model did with supplied references, not how it finds references or how a site works in production. Neither test measured the two-mode mix or human preference. See [how to run the text evaluation](README.md) separately from the [host checks](../README.md#check-the-package).
