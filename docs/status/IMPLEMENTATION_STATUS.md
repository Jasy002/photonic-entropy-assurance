# Implementation Status & Delivery Record

**Project:** Hardware-Assisted Runtime Assurance and Provenance for Photonic Physical Entropy in Quantum-Computing Workflows
**Recorded:** 31 December 2026 · **Branch:** `main` · **Package:** `0.6.0` · **Wire protocol:** v0.3 (`pea-evidence/0.3`)
**Last software commit recorded here:** `0a54e6c` plus test-only fix `5338d6d` (see section 8 for the full history)
**Nature of this record:** point-in-time software delivery record. It is updated as increments land; the authoritative specifications remain `docs/protocol/EVIDENCE_PROTOCOL_V0_3.md`, `docs/threat_model/THREAT_MODEL.md` and `docs/plan/BEST_RESEARCH_PLAN.md`.

> **Claim boundary (applies to everything below).** All work recorded here is **software-only**, executed on **deterministic synthetic bytes** with **TEST-ONLY Ed25519 keys**, a local single-writer ledger, a local software key registry, a local audit file and (in package 0.6.0) a local software-signed checkpoint file, under the assumption of a trusted host. It is **not** a photonic source, a hardware root of trust, an entropy assessment or certificate, a formal proof, a physical experiment or a malicious-host defence. No gate of the research plan is claimed closed.

---

## 1. At a glance

| Item | State at this record |
|---|---|
| Package version | `0.6.0` (`pyproject.toml`, `src/pea/__init__.py`, `CITATION.cff`) |
| Signed evidence protocol | **v0.3** — schema `pea-evidence/0.3`, canonical CBOR (RFC 8949 §4.2), Ed25519, frozen vector `tests/vectors/evidence_v0_3_vector.json`; unchanged since package `0.3.0` |
| Health policy | **v0.3** — demonstration telemetry envelope, RCT/APT-style byte checks (assumed 8 bits/byte, sliding-window APT), `HealthAssessment` bound into signed evidence, deterministic synthetic/simulated fault generator (E0, E2–E6) |
| Key lifecycle | `pea-keyring/0.1` (`src/pea/keyring.py`): public keys only, statuses `active` / `retired` / `revoked` / `removed`, rotation, terminal revocation and runtime removal, optional atomic JSON persistence |
| Audit log | `pea-audit-chain/0.1` (`src/pea/audit.py`): unkeyed SHA-256 hash-chained JSONL verified on read, before every append and at gate `self_check` / `recover` |
| Audit/ledger checkpoint | `pea-audit-checkpoint/0.1` (`src/pea/checkpoint.py`): Ed25519-signed JSON anchor over audit record count/head hash and optional ledger counter/checksum; optional gate anchor verified at `self_check` / `recover` (`audit_anchor_failure`); operator key loading (`src/pea/keycustody.py`) and `run_audit_checkpoint.py create\|verify` |
| Unit tests | **174** (`python -m unittest discover -s tests`); 4 skipped in a `[dev]`-only Windows environment (3 Qiskit tests without the optional `[qiskit]` extra + 1 POSIX-only file-permission test); 1 skipped in the local Qiskit venv |
| Adversarial evaluation | **35 scenarios x 100 repetitions** (seed `20261231`): **3,500 / 3,500 blocked**, overall one-sided 95% Clopper-Pearson lower bound **0.9991** (`0.9991444426913083`), per-scenario lower bound **0.9705** (`0.97048695039296`), all scenarios passed |
| Demos | `run_demo.py` (legacy MVP) and `run_protocol_demo.py` (protocol v0.3 incl. health faults, key lifecycle, chained audit and signed checkpoint section [11]) both exit 0 |
| Decision register | `D-001` ... `D-023` in `docs/decision_log/DECISION_LOG.md` (D-019 = unfrozen pre-registration draft and Gate G3 evidence pack / claim register; D-020 = WP1 literature matrix expanded to 22 metadata-verified entries; D-021 = WP1 clause-level notes for NIST SP 800-90B + errata and ETSI TR 104 171, plus novelty/prior-art memo draft v0.1, not a clearance; D-022 = WP1 related-work note for QEnclave/QTEE review/HSM-QCC public page and novelty/prior-art memo draft v0.2, not a clearance; D-023 = WP1 audit-log prior-art and primitives note for L18–L22 and novelty/prior-art memo draft v0.3, not a clearance) |
| Hosted CI | Workflow defined (`.github/workflows/ci.yml`, Python 3.11/3.12/3.13 + Qiskit job). Runs up to `5ff8e40` completed `success`. The first hosted run of 0.6.0 (`b66413d`/`33c29bb`) failed in one new POSIX-only test fixture (an invalid-PEM file written with default umask was refused by the `key_file_permissions_too_open` check before reaching the intended parse-error path); the fixture was fixed in `5338d6d` (test-only). Hosted CI on `5338d6d` (run `53012098456`) **passed all four jobs**: `test (3.11)`, `test (3.12)`, `test (3.13)`, `qiskit-consumer`; the final 0.6.0 docs commit `a995a1d` also completed `success` (run `53012275101`) |
| Research-plan gates | G1 open (external) · G2 open (external) · G3 software evidence assembled, review pending · G4–G6 not started |
| Work-package status | WP0 partial · WP1 partial (22-entry metadata-verified literature matrix; clause-level notes for NIST SP 800-90B + errata and ETSI TR 104 171; section-level related-work note for QEnclave/QTEE review and HSM-QCC public page; section/clause-level audit-log prior-art and primitives note for Schneier & Kelsey, Crosby & Wallach, RFC 6962, RFC 8032 and RFC 8949; novelty/prior-art memo draft v0.3 only; FONQP 2026 + supplement read, patent search, HSM-QCC non-public material, terms and host-lab access pending) · WP2 not started (external) · WP3 partial (software demonstration) · WP4 partial (software) · WP5 partial (software) · WP6 not started · WP7 not started (physical; software adversarial subset done) · WP8 not started |

---

## 2. Work packages vs. the adopted plan (v2)

Status vocabulary: **Software done** = listed deliverables exist and are tested in software on synthetic/simulated data; **Partial** = software portion exists, plan exit criterion not met; **Not started**; **External** = blocked on host-lab / literature / IP inputs.

