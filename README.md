# ProofRoute evaluation dataset, v0.3

Evidence-support and contradiction cases for evaluating ProofRoute. This directory holds data and scripts only; the ProofRoute application is untouched.

**Read this first:** there are **no human-verified labels**. All 552 records are `PENDING_HUMAN_REVIEW`. Source verification (a passage exists and appears to say what is claimed) is not human ground truth. No accuracy or benchmark figure is reported here.

## Contents (v0.3)

| | Evidence | Contradiction |
|---|---|---|
| NATURAL_REAL_WORLD | 68 | 68 |
| DERIVED_FROM_REAL_DATA | 93 | 114 |
| SYNTHETICALLY_ALTERED | 115 | 94 |
| Total | 276 | 276 |

- `datasets/evidence_cases.jsonl`, `datasets/contradiction_cases.jsonl`: current data (v0.1 and v0.2 copies in `datasets/v0.1/`, `datasets/v0.2/`; per-class files in `datasets/by_data_class/`).
- `sources/source_registry.json`: 78 sources (URL, title, retrieval date, passage, SHA-256 where applicable, `organization`, `verification_v03`).
- `sources/snapshots/W*.json`: one per web source. These are **fetch-tool extracts, not raw page copies.**
- `annotations/v0.2/`, `annotations/v0.3/`: blank sheets for two independent reviewers, plus a coordinator-only key and `ANNOTATION_GUIDE.md`.
- `reports/collection_report.md` and `collection_summary.json`: actual counts. `reports/v0.2/`: the earlier report.

## Data classes

- **NATURAL_REAL_WORLD**: text that exists in a real source as published (or a real claim paired with a real source passage). The pairing and the label are still ours.
- **DERIVED_FROM_REAL_DATA**: built from real data but with annotator-written or computed parts (for example Check-COVID REFUTE claims are annotator negations; pairs computed from real numbers).
- **SYNTHETICALLY_ALTERED**: real text deliberately edited. Never present these as natural.

## Verification levels

- **L2**: re-derived from a pinned SHA-256 snapshot or corpus copy (13 cited sources).
- **L1**: a fetch tool returned the quote (59 cited sources). Weaker than byte-level.
- **L0**: inaccessible, not found, or title only (6 cited sources: W02, W04, W09, W13, W20, W24).

## What v0.3 changed

1. Audited the 42 natural evidence and 42 natural contradiction records. Results are in each record's `audit_v03` block, as proposals. `expected_label` and `expected_classification` were not changed.
2. Added 26 evidence and 26 contradiction records (IDs continue after v0.2) from RBI, World Bank, WHO, MoSPI, Ministry of Finance, BLS and CDC pages. The 23 official-source pairs contain no genuine contradiction (date, definition or method differences, or compatible). 3 pairs are a viral claim versus a PIB Fact Check denial, as reported by news outlets (proposed GENUINE, MEDIUM confidence).
3. Added the `organization` field and snapshot files for web sources.
4. Flagged 4 new records (EV-255, EV-276, CT-254, CT-258) whose text is a subject-less quote fragment (`quality_flags`).
5. Extended the validator (it also checks that all 500 v0.2 records are unchanged) and new blank annotation sheets in `annotations/v0.3/`.

Headline audit numbers (details in the report): 9 evidence cases directly verified, 9 audited contradiction pairs confirmed genuine (plus 3 newly proposed), 6 cited sources unverified, 9 contradiction labels proposed for reclassification.

## Reproduce

Run from this directory with `python -I`:

```
scripts/collect_sources.py / build_dataset.py   # v0.1 pipeline (guarded against erasing v0.2)
scripts/upgrade_v02.py                          # v0.1 -> v0.2
scripts/upgrade_v03.py                          # v0.2 -> v0.3 (reads datasets/v0.2, sources/source_registry_v0.2.json)
scripts/export_annotations.py --version 0.3     # refuses to overwrite sheets that contain human input
scripts/validate_dataset.py --self-test         # exit 0 = no errors
scripts/make_report.py                          # regenerate reports/collection_report.md
scripts/snapshot_web.py --capture --verify      # run where the sites are reachable
```

## Limitations

- No human labels; no inter-annotator agreement.
- L1 sources rest on a fetch tool's answer, and raw snapshots have not been captured (the build workspace could not reach the sites). Run `snapshot_web.py` to upgrade them.
- For the 35 Check-COVID natural cases the original paper's DOI/URL was found for 33 (fetch-tool confirmed, in `audit_v03.original_paper`); 2 and all HealthVer cases remain unresolved.
- Few natural genuine contradictions exist; the 3 new ones are news-reported claim/denial pairs, not official-versus-official.
- Source mix is skewed toward Check-COVID text and World Bank data mirrors.
- The audit is a single AI pass; proposals can be wrong.

## Next

Reviewers fill the sheets independently, then adjudicate; run `snapshot_web.py`; find natural genuine contradictions from non-official sources.
