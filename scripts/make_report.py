#!/usr/bin/env python3
"""Generate reports/collection_report.md from reports/collection_summary.json (run validate_dataset.py first)."""
import json
from pathlib import Path
R = Path(__file__).resolve().parents[1] / "reports"
d = json.load(open(R / "collection_summary.json"))
ea, ca, so, nl = d["natural_evidence_audit"], d["natural_contradiction_audit"], d["sources"], d["new_natural_records_proposed_labels"]
def tbl(rows, head):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])
vl = so["verification_level_cited"]
L = []
L.append(f"""# ProofRoute evaluation dataset v0.3: collection report

Generated {d['generated']} by `scripts/make_report.py` from `collection_summary.json`.

## 1. What "verified" means here

No record in this dataset has a human-verified label. **{d['human']['human_verified_ground_truth']} human-verified ground-truth labels exist**; all {d['pending_human_review']} records are `PENDING_HUMAN_REVIEW`. The annotation sheets are blank ({d['human']['filled_human_cells_found']} filled human cells found).

What this report calls *source-verified* is weaker: an AI audit (me, working from the stored passages) checked whether a passage exists and whether it supports a claim. Those results are stored in each record's `audit_v03` block as proposals and are never written into `expected_label`/`expected_classification`.

Passage verification levels:
- **L2, byte-verified**: the passage was re-derived from a pinned SHA-256 dataset snapshot or a corpus copy ({vl['L2_BYTE_VERIFIED']} cited sources).
- **L1, fetch-tool quote**: a web-fetch tool returned the quote for the URL ({vl['L1_FETCH_TOOL_QUOTE']} cited sources). The tool returns a model-written answer about the page, usually from a stored copy, not raw bytes. It can paraphrase, and its page dates sometimes conflicted with page content. L1 is evidence the page exists and says roughly this, not proof of the exact wording.
- **L0, not verified**: inaccessible, not found, or title only ({vl['L0_NOT_VERIFIED']} cited sources).

Raw page bytes could not be captured here (this workspace's network blocks rbi.org.in, worldbank.org, who.int and data.gov.in). `scripts/snapshot_web.py` does the raw capture and `--verify` check on a machine with access. Until it is run, the L1 sources stay L1. The files in `sources/snapshots/` are fetch-tool extracts, not page copies.

## 2. Record counts

{tbl([[k, v['evidence'], v['contradiction']] for k, v in d['by_data_class'].items()] + [['**Total**', d['evidence_records'], d['contradiction_records']]], ['Data class', 'Evidence', 'Contradiction'])}

{d['v02_records_preserved']} records are carried over unchanged from v0.2 (the validator checks this field by field; v0.2 records only gained an `audit_v03` block and an `organization` field on sources). v0.3 added {d['new_records_v03']['evidence']} evidence and {d['new_records_v03']['contradiction']} contradiction records, all `NATURAL_REAL_WORLD`, from RBI, World Bank, WHO, MoSPI, Ministry of Finance, BLS and CDC pages, plus 3 pairs from news articles quoting PIB Fact Check. {d['genuine_by_construction_non_natural_pairs']} pairs outside the natural class are contradictions by construction (derived or altered), not found in the wild.

## 3. Task 1: audit of the 42 v0.2 natural evidence cases

{tbl(sorted(ea['by_audit_result'].items()), ['Audit result', 'Cases'])}

- **Genuinely verified (passage exists and directly supports the claim): {ea['directly_verified']}**, plus 1 supported by arithmetic over the passage.
- Passage status across the 42: {ea['passage_status']['VERIFIED']} VERIFIED, {ea['passage_status']['NOT_VERIFIED']} NOT_VERIFIED.
- Label changes proposed (not applied): {', '.join(ea['label_change_proposed'])}.
- Source flags: {', '.join(ea['with_source_flags'])}.
- {ea['original_document_not_resolved']} of the natural v0.2 cases come from claim corpora. For the 35 Check-COVID cases the corpus gives the paper title and CORD-19 id; I located the DOI/URL for 33 by web search (fetch-tool confirmed, stored in `audit_v03.original_paper`) and 2 (EV-211, EV-234) are not found. The 7 HealthVer cases have no paper identifier in the corpus and stay unresolved.

## 4. Task 2: audit of the 42 v0.2 natural contradiction pairs

{tbl(sorted(ca['by_audit_result'].items()), ['Audit result', 'Pairs'])}

- **Genuine contradictions confirmed: {ca['genuine_confirmed']}.** Of the 15 pairs v0.2 labelled GENUINE, 6 were reclassified to context differences.
- Classification changes proposed (not applied): {', '.join(ca['classification_changes_proposed'])}. Assessment-only change: {', '.join(ca['assessment_only_changes_proposed'])}.
- Proposed assessment: {', '.join(f'{k} {v}' for k, v in sorted(ca['proposed_assessment'].items()))}.
- Audit confidence: {', '.join(f'{k} {v}' for k, v in ca['confidence'].items())}. LOW means the basis for the proposal is thin; treat those as open questions.
- Several CONTEXT_DATE labels have no date in the sources; they are marked CONTEXT_BASIS_WEAK.
- CT-010 was attributed to RBI versus World Bank, but side A is a rating-agency note; the difference is a date. CT-013 was labelled AGREE but depends on a December rate change reported only by a page that is inaccessible.

## 5. Task 3: source diversity

{so['new_in_v03']} registry entries were added from {so['new_documents_in_v03']} distinct documents. Every one stores URL, title, retrieval date, the fetched quote and a snapshot extract. 12 further fetched records were not used and are kept in `sources/v03_unused_candidates.json`.

Cited documents by organization (distinct URLs):

{tbl(list(so['cited_documents_by_organization'].items()), ['Organization', 'Documents'])}

Records that cite each organization (a record can cite two):

{tbl(list(so['records_citing_organization'].items()), ['Organization', 'Records'])}

Heavy skew remains: Check-COVID text and World Bank data mirrors dominate record counts. The new official-source records raise the RBI, WHO and World Bank share but do not balance it.

**Finding about the new pairs:** the {sum(nl['contradiction'].values())} new natural pairs split as: {', '.join(f'{k} {v}' for k, v in nl['contradiction'].items())}. The 23 pairs from RBI, World Bank, WHO and other official pages contain no genuine contradiction; official bodies rarely contradict each other, and apparent conflicts are a different date, definition or method. The 3 proposed-genuine pairs are different in kind: a viral claim versus a PIB Fact Check denial of it, both as reported by the same news article. The claim text is the outlet's report, not the original message, and both sides are L1 fetch-tool quotes. Confidence is MEDIUM. Two more candidates from the same search (a monitoring-rules claim and an e-bicycle video) were left out as weaker.

New natural evidence cases, proposed labels: {', '.join(f'{k} {v}' for k, v in nl['evidence'].items())}.

- **Quality flags:** {', '.join(d['quality_flagged_records'])} are flagged `CLAIM_IS_QUOTE_FRAGMENT`: the statement is a verbatim fragment with no subject (for example a rate change quoted without saying whose). They are kept so IDs stay stable, but reviewers should read them only with the source passage, and scoring may exclude them.

## 6. Inaccessible or unsupported sources

- Cited web sources not verified: {len(so['inaccessible_or_unsupported_cited_web_sources'])} ({', '.join(f'{k} {v}' for k, v in so['inaccessible_or_unsupported_cited_web_sources'].items())}).
- Rechecking the 10 evidence URLs flagged inaccessible in v0.2: {so['inaccessible_evidence_url_recheck']['ACCESSIBLE']} now accessible, {so['inaccessible_evidence_url_recheck']['INACCESSIBLE']} still inaccessible.
- {d['incomplete_records']} records have no usable passage or an unverified one.

## 7. Human annotation

`annotations/v0.2/` and `annotations/v0.3/` each hold a reviewer 1 sheet and a reviewer 2 sheet for evidence and contradiction cases, plus a coordinator-only item key. Human columns are empty and AI labels are not shown to reviewers. The exporter refuses to overwrite a sheet that contains human input. Nothing has been adjudicated and no agreement statistic exists.

## 8. Validation

`scripts/validate_dataset.py`: **{d['validation']['errors']} errors**. `--self-test` injects 27 known defects (tampered passage, deleted v0.2 record, changed v0.2 field, AI label marked human-verified, filled human cell, missing snapshot, and so on) and confirms each is detected. The validator checks internal consistency, not whether labels are correct.

## 9. Limitations

- No human ground truth, and no benchmark or accuracy figure of any kind is reported or implied.
- L1 sources rest on a fetch tool's answer. Raw snapshots are not yet captured.
- The audit is one AI pass. The proposals can be wrong, which is why they are separate from the labels.
- Natural genuine contradictions are few ({ca['genuine_confirmed']} audited from v0.2, plus 3 newly proposed), and none comes from official-versus-official sources.
- Subagents reported some page dates that conflicted with page content; those fields are recorded as shown by the tool.

## 10. History

- v0.1: 300 records. v0.2: +200 records, sources pinned, labels split into classes, two-reviewer sheets (`reports/v0.2/`). v0.3: audit of the 84 natural v0.2 records, +52 natural records, org field, validator extended. Nothing was deleted; `datasets/v0.1/` and `datasets/v0.2/` keep the earlier versions.
""")
(R / "collection_report.md").write_text("\n".join(L))
print("wrote reports/collection_report.md")