| WP | Plan deliverable | Status | Delivered so far | Still missing / evidence gap |
|---|---|---|---|---|
| **WP0** Repository & pre-registration | Repo, CI, decision log, pre-registration draft | **Partial** | Repository layout, README, licence, `CITATION.cff`, CI workflow, decision log D-001...D-023, 174 tests, 3,500-trial adversarial report; unfrozen pre-registration draft v0.1 (`docs/plan/PREREGISTRATION_DRAFT.md`, D-019); Gate G3 evidence pack and bounded claim register (`docs/review/GATE_G3_EVIDENCE_PACK.md`, D-019) | Hosted CI passed on 0.6.0 code and on later documentation-only commits (see §4 check 11 and the CI record for D-021/D-022/D-023); timestamped OSF/Zenodo pre-registration and G3 reviewer sign-off outstanding |
| **WP1** Prior-art & access lock | Literature matrix (15–25 verified entries), novelty memo, written access/data/IP terms | **Partial (notes and draft only; external inputs pending)** | 22-entry literature matrix (`docs/literature/LITERATURE_MATRIX.csv`, L01–L22, D-020): title/authors/year/venue/DOI metadata verified via OpenAlex and landing-page/DOI resolution on 2026-12-31; clause-level reading notes for NIST SP 800-90B + 29 May 2025 errata (`docs/literature/NOTES_NIST_SP800_90B.md`) and ETSI TR 104 171 V1.1.1 (`docs/literature/NOTES_ETSI_TR_104_171.md`), selected clauses only, not conformance/compliance/legal audits (D-021); section-level related-work note for QEnclave (L05, arXiv v3 preprint), QTEE review (L06, open-access full text) and HSM-QCC (L07, public project page only; no work packages/deliverables/publications on it) (`docs/literature/NOTES_TEE_RELATED_WORK.md`, D-022) — no entropy-source telemetry/health, evidence-record, audit or release-boundary construction found in that public material; section/clause-level prior-art note for audit logging and primitives (`docs/literature/NOTES_AUDIT_LOG_PRIOR_ART.md`, D-023): Schneier & Kelsey (L21) author-hosted PDF read in full, Crosby & Wallach (L22) USENIX PDF at section level, RFC 6962 Certificate Transparency (L20) selected sections, RFC 8032 Ed25519 (L19) and RFC 8949 deterministic CBOR (L18) selected clauses — generic audit-chain, checkpoint, signature and encoding elements are prior art and the repository's local unkeyed chain plus signed checkpoint is weaker (no trusted T, auditor, gossip or public log); novelty/prior-art memo **draft v0.3** (`docs/literature/NOVELTY_PRIOR_ART_MEMO_DRAFT.md`, D-021/D-022/D-023) — C1 open, C2 narrowed/not substantiated, C3 not started; not a patent search, legal opinion, novelty determination or clearance; `docs/plan/HOST_LAB_QUESTIONS.md` | Full-text read of FONQP 2026 + supplement (publisher closed access), L02 and clause-level reads of L08–L17; non-public HSM-QCC work packages/deliverables and host-lab confirmation of overlap; patent search, formal-methods prior-art search for C2 and patent/IP overlap review; host-lab answers and written access/data/IP terms; final reviewed novelty memo (v1.0); matrix entries L01–L02 and L08–L17 are metadata/abstract-level, L18–L22 read only at the sections/clauses recorded, and L21 from an author-hosted PDF; **G1 remains open** |
| **WP2** Source characterisation | Source model, baseline dataset manifest, calibration schema | **Not started (external)** | Data dictionary and data-governance placeholders; synthetic source generator only | Laboratory telemetry route, baseline sessions, source model. If unavailable: explicit synthetic-only fallback per plan |
| **WP3** Health policy | Envelope + RCT/APT checks calibrated on development sessions; held-out validation | **Partial (software demonstration only)** | `telemetry.py`, `envelope.py`, `health_policy.py`, `faults.py`, `stats.py`; health policy v0.3; 42 tests (`test_health_policy` 33, `test_stats` 9); E0/E2–E6 synthetic/simulated fault variants | Envelope limits and RCT/APT parameters are demonstration values; no calibration on FONQP telemetry, no entropy assessment, no held-out evaluation, no reordering/timing anomaly coverage |
| **WP4** Evidence protocol | Schema, canonical encoding + vectors, Ed25519, persistent freshness ledger, policy versioning, key lifecycle, adversarial report, restart semantics | **Partial (software only)** | Protocol v0.3 `EvidenceRecord`, canonical CBOR + strict parser, frozen v0.3 vector, Ed25519 with derived key ids, persistent freshness ledger, `KeyRegistry` (rotation/revocation/runtime removal, persistence), hash-chained audit log, signed audit/ledger checkpoints (local file, operator key loaders, CLI), restart/crash semantics table, 35-scenario adversarial report | Protected key custody (HSM / lab key procedure), signed revocation list, externally protected audit anchoring (checkpoint key off the service host or external timestamping/transparency log), rollback resistance beyond the anchored position, hardware-backed freshness, formal verification |
| **WP5** Release controller & consumer | Fail-closed state machine (BOOT...RECOVER), Qiskit simulator consumer, audit log, end-to-end tests | **Partial (software only)** | `ReleaseGate` state machine with sticky `FAULT`, authorised recovery, token + audit + keyring + ledger (+ optional checkpoint anchor) checks on recovery; hash-chained audit log; `VerifiedWorkflowConsumer` and optional `QiskitWorkflowConsumer` (seeded `StatevectorSampler`); `run_protocol_demo.py` | Hardware/SoC boundary with buffer ownership (TOCTOU / I8), protected key storage, real workflow integration; consumer is stateless (no direct-replay tracking) |
| **WP6** Hardware gate & formal properties | RTL, buffer ownership, assertions, SymbiYosys/SMT checks, synthesis/timing | **Not started** | In software only: explicit state machine, invariants I1–I8 stated and unit/adversarial-tested | All RTL, all formal proofs, FPGA/SoC implementation, hardware-backed rollback/power-loss durability |
| **WP7** Evaluation | Fault matrix E0–E12, ablations, repeated sessions, held-out evaluation | **Not started (physical)** | Software-only adversarial subset: E7–E12 scenarios plus health-policy fault variants E0/E2–E6 in software tests | Physical E2–E5/E10–E11, baseline-vs-software-vs-hardware comparison, ablations, held-out sessions, frozen evaluation dataset |
| **WP8** Dissemination | Manuscript, thesis chapter, reproducibility package, industry note | **Not started** | Repository, README, CITATION, protocol/threat-model/status documentation, generated report | Manuscript, figures, Zenodo release, thesis chapter, claim/evidence audit at G6 |

---

## 3. Implemented software inventory

