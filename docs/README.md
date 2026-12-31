# Documentation Index

| Order | Document | What it answers |
|---|---|---|
| – | `status/IMPLEMENTATION_STATUS.md` | **What has been done so far** (package 0.6.0 delivery record): WP status, module/test inventory, verification results, decisions D-001…D-020, commit history, gates, limits, next steps |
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
| 7 | `literature/LITERATURE_MATRIX.csv` | Literature and standards matrix (22 entries): metadata/DOI verified, content not clause-audited; supports WP1, does not close G1 |
| 8 | `decision_log/DECISION_LOG.md` | What was decided, why, evidence, date, owner |
| – | `proposal/` and `roadmap/` | Original v1 documents (`.docx` canonical + generated `.md`) for archival reference |

Regenerate the Markdown copies after editing a `.docx`:

```bash
python -m pip install -e ".[dev]"
python tools/docx_to_md.py
```
