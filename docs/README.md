# Documentation Index

| Order | Document | What it answers |
|---|---|---|
| – | `status/IMPLEMENTATION_STATUS.md` | **What has been done so far** (package 0.6.0 delivery record): WP status, module/test inventory, verification results, decisions D-001…D-023, commit history, gates, limits, next steps |
| 1 | `review/PROPOSAL_AND_PLAN_REVIEW.md` | Is the proposal/roadmap sound? What was verified? What must change? |
| 2 | `plan/BEST_RESEARCH_PLAN.md` | What is the adopted plan (v2)? Claims, hypotheses, architecture, timeline, gates, risks |
| 2a | `plan/PREREGISTRATION_DRAFT.md` | Unfrozen pre-registration draft v0.1 (not timestamped or registered): Track P physical / Track S software-only synthetic fallback, hypotheses H1–H6, endpoints and decision rules, threshold procedure, sample-size anchors, freeze block, amendments log and checklist |
| 3 | `plan/HOST_LAB_QUESTIONS.md` | What must be asked/confirmed with FONQP IIT Kharagpur and logged |
| 4 | `protocol/EVIDENCE_PROTOCOL_V0_3.md` | Implemented protocol v0.3 / health policy v0.3 specification (package 0.6.0): telemetry envelope, demonstration RCT/APT, synthetic fault generator, software key-lifecycle registry (rotation/revocation/runtime removal), hash-chained audit log, signed audit/ledger checkpoints, adversarial harness, restart/crash semantics, schema, canonical CBOR, Ed25519, ledger, gate states/reasons, invariant test status, residual risk |
| 4a | `protocol/EVIDENCE_PROTOCOL_V0_2.md` | Historical first-increment specification (superseded by v0.3; kept as record) |
| 4b | `../experiments/reports/ADVERSARIAL_TEST_REPORT.md` | Generated software adversarial report (35 scenarios x 100 trials, synthetic data; not a proof or hardware result) |
| 4c | `review/GATE_G3_EVIDENCE_PACK.md` | Gate G3 evidence pack and bounded software claim register (K-01…K-12), non-claims, residual risks R-G3-01…R-G3-10, verification snapshot and blank sign-off block — assembled for review, G3 not closed |
| 5 | `threat_model/THREAT_MODEL.md` | Adversary, assumptions, threats T1–T13, control/test status |
| 6 | `data_dictionary/DATA_DICTIONARY.md` | Telemetry, health report and evidence schema notes |
| 7 | `literature/LITERATURE_MATRIX.csv` | Literature and standards matrix (22 entries): metadata/DOI verified; content not clause-audited except where notes say otherwise; supports WP1, does not close G1 |
| 7a | `literature/NOTES_NIST_SP800_90B.md` | Clause-level reading note on NIST SP 800-90B (2018) and the 29 May 2025 errata (selected clauses); maps health tests, validation data and estimators to the demonstration-only software policy; not a conformance audit |
| 7b | `literature/NOTES_ETSI_TR_104_171.md` | Clause-level reading note on ETSI TR 104 171 V1.1.1 (2026-03), clauses 1–6 and Annexes A–E; generic monitoring, provenance and EZT guidance and its non-claims; not a compliance or legal audit |
| 7c | `literature/NOVELTY_PRIOR_ART_MEMO_DRAFT.md` | Draft v0.3 novelty/prior-art memo: candidate claims C1–C3 against reviewed guidance and reading notes L03–L07 and L18–L22; not a legal opinion, patent search, novelty determination or clearance; does not close G1 |
| 7d | `literature/NOTES_TEE_RELATED_WORK.md` | Section-level reading note on QEnclave (L05, arXiv v3 preprint), QTEE review (L06, open-access full text) and HSM-QCC public project page (L07, page only, no work packages/publications there); circuit-privacy/TEE context, not an overlap clearance |
| 7e | `literature/NOTES_AUDIT_LOG_PRIOR_ART.md` | Section/clause-level reading note on audit-log prior art (L21 Schneier & Kelsey author-hosted PDF; L22 Crosby & Wallach USENIX PDF; L20 RFC 6962 selected sections) and standard primitives (L19 RFC 8032; L18 RFC 8949); not a patent search, conformance audit or overlap clearance |
| 8 | `decision_log/DECISION_LOG.md` | What was decided, why, evidence, date, owner |
| – | `proposal/` and `roadmap/` | Original v1 documents (`.docx` canonical + generated `.md`) for archival reference |

Regenerate the Markdown copies after editing a `.docx`:

```bash
python -m pip install -e ".[dev]"
python tools/docx_to_md.py
```