| Module (`src/pea/`) | Role | Primary tests |
|---|---|---|
| `keys.py` | Ed25519 signing/verification via `cryptography`; domain-separated `key_id`; TEST-ONLY fixtures | `test_protocol`, `test_key_lifecycle`, `test_audit_anchor` |
| `protocol.py` | `EvidenceRecord` v0.3 (18 fields), restricted deterministic CBOR, strict canonical decoding, domain-separated `evidence_id` / signing message, health-report binding | `test_protocol` |
| `keyring.py` | `KeyRegistry` (`pea-keyring/0.1`): `active`/`retired`/`revoked`/`removed`; `register_active`, `register_retired`, `rotate`, `revoke`, `remove`, `authenticate`, `reload`; optional atomic JSON persistence with strict validation and unkeyed SHA-256 checksum | `test_key_lifecycle` |
| `ledger.py` | `FreshnessLedger`: monotonic counter + consumed batch/evidence ids, atomic temp+fsync+replace JSON, unkeyed SHA-256 checksum, strict validation; `integrity_checksum` property exposes the loaded/persisted checksum for checkpoint anchoring | `test_gate`, `test_restart_semantics`, `test_audit_anchor` |
| `audit.py` | Hash-chained JSONL audit log (`pea-audit-chain/0.1`): `log` re-verifies before append, `verify() -> (count, head_hash)`, `read_events()`, duplicate-JSON-key rejection, trailing-newline and partial/blank-line detection | `test_audit_integrity`, `test_gate`, `test_restart_semantics`, `test_audit_anchor` |
| `checkpoint.py` | Signed audit/ledger checkpoint (`pea-audit-checkpoint/0.1`, domain `pea-audit-checkpoint-v0.1\x00`): `sign_checkpoint`, `verify_checkpoint`, atomic `write_checkpoint`, strict `load_checkpoint`, `verify_anchor` / `verify_anchor_file` (audit chain extends anchored count/head; ledger at or beyond anchored counter with matching checksum at that counter); `CheckpointError` with tagged reasons | `test_audit_anchor` |
| `keycustody.py` | Operator key loading for checkpoints: `load_signer_from_env` / `load_signer_from_file` (optional encrypted-PEM password from an environment variable; POSIX private-key permission check; Windows ACLs not inspected), `load_verifier_from_env` / `load_verifier_from_file`; errors never echo key material or passwords | `test_audit_anchor` |
| `gate.py` | `ReleaseGate`: `BOOT -> SELF_CHECK -> WAIT_REQUEST -> CAPTURE_BATCH -> CHECK_HEALTH -> VERIFY_EVIDENCE -> CHECK_FRESHNESS_AND_JOB -> RELEASE / DENY -> WAIT_REQUEST`, sticky `FAULT`, token recovery; allow-lists for policy/config/calibration; registry-backed authentication; live audited `rotate_key`/`revoke_key`/`remove_key`; reload of audit/keyring/ledger on `self_check`/`recover`; optional `audit_anchor_path` + `audit_anchor_verifier` checked at `self_check`/`recover` (failure → `audit_anchor_failure`) | `test_gate`, `test_key_lifecycle`, `test_audit_integrity`, `test_restart_semantics`, `test_audit_anchor` |
| `consumer.py` | `VerifiedWorkflowConsumer` / `MockVerifiedConsumer` (independent re-verification via `Verifier` or shared `KeyRegistry`) and optional `QiskitWorkflowConsumer` (seeded `StatevectorSampler`, `[qiskit]` extra) | `test_consumer` |
| `telemetry.py` | `TelemetryVector` (`pea-telemetry/0.1`) and domain-separated `telemetry_digest` | `test_health_policy` |
| `envelope.py` | Demonstration telemetry envelope (power, temperature, detector bias, ADC clipping, calibration age, clock/pulse status, approved config/calibration ids) | `test_health_policy` |
| `health_policy.py` | Health policy v0.3: batch checks, demonstration RCT/APT-style checks, frozen `HealthAssessment` with ordered reason codes, `health_report_digest` | `test_health_policy` |
| `stats.py` | Exact binomial tails and one-sided Clopper-Pearson bounds (log-space, stdlib only) | `test_stats`, `test_health_policy`, `test_adversarial` |
| `faults.py` | Deterministic **SYNTHETIC/SIMULATED** fault generator for E0 and E2–E6 | `test_health_policy` |
| `adversarial.py` | Repeatable 35-scenario adversarial harness over fresh synthetic batches, temporary ledgers/keyrings/audit files/checkpoints and gates | `test_adversarial` |
| `source.py` | Synthetic byte-batch generator | `test_pipeline`, `test_protocol` |
| `health.py` | Legacy basic format/operational batch checks (MVP) | `test_pipeline` |
| `provenance.py`, `controller.py` | Legacy MVP (HMAC, in-memory replay state); superseded by protocol v0.2/v0.3, kept as baseline | `test_pipeline` (16 tests) |

Repository-level scripts: `run_demo.py` (legacy MVP), `run_protocol_demo.py` (protocol v0.3 end-to-end, incl. health faults, key lifecycle, audit verification and signed checkpoint section [11]), `run_adversarial_suite.py` (generates the Markdown + JSON report), `run_audit_checkpoint.py` (`create`/`verify` operator CLI; keys only from environment or PEM file; JSON summary; exit code 2 on error), `tools/docx_to_md.py` (regenerates Markdown from the `.docx` sources).

---

## 4. Test inventory (174 tests)

| Test file | Tests | Focus |
|---|---:|---|
| `tests/test_pipeline.py` | 16 | Legacy MVP: HMAC provenance, in-memory controller state, fixed review defects |
| `tests/test_protocol.py` | 15 | Keys, canonical CBOR, strict parsing, tamper/signature tests, frozen v0.3 vector byte-for-byte |
| `tests/test_gate.py` | 23 | Lifecycle, policy/config/calibration checks, health binding, freshness, faults, recovery, audit hygiene |
| `tests/test_consumer.py` | 12 | Mock consumer re-verification and optional Qiskit simulator consumer (3 skipped without `[qiskit]`) |
| `tests/test_health_policy.py` | 33 | Telemetry/envelope, RCT/APT demonstration checks, report digest, synthetic fault generator, every E0/E2–E6 variant |
| `tests/test_stats.py` | 9 | Exact binomial tails and Clopper-Pearson intervals against reference values |
| `tests/test_restart_semantics.py` | 8 | Simulated process crash before/after atomic ledger replace, write failure, checksum failure at boot, partial audit line on restart, reset/self-check, replay |
| `tests/test_key_lifecycle.py` | 15 | Registry statuses and terminal/idempotent transitions, persistence/restart, tamper/malformed/duplicate-key load rejection, atomic write failure, reload fail-closed; gate/consumer integration, live reload, retired-only service, fault-state refusal, audit events |
| `tests/test_audit_integrity.py` | 10 | Chain linking and head hash, cross-instance append, edit/delete/reorder/blank/partial/duplicate-key/missing-newline detection, reserved fields, documented tail-truncation limit, boot/runtime tamper, post-commit audit failure and repair |
| `tests/test_audit_anchor.py` | 26 | Signed checkpoints: round-trip/determinism, argument and malformed-document rejection, atomic write failure, audit rollback/divergence, ledger counter/checksum binding, gate anchoring at `self_check`/`recover` (fault, refusal, restore, recover), key loading from env/PEM incl. encrypted keys and secret-free errors, POSIX permission refusal (1 test skipped on Windows), `run_audit_checkpoint.py` CLI incl. subprocess run |
| `tests/test_adversarial.py` | 7 | 35-scenario harness coverage, declared reason codes, determinism, accounting of failing/raising trials, argument validation |
| **Total** | **174** | 3 Qiskit tests skipped without `[qiskit]`; 1 POSIX-only permission test skipped on Windows |

Frozen vector: `tests/vectors/evidence_v0_3_vector.json` (deterministic TEST-ONLY key, `SyntheticSource(seed=12345)`, 2048-byte batch, `job-vector-001`, counter 7). Unchanged in 0.6.0.

---

## 5. Verification record

All checks below were run from `C:\TEE\photonic-entropy-assurance` on 31 December 2026 against the code recorded in commit `0a54e6c` plus the test-only fix `5338d6d` (before the commit that updates this status document). Check 11 is the hosted result observed through the GitHub API after `5338d6d`, `a995a1d` and `01292fb` were pushed. Check 12 covers the documentation-only D-019 increment, check 13 the WP1 literature-matrix update (D-020), check 14 the WP1 clause-level notes and novelty memo draft (D-021) and check 15 the WP1 related-work reads and novelty memo draft v0.2 (D-022, run 1 January 2027) and check 16 the WP1 audit-log prior-art and primitives reads plus novelty memo draft v0.3 (D-023, run 1 January 2027); none changes code (package remains `0.6.0`).

