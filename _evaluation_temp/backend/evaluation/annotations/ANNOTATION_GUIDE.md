# Annotation guide

Every label in this dataset is an AI proposal (`PENDING_HUMAN_REVIEW`). Nothing is ground truth until a person confirms it.

## Procedure
1. Hide `suggested_label` and `explanation` (move those columns off screen) and decide your own label first.
2. Open the URL and find the passage. For datasets, open the pinned CSV (`sources/raw/`) and find the row named in the passage. For web excerpts, find the exact words on the live page or an archived copy.
3. Judge only against the cited passage, not your background knowledge.
4. Unhide the suggestion, compare, and fill `human_label`, `reviewer`, `review_date` (YYYY-MM-DD) and `reviewer_notes`.
5. Cannot open the source, or the excerpt is missing or altered? Set `human_label` to `REJECT_SOURCE` and say why.
6. Have a second reviewer label independently. Adjudicate disagreements and report agreement (for example Cohen's kappa).

Do not edit `label_status` in the JSONL by script. Change it only for records whose human label is recorded.

## Evidence labels
| Label | Use when |
|---|---|
| SUPPORTED | The passage establishes every material part of the claim (rounding and simple arithmetic allowed). |
| PARTIALLY_SUPPORTED | At least one material part is established, another is not addressed. If any part is refuted, use CONTRADICTED. |
| UNSUPPORTED | The passage neither establishes nor refutes the claim. |
| CONTRADICTED | The passage states something that cannot be true if the claim is. Silence is not contradiction. |
| UNVERIFIABLE | `EVIDENCE_INACCESSIBLE`: it may exist but could not be read. `EVIDENCE_DOES_NOT_EXIST_YET`: the period has not happened; the passage only shows where the series ends. |

## Contradiction labels
| Label | Use when |
|---|---|
| Numerical contradiction | Same entity, measure and time; values that cannot both hold beyond rounding. |
| Date and timeline contradiction | Same event, incompatible times or order. |
| Entity contradiction | Same relation assigned to different or swapped entities. |
| Factual contradiction | Incompatible facts not covered above (for example opposite direction of change). |
| Logical contradiction | One statement is, or implies, the negation of the other. |
| Contextual disagreement | They differ, but method, definition, scope, source or vintage could explain it. |
| AGREE | Same meaning (`semantically_equivalent`) or both can be true (`compatible`). |

Tie-break: if the difference is explained only by information in the sources and not in the statements, prefer Contextual disagreement and note it.
