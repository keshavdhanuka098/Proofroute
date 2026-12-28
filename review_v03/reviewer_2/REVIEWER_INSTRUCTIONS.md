# ProofRoute v0.3: reviewer instructions

You are one of two independent reviewers. Your judgement is the point of this exercise, and there is no expected distribution of labels.

## Rules
1. Work alone. Do not discuss items or share your sheet until both reviewers have submitted.
2. Do not ask for, search for or open the dataset, its reports, the other sheet or any repository holding these files.
3. Do not use AI tools to suggest or check labels.
4. Judge only the statements and passages shown. Outside knowledge must not decide a label. Use links to check the source, not to find more evidence.
5. Some statements were deliberately altered for testing. A mismatch with the passage is not necessarily an error.
6. If you cannot decide, leave `human_label` blank and explain in `reviewer_notes`. Do not guess.

## How to work
Fill your name, date and independence answer on `START_HERE`. Then fill the yellow-headed columns on `Evidence` and `Contradiction`, batch 1 first. Do not add, delete or edit rows. Saving after each batch is fine. There are 276 items on each tab.

## Step 1: verify the source (`source_check`)
| Value | Meaning |
|---|---|
| VERIFIED | You opened the source and the passage is there, unaltered (ignore formatting differences). |
| PASSAGE_NOT_FOUND | The page or file opens, but you cannot find the passage. |
| PASSAGE_ALTERED | You find the passage, but the wording or numbers differ in a way that matters. |
| PAGE_INACCESSIBLE | The link does not open or cannot be read. |
| LINK_WITHHELD | No link is given for you to check (the file contains other people's labels). The coordinator checks it. |
| NOT_CHECKED | You did not check, or there is no passage. |

- Use `locator` to find a row (country and year) or a paper (`cord_id` and sentence numbers, counted from 0) in large files. If a file is too large to open, use NOT_CHECKED.
- A page may have changed since collection. Say what you saw and on what date in `reviewer_notes`.
- For pairs with two sources, record the worse result and say which side in the notes.
- If only one side's link is withheld, check the other and note this.
- Failing to open a source is not a reason to reject it. Label from the passage shown.
- Use `REJECT_SOURCE` as the label only when the passage is missing from the source or materially altered.

## Step 2: evidence labels
Question: what does **this passage** establish about the claim?

| Label | Use when | Example (invented) |
|---|---|---|
| SUPPORTED | Every material part is established. Rounding and simple arithmetic are allowed. | Claim "about 5,000 people"; passage "5,012 people". |
| PARTIALLY_SUPPORTED | At least one material part is established, another is not addressed, none is refuted. | Claim "5,000 people, mostly farmers"; passage gives only the count. |
| UNSUPPORTED | The passage neither establishes nor refutes the claim. | Passage is about rainfall. |
| CONTRADICTED | The passage states something that cannot be true if the claim is. | Claim "5,000 people"; passage "9,000 people" for the same date. |
| UNVERIFIABLE | There is no readable evidence, or the period has not happened yet. | "(no passage available)". |

Silence is not contradiction. If one part is refuted, use CONTRADICTED even if other parts are supported.

## Step 3: contradiction labels
Question: can statement A and statement B both be true? Label the **statements**; the passages are context. Record in `a_matches_passage` and `b_matches_passage` whether each statement is faithful to its own passage.

| Label | Use when |
|---|---|
| Numerical contradiction | Same entity, measure and time; values cannot both hold beyond rounding. |
| Date and timeline contradiction | Same event, incompatible times or order. |
| Entity contradiction | Same relation assigned to different or swapped entities. |
| Factual contradiction | Incompatible facts not covered above. |
| Logical contradiction | One statement is, or implies, the negation of the other. |
| Contextual disagreement | They differ, but date, definition, scope or method could explain it. |
| AGREE | Same meaning, or both can be true. |
| NOT_COMPARABLE | They are about different things. |

If two contradiction types fit, choose the most specific (numerical, date, entity), then logical, then factual.

## Step 4: contextual differences (`contradiction_basis`)
| Basis | The difference comes from | Example (invented) |
|---|---|---|
| GENUINE | Nothing contextual: the conflict is real. | Two different totals for the same city, year and definition. |
| DATE | Different periods or data vintages. | A 2024 estimate and a 2026 revision. |
| DEFINITION | Different meaning of the measure. | "Unemployed" counted with and without part-time seekers. |
| SCOPE | Different population or coverage. | City versus metropolitan area. |
| METHOD | Different way of measuring or modelling. | Survey versus satellite estimate; forecast versus measured value. |

- With one of the six contradiction types, use GENUINE. With Contextual disagreement, use DATE, DEFINITION, SCOPE or METHOD (the main one). Leave blank for AGREE, NOT_COMPARABLE and REJECT_SOURCE.
- The statements, passages, titles and dates shown may be used to identify context. If only information beyond the two statements explains the difference, use Contextual disagreement.
- Do not assume a contextual explanation just because two sources differ. There must be a concrete reason to think it applies; note it.

## Submit
Send your completed workbook to the coordinator only.
