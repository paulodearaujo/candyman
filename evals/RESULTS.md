# Candyman 2.0 evaluation

| Mode | Control | Requests | Wins | Losses | Ties | Disagreements |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `mushrooms` | No skill | 20 | 8 | 5 | 0 | 7 |

## Brainstorming: original 2.0 reference

We screened 20 English brainstorming requests from [Allen AI's WildChat-1M](https://huggingface.co/datasets/allenai/WildChat-1M). Both arms used the same generator tier and request, with no tools, history, or other skills. Only the candidate received Candyman's shared rules and the original 2.0 `mushrooms` reference. Two configured judge roles compared blinded answers in both presentation orders for useful originality, feasibility, and fidelity to the brief. A win, loss, or tie required the same verdict across all four judgments. The other seven cases are disagreements, including splits between a preference and a tie. This screened sample does not establish a consistent advantage or measure later wording changes.

## Interface design

Mescaline is a work in progress. In a paired prerelease vacation-rental brief, both arms used GPT-6.2 Sol at high reasoning effort with the same brief, tools, and time allowance. Both reached the deadline, including after a matched continuation. A blinded judge then opened both outputs at desktop and phone widths. The no-skill control supported searching, inspecting a property, and reaching a simulated booking decision. Mescaline delivered an entry point that referenced missing CSS and JavaScript, preventing the same task.

This is a delivery failure on one task, not a comparison of two completed visual designs. Earlier screenshot comparisons applied to another revision of Mescaline. Neither evaluation measures mixed modes or establishes human preference. See [how to run the evaluations](README.md) and [how to check the package](../README.md#check-the-package).
