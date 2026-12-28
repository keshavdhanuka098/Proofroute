# ProofRoute evaluation dataset (v0.1, unverified)

150 evidence cases and 150 contradiction cases. **No label is human verified.** Do not report accuracy against this set as ground-truth accuracy until review is done.

## Reproduce
    pip install pandas
    python scripts/collect_sources.py          # downloads pinned snapshots, checks SHA-256 (needs GitHub access)
    python scripts/build_dataset.py            # deterministic rebuild
    python scripts/validate_dataset.py --self-test
    python scripts/export_annotations.py       # will not overwrite sheets containing human labels
    python scripts/collect_sources.py --check-web   # run where the web pages are reachable

`scripts/make_web_sources.py` regenerates `sources/web_sources.json`. Run validation after downloading snapshots, otherwise dataset rows count as unverified.

## Counts (2026-12-27)
| Measure | Value |
|---|---|
| Records | 300 |
| Real sourced (statement wording taken from a public source) | 23: 16 contradiction pairs, 7 evidence claims |
| Derived (wording written or altered by the collector) | 277 |
| of which contradiction cases with a deliberately altered statement | 94 |
| Awaiting human review | 300 |
| Human-verified ground truth | 0 |
| Incomplete (inaccessible evidence, no passage) | 10 |
| Structurally complete candidates | 290 |
| Unique source documents | 33: 8 datasets, 25 web pages |

### By domain
| Domain | Evidence | Contradiction |
|---|---|---|
| Climate | 32 | 55 |
| Demographics | 30 | 60 |
| Economy | 40 | 24 |
| Energy | 22 | 0 |
| Health | 24 | 9 |
| Monetary | 2 | 2 |

### By proposed label
Evidence: 30 each of SUPPORTED, PARTIALLY_SUPPORTED, UNSUPPORTED, CONTRADICTED, UNVERIFIABLE (20 not yet existing, 10 inaccessible).

Contradiction: AGREE 35 (18 equivalent, 17 compatible), Numerical 20, Date/timeline 19, Entity 19, Factual 19, Logical 19, Contextual 19.

## What "derived" means
The values come from real published rows, but the sentences were written from templates. Altered statements are flagged `synthetically_altered`. They were never published by the named source.

## Passage formats
- Datasets: `Row key=value: field=value.` A projection of named CSV columns, checked field by field against the pinned file. It is not a verbatim line.
- Web: an excerpt of at most 14 words, transcribed from a search-tool result, one per source. It is **not** checked against a saved page. All 26 captured pages (25 are used) were unreachable from the sandbox's direct fetch (`reports/web_excerpt_check.json`).

## Limitations that affect evaluation
1. **Table passages versus a prose matcher.** The engine matches English word overlap, so it cannot match most `key=value` passages. A rules-only run (no judge) matched 33/150 evidence labels: 23 UNSUPPORTED and 10 UNVERIFIABLE, and none of SUPPORTED, PARTIALLY_SUPPORTED or CONTRADICTED. This mostly reflects the format. Evaluate evidence with a judge, or add prose sources, before drawing conclusions.
2. A rules-only `compare()` run matched 36/150 contradiction labels (17 numerical, 19 date), and 0 of the 16 real pairs. It can never return AGREE for reworded statements without a judge (it returns MAYBE).
3. Templates make derived cases repetitive and easier than real text. Report real and derived results separately.
4. For not-yet-existing cases the engine is given a passage, so it will tend to say UNSUPPORTED.
5. `UNSUPPORTED` is relative to the cited passage, not to all evidence.
6. Dataset publication dates are unknown (`null`). `version_commit_date` is the repository commit date.
7. World Bank data come from a GitHub mirror, not the World Bank API. Many web sources are secondary news reports (`source_type`). No RBI page was retrieved directly.
8. Check each publisher's licence before redistributing.

## Replaying through the engine
Send `simulate: true` with `fixtures = {source_url: source_passage}`. Omit the fixture for `EVIDENCE_INACCESSIBLE` cases. Several cases share a URL with different passages, so run one case per request. Simulation disables the judge; for judged runs call `verify.check()` directly with your judge.

## Remaining collection tasks
- [ ] Human double-annotation of all 300 records.
- [ ] Verify the web excerpts and archive the pages.
- [ ] Replace secondary reports with RBI, IMF, World Bank and MoSPI originals.
- [ ] Pull World Bank API and WHO GHO data directly.
- [ ] Recheck the 10 inaccessible URLs; they were blocked here and may load elsewhere.
- [ ] Add naturally occurring pairs (target at least 100) and prose evidence passages.
- [ ] Add energy contradiction cases and more health and monetary cases.
- [ ] Hold out a test split by source and country before tuning any algorithm.
