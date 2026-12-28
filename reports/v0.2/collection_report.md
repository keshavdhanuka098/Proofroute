# ProofRoute collection report v0.2 (2026-12-27)

All labels are AI-proposed and **PENDING_HUMAN_REVIEW**. No human annotation exists (0 collected, 0 verified).

## Counts
| Data class | Evidence | Contradiction |
|---|---|---|
| NATURAL_REAL_WORLD | 42 | 42 |
| DERIVED_FROM_REAL_DATA | 93 | 114 |
| SYNTHETICALLY_ALTERED | 115 | 94 |

Total 500 records (original 300 preserved, 200 added).

## Source verification
Cited sources by status: {"BYTE_VERIFIED_CORPUS_COPY": 5, "BYTE_VERIFIED_PINNED_SNAPSHOT": 8, "CONFIRMED_BY_FETCH_TOOL": 19, "INACCESSIBLE": 4, "NOT_FOUND": 1, "TITLE_ONLY": 1}.
Byte-verified means SHA-256 pinned file and row/passage re-derived by the validator. "CONFIRMED_BY_FETCH_TOOL" means a fetch tool (often a stored copy) returned the excerpt; weaker than byte-level. Problems: W04 excerpt not on page; W09 text only in page title; W01 page date differs from recorded date; W02, W13, W20, W24 not retrievable; X01-X05, X08 URLs not retrievable, X07/X09/X10 opened but contain no relevant passage.
Records: {"NOT_VERIFIED": 10, "NO_PASSAGE": 10, "VERIFIED": 480}.

## Added data
Added 100 claims and 100 pairs, all from published COVID-19 research corpora (Check-COVID, HealthVer). **None come from government, RBI, World Bank or WHO sources** (not reachable from the workspace). The 74 Check-COVID pairs are annotator-written negations of news claims, so they are DERIVED, not natural. Of the 100 claims, only those whose claim group has one wording (35) are certainly unedited journalist text. 11 candidate pairs were rejected as not contradictions (reports/rejected_candidates.csv).

## Label review
Existing pairs reviewed; CT-001 and CT-002 changed from Numerical contradiction to Contextual disagreement (originals kept in v0_1_classification). Every pair carries contradiction_assessment: {"COMPATIBLE": 35, "CONTEXT_DATE": 12, "CONTEXT_DEFINITION": 6, "CONTEXT_METHOD": 22, "CONTEXT_SCOPE": 4, "GENUINE": 171}.

## Validation
0 errors. Validator now re-derives passages from pinned files, checks the 300 original records are unchanged, and --self-test confirms 18 detectors fire. Structural validity does not prove label correctness.