| # | Check | Command / artefact | Result |
|---|---|---|---|
| 1 | Full test suite (local venv, Python 3.15.2, Qiskit installed) | `python -m unittest discover -s tests` | **174 tests OK**, 1 skipped (POSIX-only), exit 0 |
| 2 | Clean temporary venv, `[dev]` only (no Qiskit), editable install | `pip install -e .[dev]` then `python -m unittest discover -s tests` | **174 tests OK, 4 skipped** (3 Qiskit + 1 POSIX-only on Windows), exit 0; `pea.__version__ == 0.6.0` |
| 3 | Legacy MVP demo | `python run_demo.py` | exit 0 (local venv and clean venv) |
| 4 | Protocol v0.3 demo | `python run_protocol_demo.py` | exit 0 (local venv and clean venv); printed 29 chained audit events verified, key events `['key_rotated', 'key_revoked', 'key_removed', 'key_rotated']`, signed checkpoint section [11] (anchor over 29 audit events / ledger counter 5; rollback of 3 audit records → gate `FAULT` `audit_anchor_failure` detail `audit_rollback_detected`; restore → `recover` succeeds) |
| 5 | Adversarial report, packaged run | `python run_adversarial_suite.py --repetitions 100 --seed 20261231 --json experiments/reports/adversarial_suite_seed20261231.json --markdown experiments/reports/ADVERSARIAL_TEST_REPORT.md` | **35 scenarios, 3,500 trials, 3,500 blocked**, overall 95% LB **0.9991** (0.9991444426913083), per-scenario LB **0.9705** (0.97048695039296), all passed; report records package `0.6.0`, Python 3.15.2 |
| 6 | Adversarial smoke check (clean venv, CI-equivalent, 10 repetitions) | `python run_adversarial_suite.py --repetitions 10 --seed 20261231` | **350 / 350 blocked**, overall 95% LB 0.9915, all passed, exit 0 |
| 7 | Checkpoint CLI | `python run_audit_checkpoint.py create --help` / `verify --help`; CLI exercised by `tests/test_audit_anchor.py` (subprocess round-trip, tamper/wrong-key/missing-file exit 2, no key material printed) | exit 0 / tests pass |
| 8 | Byte-code compilation | `python -m compileall -q src run_demo.py run_protocol_demo.py run_adversarial_suite.py run_audit_checkpoint.py` | exit 0 |
| 9 | Whitespace / conflict check | `git diff --check` | clean |
| 10 | Remote state | GitHub API `commits/main`, raw files with `?ref=<sha>` | commit `0a54e6c` on `main`; raw README/status showed package `0.6.0`, `35 scenarios`; working tree clean and synced |
| 11 | Hosted CI | GitHub API `actions/runs`, `runs/<id>/jobs` | Runs for `12f894c`, `964cfe7`, `81c91e2`, `49f5999`, `cd4422a`, `5ff8e40` completed `success`. Runs for `b66413d`/`33c29bb` (pre-fix status commits) failed in one new test (`test_file_loaders_roundtrip_and_errors`: POSIX file-mode check on the invalid-PEM fixture, 1 failure of 174); `0a54e6c` has no run listed. Fix `5338d6d` (test-only `os.chmod` of the fixture): run `53012098456` completed `success`, all four jobs (`test (3.11)`, `test (3.12)`, `test (3.13)`, `qiskit-consumer`) `success`; docs commit `a995a1d`: run `53012275101` completed `success`; docs commit `01292fb`: run `53014492076` completed `success`, all four jobs; matrix commit `f9de4b4`: run `53016215360` completed `success`, all four jobs; notes/memo commit `541a0fb`: run `53017810763` completed `success`, all four jobs; related-work/memo v0.2 commit `2d22743`: run `53020650261` completed `success`, all four jobs; audit-log prior-art/memo v0.3 commit `79269cb`: run `53022508481` completed `success`, all four jobs. Steps 1–6 reproduce the workflow steps locally |
| 12 | Documentation-only D-019 increment | `unittest discover` (unchanged code), Markdown table and relative-link check across `README.md`, `docs/` and `experiments/` (20 files), `git diff --check` | 174 tests OK, 1 skipped (POSIX-only); 0 table mismatches after escaping table-cell pipes in `DECISION_LOG.md` D-010/D-017; no broken relative Markdown links in the new/edited documents; no code, test, protocol, schema, vector or report files changed |
| 13 | WP1 literature matrix metadata check (D-020) | CSV parse (`docs/literature/LITERATURE_MATRIX.csv`); OpenAlex metadata + DOI/landing-page HTTP checks (2026-12-31); `git diff --check`; Markdown table check | 22 rows x 11 columns, unique IDs L01–L22; 13 new entries (L10–L22) had metadata confirmed through OpenAlex and DOI/landing-page resolution; notes mark content unread or not clause-audited; no code, tests, protocol or experiment files changed |
| 14 | WP1 clause-level notes and novelty memo draft (D-021) | `pdftotext -layout` extraction of NIST SP 800-90B, the NIST errata and ETSI TR 104 171; clause reading; `unittest discover`; Markdown table check (23 files); relative-link check for the changed/new Markdown files; CSV parse; `git diff --check` | 174 tests OK, 1 skipped (POSIX-only); 3 new literature documents (two selected-clause notes, one memo draft v0.1); 22 CSV rows x 11 columns, L03/L04 notes updated; 0 Markdown table mismatches; 0 broken relative links; no code, tests, protocol, schema, vector or experiment files changed; hosted CI result recorded in the D-021 completion note below |
| 15 | WP1 related-work reads and novelty memo draft v0.2 (D-022) | `pdftotext -layout` extraction of QEnclave arXiv:2109.02952v3 and the Frontiers QTEE open-access PDF; HTML text extraction of the HSM-QCC project page; keyword scans (recorded as indicative, not proof); `unittest discover`; Markdown table check (24 files); relative-link check for the changed/new Markdown files; CSV parse; `git diff --check` | 174 tests OK, 1 skipped (POSIX-only); 1 new literature document (`NOTES_TEE_RELATED_WORK.md`) and memo draft v0.2; 22 CSV rows x 11 columns, L05–L07 notes updated; 0 Markdown table mismatches; 0 broken relative links; no code, tests, protocol, schema, vector or experiment files changed; hosted CI result recorded in the D-022 completion note below |
| 16 | WP1 audit-log prior-art and primitives reads, novelty memo draft v0.3 (D-023) | `pdftotext -layout` extraction of Crosby & Wallach (USENIX PDF) and Schneier & Kelsey (author-hosted PDF); RFC Editor texts of RFC 6962, RFC 8032 and RFC 8949; `pdfinfo`, file SHA-256; `unittest discover`; Markdown table check (25 files); relative-link check for the changed/new Markdown files; CSV parse; `git diff --check` | 174 tests OK, 1 skipped (POSIX-only); 1 new literature document (`NOTES_AUDIT_LOG_PRIOR_ART.md`) and memo draft v0.3; 22 CSV rows x 11 columns, L18–L22 notes updated; 0 Markdown table mismatches; 0 broken relative links; no code, tests, protocol, schema, vector or experiment files changed; hosted CI run `53022508481` recorded in the D-023 completion note below |

