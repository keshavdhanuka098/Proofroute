# v0.3 independent review: coordinator workflow

COORDINATOR ONLY. Never give reviewers this folder or the repository.
This package supersedes the blank sheets in `annotations/v0.2/` and `annotations/v0.3/` (left unchanged). Do not mix them.

All 552 records are PENDING_HUMAN_REVIEW. No human responses or agreement figures exist yet.

## Before sending
- Recruit two people who did not build the dataset and have not seen it. Agree how UNVERIFIABLE replay cases and quote fragments will be treated.
- Recommended: pilot batch 1, and if the rubric is unclear, revise it before batches 2-4 (record the change; pilot items should then be reported separately).

## Steps
1. Send `reviewer_1_package.zip` to reviewer 1 and `reviewer_2_package.zip` to reviewer 2, separately.
2. Each returns a completed workbook. Store the originals read-only.
3. From this folder:
   `python -I scripts/score_annotations.py R1.xlsx R2.xlsx --key coordinator/ITEM_KEY.csv --audit coordinator/audit_priority_queue.csv --out results --fill-adjudication coordinator/adjudication.xlsx`
   Needs Python 3 and openpyxl.
4. Verify the withheld links yourself (`full_source_urls` in the adjudication workbook).
5. A third person adjudicates `results/adjudication_filled.xlsx`, filtering on `state`. Also spot-check a random sample of AGREED items, since two reviewers can share an error.
6. Promoting any label out of PENDING_HUMAN_REVIEW is a separate, deliberate step. No script here does it.

## What the scorer rejects
A rejected submission produces no output files. Return it to the reviewer with the message. Causes: wrong reviewer's file; items missing, duplicated, added or moved between tabs; edited issued columns or headers; extra or missing tabs; formulas; values outside the dropdown lists; a basis that does not fit its label; REJECT_SOURCE with a source check other than PASSAGE_NOT_FOUND or PASSAGE_ALTERED; missing name, date (YYYY-MM-DD) or independence attestation; the same name on both. Sorting rows is allowed. Content is compared with the blank sheets in `reviewer_1/` and `reviewer_2/`, so keep those blank.

## Reading the results
- `agreement_report.json`: percent agreement, disagreement rate, Cohen's kappa, per-label specific agreement and confusion counts; overall and by data class, batch and priority. `source_check` holds the same measures for source verification.
- `case_comparison.csv`: one row per record. `state` covers labels and basis; `source_state` covers the source check.
- `source_check_disagreements.csv`: records where both reviewers gave a source check and the values differ. This includes differences such as LINK_WITHHELD against NOT_CHECKED.
- A record is `INCOMPLETE` if either reviewer left a required field empty (label, source check, and for contradictions both passage matches and any required basis). Agreement figures use every record where both gave that particular value, so `labelled_by_both` can exceed `complete`.
- Every record stays PENDING_HUMAN_REVIEW, complete or not.
- Report by data class. Batch 1 is enriched for doubtful items, so it does not represent the whole set.
- Kappa is `null` when it is undefined.
- Agreement is not accuracy, and not a ProofRoute benchmark.

## Priority (`coordinator/audit_priority_queue.csv`)
P1 = specific doubt recorded (reasons listed). P2 = other natural. P3 = derived. P4 = synthetically altered.
Reviewer batches differ on purpose: batch 1 = all P1 plus an equal number of random controls; batch 2 = remaining natural; 3 and 4 = derived and synthetic mixed.

## Blinding limits
AI labels, explanations, case IDs, data class and label-bearing links are absent from reviewer files. Reviewers can still infer that some statements were altered or negated, corpus names appear in source titles, and anyone who searches for a public corpus can find its labels.

## Rebuild and test
`python tests/test_review_package.py` runs from the standalone coordinator ZIP or the full repository; two repository tests are skipped in the standalone copy. `python -I scripts/build_review_package.py` needs the full repository and refuses to overwrite human input.
