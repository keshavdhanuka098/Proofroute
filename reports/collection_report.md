# ProofRoute evaluation dataset v0.3: collection report

Generated 2026-12-28 by `scripts/make_report.py` from `collection_summary.json`.

## 1. What "verified" means here

No record in this dataset has a human-verified label. **0 human-verified ground-truth labels exist**; all 552 records are `PENDING_HUMAN_REVIEW`. The annotation sheets are blank (0 filled human cells found).

What this report calls *source-verified* is weaker: an AI audit (me, working from the stored passages) checked whether a passage exists and whether it supports a claim. Those results are stored in each record's `audit_v03` block as proposals and are never written into `expected_label`/`expected_classification`.

Passage verification levels:
- **L2, byte-verified**: the passage was re-derived from a pinned SHA-256 dataset snapshot or a corpus copy (13 cited sources).
- **L1, fetch-tool quote**: a web-fetch tool returned the quote for the URL (65 cited sources). The tool returns a model-written answer about the page, usually from a stored copy, not raw bytes. It can paraphrase, and its page dates sometimes conflicted with page content. L1 is evidence the page exists and says roughly this, not proof of the exact wording.
- **L0, not verified**: inaccessible, not found, or title only (6 cited sources).

Raw page bytes could not be captured here (this workspace's network blocks rbi.org.in, worldbank.org, who.int and data.gov.in). `scripts/snapshot_web.py` does the raw capture and `--verify` check on a machine with access. Until it is run, the L1 sources stay L1. The files in `sources/snapshots/` are fetch-tool extracts, not page copies.

## 2. Record counts

| Data class | Evidence | Contradiction |
|---|---|---|
| NATURAL_REAL_WORLD | 68 | 68 |
| DERIVED_FROM_REAL_DATA | 93 | 114 |
| SYNTHETICALLY_ALTERED | 115 | 94 |
| **Total** | 276 | 276 |

500 records are carried over unchanged from v0.2 (the validator checks this field by field; v0.2 records only gained an `audit_v03` block and an `organization` field on sources). v0.3 added 26 evidence and 26 contradiction records, all `NATURAL_REAL_WORLD`, from RBI, World Bank, WHO, MoSPI, Ministry of Finance, BLS and CDC pages, plus 3 pairs from news articles quoting PIB Fact Check. 156 pairs outside the natural class are contradictions by construction (derived or altered), not found in the wild.

## 3. Task 1: audit of the 42 v0.2 natural evidence cases

| Audit result | Cases |
|---|---|
| CLAIM_SOURCE_INACCESSIBLE | 1 |
| CONTRADICTION_LABEL_QUESTIONED | 2 |
| DIRECT_SUPPORT | 9 |
| INDIRECT_OR_OVERSTATED | 6 |
| NON_SUPPORT_CONFIRMED | 15 |
| PARTIAL_LABEL_CONFIRMED | 8 |
| SUPPORT_BY_ARITHMETIC | 1 |

- **Genuinely verified (passage exists and directly supports the claim): 9**, plus 1 supported by arithmetic over the passage.
- Passage status across the 42: 39 VERIFIED, 3 NOT_VERIFIED.
- Label changes proposed (not applied): EV-107, EV-108, EV-177, EV-188, EV-208, EV-215, EV-219, EV-236.
- Source flags: EV-078, EV-107, EV-108.
- 35 of the natural v0.2 cases come from claim corpora. For the 35 Check-COVID cases the corpus gives the paper title and CORD-19 id; I located the DOI/URL for 33 by web search (fetch-tool confirmed, stored in `audit_v03.original_paper`) and 2 (EV-211, EV-234) are not found. The 7 HealthVer cases have no paper identifier in the corpus and stay unresolved.

## 4. Task 2: audit of the 42 v0.2 natural contradiction pairs

| Audit result | Pairs |
|---|---|
| COMPATIBLE_CONFIRMED | 3 |
| CONTEXT_BASIS_WEAK | 5 |
| CONTEXT_CONFIRMED | 11 |
| GENUINE_CONFIRMED | 9 |
| RECLASSIFIED | 10 |
| SOURCE_PROBLEM | 4 |

- **Genuine contradictions confirmed: 9.** Of the 15 pairs v0.2 labelled GENUINE, 6 were reclassified to context differences.
- Classification changes proposed (not applied): CT-011, CT-013, CT-015, CT-225, CT-227, CT-242, CT-244, CT-249, CT-250. Assessment-only change: CT-010.
- Proposed assessment: COMPATIBLE 3, CONTEXT_DATE 11, CONTEXT_DEFINITION 4, CONTEXT_METHOD 6, CONTEXT_SCOPE 6, GENUINE 9, NOT_COMPARABLE 1, NOT_DETERMINABLE 2.
- Audit confidence: HIGH 12, LOW 9, MEDIUM 21. LOW means the basis for the proposal is thin; treat those as open questions.
- Several CONTEXT_DATE labels have no date in the sources; they are marked CONTEXT_BASIS_WEAK.
- CT-010 was attributed to RBI versus World Bank, but side A is a rating-agency note; the difference is a date. CT-013 was labelled AGREE but depends on a December rate change reported only by a page that is inaccessible.

## 5. Task 3: source diversity

46 registry entries were added from 35 distinct documents. Every one stores URL, title, retrieval date, the fetched quote and a snapshot extract. 12 further fetched records were not used and are kept in `sources/v03_unused_candidates.json`.

Cited documents by organization (distinct URLs):

| Organization | Documents |
|---|---|
| WHO | 19 |
| RBI | 11 |
| World Bank | 9 |
| World Bank (data mirror) | 3 |
| Our World in Data | 3 |
| WMO | 3 |
| MoSPI | 3 |
| HealthVer corpus | 3 |
| News outlet (reported viral claim) | 3 |
| PIB Fact Check (via news outlet) | 3 |
| Check-COVID corpus | 2 |
| CDC | 2 |
| BLS | 2 |
| NOAA (data mirror) | 1 |
| The Weather Network | 1 |
| The Lancet | 1 |
| Global temperature series (data mirror) | 1 |
| Ministry of Finance (India) | 1 |
| United Nations | 1 |
| CIDRAP | 1 |
| Government of India (News On AIR) | 1 |
| Deccan Herald | 1 |
| Onmanorama | 1 |

Records that cite each organization (a record can cite two):

| Organization | Records |
|---|---|
| Check-COVID corpus | 348 |
| World Bank (data mirror) | 148 |
| Our World in Data | 102 |
| RBI | 44 |
| WHO | 39 |
| World Bank | 26 |
| HealthVer corpus | 26 |
| NOAA (data mirror) | 23 |
| WMO | 6 |
| MoSPI | 6 |
| Global temperature series (data mirror) | 5 |
| CDC | 4 |
| BLS | 4 |
| Ministry of Finance (India) | 3 |
| Government of India (News On AIR) | 3 |
| News outlet (reported viral claim) | 3 |
| PIB Fact Check (via news outlet) | 3 |
| The Weather Network | 2 |
| The Lancet | 2 |
| United Nations | 2 |
| CIDRAP | 1 |
| Deccan Herald | 1 |
| Onmanorama | 1 |

Heavy skew remains: Check-COVID text and World Bank data mirrors dominate record counts. The new official-source records raise the RBI, WHO and World Bank share but do not balance it.

**Finding about the new pairs:** the 26 new natural pairs split as: AGREE / COMPATIBLE 5, Contextual disagreement / CONTEXT_DATE 15, Contextual disagreement / CONTEXT_DEFINITION 1, Contextual disagreement / CONTEXT_METHOD 2, Factual contradiction / GENUINE 3. The 23 pairs from RBI, World Bank, WHO and other official pages contain no genuine contradiction; official bodies rarely contradict each other, and apparent conflicts are a different date, definition or method. The 3 proposed-genuine pairs are different in kind: a viral claim versus a PIB Fact Check denial of it, both as reported by the same news article. The claim text is the outlet's report, not the original message, and both sides are L1 fetch-tool quotes. Confidence is MEDIUM. Two more candidates from the same search (a monitoring-rules claim and an e-bicycle video) were left out as weaker.

New natural evidence cases, proposed labels: PARTIALLY_SUPPORTED 4, SUPPORTED 9, UNSUPPORTED 13.

- **Quality flags:** CT-254, CT-258, EV-255, EV-276 are flagged `CLAIM_IS_QUOTE_FRAGMENT`: the statement is a verbatim fragment with no subject (for example a rate change quoted without saying whose). They are kept so IDs stay stable, but reviewers should read them only with the source passage, and scoring may exclude them.

## 6. Inaccessible or unsupported sources

- Cited web sources not verified: 6 (W04 NOT_FOUND, W09 TITLE_ONLY, W20 INACCESSIBLE, W02 INACCESSIBLE, W24 INACCESSIBLE, W13 INACCESSIBLE).
- Rechecking the 10 evidence URLs flagged inaccessible in v0.2: 4 now accessible, 6 still inaccessible.
- 10 records have no usable passage or an unverified one.

## 7. Human annotation

`annotations/v0.2/` and `annotations/v0.3/` each hold a reviewer 1 sheet and a reviewer 2 sheet for evidence and contradiction cases, plus a coordinator-only item key. Human columns are empty and AI labels are not shown to reviewers. The exporter refuses to overwrite a sheet that contains human input. Nothing has been adjudicated and no agreement statistic exists.

## 8. Validation

`scripts/validate_dataset.py`: **0 errors**. `--self-test` injects 27 known defects (tampered passage, deleted v0.2 record, changed v0.2 field, AI label marked human-verified, filled human cell, missing snapshot, and so on) and confirms each is detected. The validator checks internal consistency, not whether labels are correct.

## 9. Limitations

- No human ground truth, and no benchmark or accuracy figure of any kind is reported or implied.
- L1 sources rest on a fetch tool's answer. Raw snapshots are not yet captured.
- The audit is one AI pass. The proposals can be wrong, which is why they are separate from the labels.
- Natural genuine contradictions are few (9 audited from v0.2, plus 3 newly proposed), and none comes from official-versus-official sources.
- Subagents reported some page dates that conflicted with page content; those fields are recorded as shown by the tool.

## 10. History

- v0.1: 300 records. v0.2: +200 records, sources pinned, labels split into classes, two-reviewer sheets (`reports/v0.2/`). v0.3: audit of the 84 natural v0.2 records, +52 natural records, org field, validator extended. Nothing was deleted; `datasets/v0.1/` and `datasets/v0.2/` keep the earlier versions.