**D-021 completion note (1 January 2027):** documentation/research commit **`541a0fb`** (documentation/research only; no code change; package `0.6.0`, wire protocol `v0.3`); hosted CI run **`53017810763`** completed **`success`**, all four jobs (`test (3.11)`, `test (3.12)`, `test (3.13)`, `qiskit-consumer`). The clause-level notes are selected-clause reading notes, not conformance/compliance/legal audits; the novelty/prior-art memo is draft v0.1, not a patent search, novelty determination or clearance; WP1 remains partial and **Gate G1 remains open**.

**D-022 completion note (1 January 2027):** documentation/research commit **`2d22743`** (documentation/research only; no code change; package `0.6.0`, wire protocol `v0.3`); hosted CI run **`53020650261`** completed **`success`**, all four jobs (`test (3.11)`, `test (3.12)`, `test (3.13)`, `qiskit-consumer`). The related-work note is a section-level reading note (L05 from the arXiv v3 preprint, L06 open-access full text, L07 public project page only), not a legal, patent, freedom-to-operate or overlap clearance; the novelty/prior-art memo is **draft v0.2**, not a novelty determination; WP1 remains partial and **Gate G1 remains open**.

**D-023 completion note (1 January 2027):** documentation/research commit **`79269cb`** (documentation/research only; no code change; package `0.6.0`, wire protocol `v0.3`); hosted CI run **`53022508481`** completed **`success`**, all four jobs (`test (3.11)`, `test (3.12)`, `test (3.13)`, `qiskit-consumer`). The audit-log prior-art note is a section/clause-level reading note (L21 from the author-hosted PDF, not the ACM typeset version; L22, L20, L19 and L18 at the selected sections/clauses listed), not a legal, patent, freedom-to-operate, conformance or overlap clearance; the novelty/prior-art memo is **draft v0.3**, not a novelty determination; WP1 remains partial and **Gate G1 remains open**.

Documentation consistency checks performed during the increment: stale counts (`33 scenarios`, `3,300`, `148 tests`, `0.999092...`, `330 / 330`) and stale package labels (`0.5.0`) were searched and updated in current-facing documents (historical DECISION_LOG entries D-016/D-017/D-018 and the v0.2 protocol spec are intentionally retained as history; `package 0.5.0` mentions that describe when a feature was introduced are intentional); historical test counts for 0.4.0/0.5.0 are retained as history.

---

## 6. Adversarial evidence (software only)

- **Source:** `src/pea/adversarial.py`; **runner:** `run_adversarial_suite.py`; **reports:** `experiments/reports/ADVERSARIAL_TEST_REPORT.md` (human-readable) and `experiments/reports/adversarial_suite_seed20261231.json` (machine-readable).
- **Design:** every trial uses a fresh synthetic batch, a fresh temporary ledger, audit file (and a signed checkpoint where relevant), gate (and key registry where relevant) and TEST-ONLY keys. A trial counts as blocked only when the attack is denied without an exception **and** the scenario's stated invariant holds (for example, no freshness state consumed on a policy denial, and the untouched valid bundle is still accepted; for checkpoint scenarios, recovery is refused until the original files are restored and a fresh higher-counter bundle is then accepted).
- **Packaged result:** seed `20261231`, 100 repetitions per scenario, 35 scenarios, 3,500/3,500 blocked, overall one-sided 95% Clopper-Pearson lower bound 0.9991, per-scenario lower bound 0.9705.
- **New in 0.6.0:** `E11_audit_checkpoint_blocks_audit_tail_tampering` (variants: audit tail truncated to at least 2 records below the anchor → `audit_rollback_detected`; truncated by 1 record → `audit_anchor_mismatch` because `self_check_started` is appended before the anchor check; rewritten chain at anchored length with a different head → `audit_anchor_mismatch`) and `E11_audit_checkpoint_blocks_ledger_rollback_and_forgery` (variants: ledger rolled back to an earlier counter → `ledger_rollback_detected`; valid alternate ledger at the anchored counter → `ledger_anchor_mismatch`; forged checkpoint signature → `checkpoint_signature_invalid`). Both tagged `E11`/`E12`, primary reason `audit_anchor_failure`, 100/100 blocked each.
- **Not included in these 3,500 trials:** audit-chain edit/insert/delete/reorder/blank/partial/duplicate-key/newline tampering (covered by `tests/test_audit_integrity.py`), keyring malformed/tamper load rejection (covered by `tests/test_key_lifecycle.py`), partial audit line after simulated crash (covered by `tests/test_restart_semantics.py`), checkpoint document tampering/malformed checks, operator key loading and the CLI (covered by the 26 tests in `tests/test_audit_anchor.py`), and rollback to exactly the anchored state or an attacker holding the checkpoint key (documented limits, not claimed as detected).

### 6.1 Scenario groups (all 100/100 blocked, per-scenario LB 0.9705)

| Experiment tags | Scenarios | Scenario IDs |
|---|---:|---|
| E7 | 4 | `E7_replay_same_gate`, `E7_replay_after_gate_restart`, `E7_reused_counter_new_batch`, `E7_stale_lower_counter` |
| E7, E1 | 1 | `E7_replay_after_reset_and_self_check` |
| E7, E11 | 1 | `E7_replay_after_fault_recovery` |
| E8 | 2 | `E8_modified_payload_byte`, `E8_truncated_payload` |
| E8, E10 | 1 | `E8_substituted_health_report` |
| E8, E12 | 4 | `E8_modified_evidence_field`, `E8_tampered_signature`, `E8_untrusted_signing_key`, `E8_consumer_rejects_tampered_release` |
| E9 | 3 | `E9_valid_batch_wrong_expected_job`, `E9_batch_job_field_mismatch`, `E9_consumer_rejects_wrong_job` |
| E10 | 2 | `E10_health_policy_id_spoof`, `E10_evidence_health_policy_downgrade` |
| E10, E8 | 1 | `E10_signed_failed_health_report` |
| E11, E12 | 3 | `E11_tampered_audit_faults_gate` (new in 0.5.0), `E11_audit_checkpoint_blocks_audit_tail_tampering` (new in 0.6.0), `E11_audit_checkpoint_blocks_ledger_rollback_and_forgery` (new in 0.6.0) |
| E12 | 10 | `E12_malformed_signature_inputs`, `E12_malformed_evidence_inputs`, `E12_malformed_health_report_inputs`, `E12_malformed_batch_inputs`, `E12_revoked_active_key_denied`, `E12_removed_key_unavailable`, `E12_retired_key_still_verifies_after_rotation`, `E12_revoked_retired_key_denied`, `E12_consumer_rejects_revoked_key`, `E12_consumer_rejects_non_release_objects` (five key-lifecycle scenarios new in 0.5.0) |
| E12, E6 | 3 | `E12_unapproved_configuration_evidence`, `E12_unapproved_calibration_evidence`, `E12_policy_version_mismatch` |
| **Total** | **35** | |

Observed reason codes per scenario and the full scope/limitations text are in `experiments/reports/ADVERSARIAL_TEST_REPORT.md`; the cycled malformed-input variants are defined in `src/pea/adversarial.py`.

---

## 7. Decision register summary (full text in `docs/decision_log/DECISION_LOG.md`)

