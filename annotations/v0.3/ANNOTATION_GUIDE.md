# Annotation guide (v0.2)

Two reviewers work separately, each with their own two sheets. Do not show each other answers, and do not open
`datasets/`, `reports/`, the v0.1 CSVs one folder up, or `ITEM_KEY_coordinator_only.csv`: they contain AI-proposed labels.
Judge only the statements and passages shown. Open the URL where you can and record `source_opened_yes_no`.
If a passage is missing from the source or altered, set `human_label` to `REJECT_SOURCE` and say why.
Some statements were deliberately altered for testing; the passage is what the named source says.

## Evidence sheet: `human_label`
| Label | Use when |
|---|---|
| SUPPORTED | The passage establishes every material part of the claim (rounding and simple arithmetic allowed). |
| PARTIALLY_SUPPORTED | At least one material part is established, another is not addressed, none is refuted. |
| UNSUPPORTED | The passage neither establishes nor refutes the claim. |
| CONTRADICTED | The passage states something that cannot be true if the claim is. Silence is not contradiction. |
| UNVERIFIABLE | The evidence could not be read, or the period has not happened yet. |

## Contradiction sheet: `human_label`
| Label | Use when |
|---|---|
| Numerical contradiction | Same entity, measure and time; values that cannot both hold beyond rounding. |
| Date and timeline contradiction | Same event, incompatible times or order. |
| Entity contradiction | Same relation assigned to different or swapped entities. |
| Factual contradiction | Incompatible facts not covered above. |
| Logical contradiction | One statement is, or implies, the negation of the other. |
| Contextual disagreement | They differ, but date, definition, scope or method could explain it. |
| AGREE | Same meaning, or both can be true. |
| NOT_COMPARABLE | They are about different things, so neither agreement nor contradiction applies. |

`contradiction_basis`: GENUINE, DATE, DEFINITION, SCOPE, METHOD, or leave blank for AGREE and NOT_COMPARABLE.
Tie-break: if only information outside the two statements explains the difference, use Contextual disagreement.

## After both finish (coordinator)
Join on `ITEM_KEY_coordinator_only.csv`, report agreement (for example Cohen's kappa) separately for each
`data_class`, and have a third person adjudicate disagreements. Only then may a label stop being pending.