| ID | One-line record |
|---|---|
| D-001 | Adopt the v1 proposal/roadmap as scholarly foundation and plan v2 (`BEST_RESEARCH_PLAN.md`) as execution plan of record |
| D-002 | Repository layout per roadmap; `pea` package in `src/`, stdlib-only MVP, CI, 16 tests |
| D-003 | Fix four review-found MVP defects (literal `\n` printing, malformed-signature crash, confounded tamper demo, unchecked `policy_version`) |
| D-004 | Keep HMAC-SHA-256 only as labelled MVP demo mechanism; target Ed25519 over canonical encoding for v0.2 |
| D-005 | Declare in-memory replay state, demo health thresholds and missing TOCTOU protection as limitations, not solved properties |
| D-006 | Create GitHub repository private until IP/patent and host-lab overlap clearance (visibility later superseded by D-013) |
| D-007 | Protocol v0.2 uses deterministic CBOR (RFC 8949 §4.2) with restricted profile and frozen test vector |
| D-008 | Ed25519 via `cryptography` over domain-separated message; key id derived from public key; key custody remains demo-only |
| D-009 | Freshness as single-writer JSON ledger with atomic temp+fsync+replace, strict validation and unkeyed SHA-256 checksum |
| D-010 | Release gate as explicit fail-closed state machine with sticky `FAULT`, token-authorised recovery, reason-coded decisions and JSONL audit log |
| D-011 | Optional Qiskit `StatevectorSampler` consumer (`[qiskit]`), seeded from verified payload digest, kept out of core dependencies |
| D-012 | Label software milestone partial WP4/WP5 (package `0.2.0`); no hardware root of trust, TOCTOU protection or formal proof |
| D-013 | Change repository from private to public at author's direction; supersedes only the visibility status of D-006; pre-publication secret scan clean |
| D-014 | Health policy v0.3: telemetry envelope, demonstration RCT/APT checks (assumed 8 bits/byte, `alpha = 2^-20`), frozen `HealthAssessment`, synthetic/simulated fault generator E0/E2–E6, exact binomial helpers |
| D-015 | Signed protocol v0.3 and package `0.3.0`: `pea-evidence/0.3`, new domain strings binding full health report, v0.3 frozen vector replaces v0.2 vector |
| D-016 | Package `0.4.0` (wire v0.3): repeatable adversarial harness (27 scenarios, 2,700/2,700 blocked, LB 0.9989) and explicit restart/reset/simulated-crash semantics with tests |
| D-017 | Package `0.5.0` (wire v0.3): `KeyRegistry` key lifecycle (rotation/revocation/runtime removal, optional persistence), shared gate/consumer enforcement, hash-chained audit log (`pea-audit-chain/0.1`) verified at startup/recovery; adversarial harness extended to 33 scenarios (3,300/3,300 blocked, LB 0.9991) |
| D-018 | Package `0.6.0` (wire v0.3): `src/pea/checkpoint.py` (`pea-audit-checkpoint/0.1`) signed audit/ledger checkpoints; optional gate anchor (`audit_anchor_path`/`audit_anchor_verifier`, `audit_anchor_failure`); `src/pea/keycustody.py` env/PEM key loading; `run_audit_checkpoint.py create\|verify`; ledger `integrity_checksum`; harness extended to 35 scenarios (3,500/3,500 blocked, LB 0.9991, per-scenario 0.9705) |
| D-019 | Documentation-only increment (package stays `0.6.0`, wire v0.3): unfrozen pre-registration draft v0.1 (`docs/plan/PREREGISTRATION_DRAFT.md`) and Gate G3 evidence pack with bounded software claim register K-01…K-12, non-claims, residual risks R-G3-01…R-G3-10 and blank sign-off block (`docs/review/GATE_G3_EVIDENCE_PACK.md`); G3 assembled for review, **not closed** |
| D-020 | WP1 literature matrix expanded from 9 to 22 entries (L10–L22 added: 3 QRNG reviews, 2 certified-randomness references, 6 standards, 2 secure/tamper-evident audit-log references); metadata verified via OpenAlex + DOI/landing-page resolution on 2026-12-31; content not deep-read or clause-audited; WP1 partial, **G1 remains open** |
| D-021 | WP1 clause-level reading notes for NIST SP 800-90B + 29 May 2025 errata (`NOTES_NIST_SP800_90B.md`) and ETSI TR 104 171 V1.1.1 (`NOTES_ETSI_TR_104_171.md`) — selected clauses, not conformance/compliance/legal audits; novelty/prior-art memo **draft v0.1** (`NOVELTY_PRIOR_ART_MEMO_DRAFT.md`) assessing C1–C3, not a patent search, novelty determination or clearance; WP1 partial, **G1 remains open** |
| D-022 | WP1 related-work note (`NOTES_TEE_RELATED_WORK.md`): QEnclave L05 (arXiv v3 preprint) and QTEE review L06 (open-access full text) read, HSM-QCC L07 public project page read in full (no work packages/deliverables/publications there); no entropy-source telemetry/health, evidence-record, audit or release-boundary construction found in the public material; novelty/prior-art memo **draft v0.2**; not a legal/patent/overlap clearance; WP1 partial, **G1 remains open** |
| D-023 | WP1 audit-log prior-art and primitives note (`NOTES_AUDIT_LOG_PRIOR_ART.md`): Schneier & Kelsey L21 (author-hosted PDF) read in full, Crosby & Wallach L22 (USENIX PDF) at section level, RFC 6962 L20 selected sections, RFC 8032 L19 and RFC 8949 L18 selected clauses; generic audit-log/checkpoint/signature/encoding elements are prior art and the local unkeyed chain plus signed checkpoint is weaker than L20–L22 (no trusted T, auditor, gossip or public log); no entropy/evidence-release-boundary or machine-checked-invariant content found; novelty/prior-art memo **draft v0.3**; not a legal/patent/conformance/overlap clearance; WP1 partial, **G1 remains open** |

---

## 8. Commit and version history

| Commit | Package | Protocol | Summary |
|---|---|---|---|
| `8274600` | `0.1.0` | — | Initial structured research repository: verified proposal/roadmap, independent review, plan v2, assurance MVP (HMAC, in-memory state, 16 tests) |
| `12f894c` | `0.2.0` | v0.2 | Evidence protocol v0.2 software prototype: Ed25519, canonical CBOR, persistent freshness ledger, release gate, verified Qiskit consumer |
| `964cfe7` | `0.2.0` | v0.2 | Repository made public per author direction; D-013 and visibility notes recorded |
| `81c91e2` | `0.3.0` | v0.3 | Health policy v0.3 (demonstration envelope, RCT/APT-style checks, synthetic fault generator) and evidence protocol v0.3 |
| `49f5999` | `0.4.0` | v0.3 | Repeatable adversarial harness and report (27 scenarios x 100), restart/crash-boundary semantics and tests (122 tests) |
| `cd4422a` | `0.5.0` | v0.3 | Software key-lifecycle registry (rotation/revocation/runtime removal), hash-chained audit log, 33-scenario report (3,300/3,300 blocked, LB 0.9991), 148 tests; D-017 |
| `5ff8e40` | `0.5.0` | v0.3 | Adds the 0.5.0 status/delivery record and its links from README and docs index (documentation only, no code change) |
| `0a54e6c` | `0.6.0` | v0.3 | Signed audit/ledger checkpoints (`src/pea/checkpoint.py`), operator key loading (`src/pea/keycustody.py`), `run_audit_checkpoint.py` CLI, optional gate anchor (`audit_anchor_failure`), ledger `integrity_checksum`, 35-scenario report (3,500/3,500 blocked, LB 0.9991), 174 tests; D-018 |
| `b66413d`, `33c29bb` | `0.6.0` | v0.3 | Status/delivery record for package 0.6.0 and hosted-CI status note (documentation only, no code change); hosted runs of these commits failed in the POSIX-only test fixture fixed next |
| `5338d6d` | `0.6.0` | v0.3 | Test-only fix: set owner-only mode (0600) on the invalid-PEM fixture in `tests/test_audit_anchor.py` so POSIX runs reach the intended parse-error path; hosted CI run `53012098456` passed all four jobs |
| `a995a1d` | `0.6.0` | v0.3 | Final update of this status/delivery record for package 0.6.0, including the hosted-CI result (documentation only, no code change; hosted CI run `53012275101` success) |
| `01292fb` | `0.6.0` | v0.3 | Adds unfrozen pre-registration draft v0.1 (`docs/plan/PREREGISTRATION_DRAFT.md`), Gate G3 evidence pack / claim register (`docs/review/GATE_G3_EVIDENCE_PACK.md`), D-019 and cross-references (documentation only, no code change; hosted CI run `53014492076` success) |
| `f9de4b4` | `0.6.0` | v0.3 | WP1 literature matrix expanded to 22 metadata-verified entries L01–L22, D-020 and cross-references (documentation/research only, no code change) |
| `541a0fb` | `0.6.0` | v0.3 | WP1 clause-level reading notes for NIST SP 800-90B + errata and ETSI TR 104 171, L03/L04 matrix notes, novelty/prior-art memo draft v0.1, D-021 and cross-references (documentation/research only, no code change; hosted CI run `53017810763` success, all four jobs) |
| `9d7e367` | `0.6.0` | v0.3 | D-021 verification and hosted CI record (documentation only) |
| `2d22743` | `0.6.0` | v0.3 | WP1 related-work note for QEnclave/QTEE review/HSM-QCC public page, L05–L07 matrix notes, novelty/prior-art memo draft v0.2, D-022 and cross-references (documentation/research only, no code change; hosted CI run `53020650261` success, all four jobs) |
| `79269cb` | `0.6.0` | v0.3 | WP1 audit-log prior-art and primitives note (`NOTES_AUDIT_LOG_PRIOR_ART.md`) for L18–L22, L18–L22 matrix notes, novelty/prior-art memo draft v0.3, D-023 and cross-references (documentation/research only, no code change; hosted CI run `53022508481` success, all four jobs) |

Earlier commit `12f894c` also includes the plan v2 implementation-status note. Historical specifications are kept: `docs/protocol/EVIDENCE_PROTOCOL_V0_2.md` (superseded) and the v0.2 vector was intentionally replaced when v0.3 domains were introduced.

---

## 9. Research-plan gates

| Gate | Criterion (plan v2) | Current state | Needed to close |
|---|---|---|---|
| **G1** (end M2) | Specific non-duplicative claim + documented access terms | **Open** — clause-level notes for two public documents, related-work reads of L05–L07, audit-log prior-art/primitive reads of L18–L22 and a novelty memo draft v0.3 exist, but no prior-art/patent/host-lab clearance yet | Full-text read of FONQP 2026 + supplement and non-public HSM-QCC material, patent search (and a formal-methods prior-art search for C2), FONQP/IIT Kharagpur answers, written access/data/IP terms |
| **G2** (end M3) | Telemetry route and baseline data exist, or synthetic-only scope explicitly approved | **Open** — synthetic fallback in use | Host-lab telemetry route + baseline sessions, or explicit documented decision to run the synthetic-only track |
| **G3** (end M5) | All tested replay/substitution/cross-job attacks denied; restart semantics defined | **Software evidence assembled for review; not closed** | Reviewer sign-off on `docs/review/GATE_G3_EVIDENCE_PACK.md` (claim register K-01…K-12, non-claims, residual risk register R-G3-01…R-G3-10, sign-off block), protocol v0.3 spec §5–§9, threat model T1–T13, `experiments/reports/ADVERSARIAL_TEST_REPORT.md` and this record; decision to accept residual risks or require changes (e.g. externally protected audit anchoring, hardware claims deferred) recorded in the decision log |
| **G4** (end M8) | Invariants I1–I8 checked for stated scope; no alternate path in tested architecture | **Not started** | RTL release gate, formal/SMT checks, buffer ownership (I8), hardware feasibility decision |
| **G5** (end M9) | Dataset + analysis plan frozen before final analysis | **Not started** | Held-out evaluation dataset manifest (or documented software-only scope), frozen analysis plan |
| **G6** (end M11) | Claim/evidence audit passes; all claims traceable to artefacts | **Not started** | Manuscript, figures, reproducibility package, claim/evidence audit |

---

## 10. What this record does NOT establish

- **No physical or hardware result.** No photonic source (FONQP), optical/electronic fault injection, FPGA/SoC, RTL, timing/latency measurement or power-loss test has been performed.
- **No entropy or randomness claim.** All payloads are deterministic synthetic bytes; telemetry is synthetic/simulated; RCT/APT-style checks are demonstration parameters under an assumed 8 bits/byte and are not NIST SP 800-90B validation or a min-entropy estimate; Qiskit counts come from a seeded simulator.
- **No formal proof.** Invariants I1–I8 are tested in software only (with explicitly identified gaps, e.g. I4/I8 hardware boundary); no SMT/SymbiYosys proof exists.
- **No malicious-host or full rollback resistance.** Ledger, keyring checksums and the audit hash chain are **unkeyed**; a writer with file access can rewrite state and recompute them. A configured signed checkpoint (`pea-audit-checkpoint/0.1`) lets the gate detect audit tail truncation/rewriting and ledger rollback **relative to the anchored position**, but the checkpoint key and anchor file are software-only and local: an attacker who can rewrite the checkpoint together with the audit/ledger files, or who holds the checkpoint signing key, is not detected; rollback to exactly the anchored state is indistinguishable from that state; and the anchor binds a point in time, not later records. There is no external timestamping, transparency log, HSM/secure-element key custody or hardware anti-rollback. Audit log is single-writer, flushed per record but not fsync'd, and completeness is not provable (a crash after ledger commit can omit the `"released"` record).
- **No protected key custody or revocation infrastructure.** Private keys remain in TEST-ONLY process memory (or operator-supplied env/PEM files for the checkpoint key without HSM protection); no HSM/secure element, PKI, signed revocation list, hardware-backed revocation or post-quantum signatures. Runtime key changes are visible only to gate/consumer instances sharing the registry object, or after reload at gate `self_check`/`recover`/restart.
- **No guaranteed sudden-power-loss durability or cross-file atomicity.** Temporary files are fsync'd before `os.replace` but the parent directory is not fsync'd, and ledger/keyring/audit/checkpoint are separate files with no atomic multi-file transaction.
- **Consumer is stateless.** Replay resistance applies to gate-mediated delivery, not to direct re-submission of a captured `ApprovedRelease` object.
- **No novelty claim.** Novelty remains conditional on G1 prior-art, patent and host-lab overlap clearance; public visibility (D-013) is not a novelty or IP clearance.
- **Hosted CI scope.** Hosted CI passed on `5338d6d` across `test (3.11)`, `test (3.12)`, `test (3.13)` and `qiskit-consumer` (Linux, Ubuntu runner). It runs the unit tests only; it does not run the demos, the 3,500-trial adversarial report, the POSIX-only permission test on Windows, or the checkpoint CLI as a subprocess on every Python version (those are covered by local checks 1–8). The first hosted 0.6.0 run failed because a new test fixture relied on the Windows permission-check skip; that test-only bug was fixed in `5338d6d` and no library code changed.

---

## 11. Open items and next steps (in recommended order)

1. **Review Gate G3 software package using `docs/review/GATE_G3_EVIDENCE_PACK.md`** (claim register K-01…K-12 with mandatory limits, non-claims, residual risks R-G3-01…R-G3-10, sign-off block) together with the protocol v0.3 spec §5–§9, threat model T1–T13, 35-scenario report, restart semantics and this record: decide whether residual risks are acceptable for a software-only milestone or require changes before G4, and record the outcome in the decision log. G3 remains open until a reviewer signs off.
2. **Keep hosted CI green on later increments:** 0.6.0 is confirmed on hosted CI at `5338d6d` (all four jobs) and `a995a1d` (success); remember that Linux CI executes the POSIX branches that Windows skips (the file-permission check and the skipped permission test), so any new file-mode fixtures need explicit `chmod` on POSIX.
3. **WP1 external inputs (priority blocker):** the matrix has 22 metadata-verified entries (D-020); clause-level reading notes exist for NIST SP 800-90B + errata and ETSI TR 104 171 (D-021; selected clauses, not conformance/compliance/legal audits); section-level related-work notes exist for QEnclave (arXiv v3 preprint) and the QTEE review, and the HSM-QCC public page was read in full (D-022; public page only, no work packages/deliverables there); audit-log prior-art and primitives reads exist for L21 (author-hosted PDF read in full), L22 (USENIX PDF at section level), L20 (selected sections), L19 and L18 (selected clauses) (D-023; not a conformance audit, and L21 is not the ACM typeset version); the novelty/prior-art memo is **draft v0.3 only** (not a patent search or clearance; C1 open, C2 narrowed/not currently substantiated, C3 not started). Remaining WP1 work: full-text read of FONQP 2026 + supplement (publisher closed access), L02 and clause-level reads of L08–L17; obtain non-public HSM-QCC work-package/deliverable information where possible and confirm with the host lab; patent search and formal-methods prior-art search and IP-overlap review; send/log `HOST_LAB_QUESTIONS.md`; agree written access/data/IP terms; finalize the novelty memo (v1.0) with reviewer/G1 sign-off; record decisions (D-024+) as answers arrive. **G1 remains open.**
4. **WP2/WP3 decision:** if host-lab access and telemetry are confirmed, collect baseline sessions and calibrate envelope/RCT/APT thresholds on development sessions (bump `health_policy_id`/`policy_id` on any policy change), then freeze held-out protocol. If not confirmed by the Month-2 gate, record the explicit synthetic-only scope decision and label C1 as framework only.
5. **Freeze the pre-registration** on OSF/Zenodo from `docs/plan/PREREGISTRATION_DRAFT.md` v0.1 (unfrozen; complete the `[AT FREEZE]` fields — track P/S, numeric thresholds/targets, sample sizes, fresh seeds, stack ids, DOI) and `experiments/protocols/STATISTICAL_ANALYSIS_PLAN.md` before any held-out data collection; record the track-selection decision (G1/G2) in the decision log.
6. **Key/audit hardening (WP4/WP5, before hardware claims):** lab key procedure with restricted-permission secret or secure element; keep the checkpoint key off the service host or publish checkpoints to an external timestamp/transparency service; operator rotation/revocation procedure; multi-writer and recovery rules; tests for keyring rollback, checkpoint-key compromise and simultaneous anchor+data rewrite (outside the current claim).
7. **WP6:** RTL release-gate FSM with buffer ownership, SymbiYosys/SMT checks for I1–I4/I6/I7 (reporting proved vs assumed vs tested separately), hardware-backed rollback/power-loss durability (I5) and TOCTOU-safe data boundary (I8), only after the software policy and data model are validated.
8. **WP7:** controlled physical fault matrix E0–E12 under written lab approval and safety limits; baseline (unprotected) vs software-only vs hardware-assisted comparison; ablations, CIs, held-out sessions; freeze dataset and analysis plan before final analysis.
9. **WP8:** manuscript, figures, reproducibility package (Zenodo), thesis chapter and G6 claim/evidence audit.

---

## 12. Where the evidence lives

| Question | Document |
|---|---|
| What has been done so far? (this record) | `docs/status/IMPLEMENTATION_STATUS.md` |
| What is the adopted plan, gates and timeline? | `docs/plan/BEST_RESEARCH_PLAN.md` |
| What exactly does protocol v0.3 / health policy v0.3 specify and test? | `docs/protocol/EVIDENCE_PROTOCOL_V0_3.md` |
| What are the threats, assumptions and permitted software claims? | `docs/threat_model/THREAT_MODEL.md` |
| What experiments map to which scenarios and evidence? | `experiments/protocols/EXPERIMENT_MATRIX.md`, `experiments/protocols/STATISTICAL_ANALYSIS_PLAN.md` |
| What is the unfrozen pre-registration draft? | `docs/plan/PREREGISTRATION_DRAFT.md` (v0.1 draft, not frozen or timestamped) |
| What are the bounded software claims, non-claims and residual risks for Gate G3? | `docs/review/GATE_G3_EVIDENCE_PACK.md` (assembled for review; G3 not closed) |
| What were the adversarial results (per scenario, reason codes, bounds)? | `experiments/reports/ADVERSARIAL_TEST_REPORT.md`, `experiments/reports/adversarial_suite_seed20261231.json` |
| Why was each scope/protocol decision taken? | `docs/decision_log/DECISION_LOG.md` (D-001...D-023) |
| Schema and telemetry notes | `docs/data_dictionary/DATA_DICTIONARY.md` |
| Literature matrix, clause-level notes, related-work notes and host-lab questions | `docs/literature/LITERATURE_MATRIX.csv` (22 entries, metadata/DOI verified), `docs/literature/NOTES_NIST_SP800_90B.md`, `docs/literature/NOTES_ETSI_TR_104_171.md` (selected clauses only; not conformance/compliance/legal audits), `docs/literature/NOTES_TEE_RELATED_WORK.md` (QEnclave arXiv v3 preprint, QTEE review, HSM-QCC public page only; not an overlap clearance), `docs/literature/NOTES_AUDIT_LOG_PRIOR_ART.md` (Schneier & Kelsey author-hosted PDF, Crosby & Wallach USENIX PDF, RFC 6962/8032/8949 selected sections/clauses; not a patent search or conformance audit), `docs/literature/NOVELTY_PRIOR_ART_MEMO_DRAFT.md` (v0.3 draft, not cleared), `docs/plan/HOST_LAB_QUESTIONS.md` |
| Original proposal and roadmap (archival) | `docs/proposal/PROPOSAL.md`, `docs/roadmap/ROADMAP.md` (and `.docx`) |
| Repository overview, quick start, claim discipline | `README.md`, `docs/README.md`, `CITATION.cff` |
