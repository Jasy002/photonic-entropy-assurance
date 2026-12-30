# Implementation Status & Delivery Record

**Project:** Hardware-Assisted Runtime Assurance and Provenance for Photonic Physical Entropy in Quantum-Computing Workflows
**Recorded:** 31 December 2026 · **Branch:** `main` · **Package:** `0.5.0` · **Wire protocol:** v0.3 (`pea-evidence/0.3`)
**Last software commit recorded here:** `cd4422a` (see section 8 for the full history)
**Nature of this record:** point-in-time software delivery record. It is updated as increments land; the authoritative specifications remain `docs/protocol/EVIDENCE_PROTOCOL_V0_3.md`, `docs/threat_model/THREAT_MODEL.md` and `docs/plan/BEST_RESEARCH_PLAN.md`.

> **Claim boundary (applies to everything below).** All work recorded here is **software-only**, executed on **deterministic synthetic bytes** with **TEST-ONLY Ed25519 keys**, a local single-writer ledger, a local software key registry and a local audit file, under the assumption of a trusted host. It is **not** a photonic source, a hardware root of trust, an entropy assessment or certificate, a formal proof, a physical experiment or a malicious-host defence. No gate of the research plan is claimed closed.

---

## 1. At a glance

| Item | State at this record |
|---|---|
| Package version | `0.5.0` (`pyproject.toml`, `src/pea/__init__.py`, `CITATION.cff`) |
| Signed evidence protocol | **v0.3** — schema `pea-evidence/0.3`, canonical CBOR (RFC 8949 §4.2), Ed25519, frozen vector `tests/vectors/evidence_v0_3_vector.json`; unchanged since package `0.3.0` |
| Health policy | **v0.3** — demonstration telemetry envelope, RCT/APT-style byte checks (assumed 8 bits/byte, sliding-window APT), `HealthAssessment` bound into signed evidence, deterministic synthetic/simulated fault generator (E0, E2–E6) |
| Key lifecycle | `pea-keyring/0.1` (`src/pea/keyring.py`): public keys only, statuses `active` / `retired` / `revoked` / `removed`, rotation, terminal revocation and runtime removal, optional atomic JSON persistence |
| Audit log | `pea-audit-chain/0.1` (`src/pea/audit.py`): unkeyed SHA-256 hash-chained JSONL verified on read, before every append and at gate `self_check` / `recover` |
| Unit tests | **148** (`python -m unittest discover -s tests`); 3 Qiskit tests skipped unless the optional `[qiskit]` extra is installed |
| Adversarial evaluation | **33 scenarios x 100 repetitions** (seed `20261231`): **3,300 / 3,300 blocked**, overall one-sided 95% Clopper-Pearson lower bound **0.9991**, per-scenario lower bound **0.9705**, all scenarios passed |
| Demos | `run_demo.py` (legacy MVP) and `run_protocol_demo.py` (protocol v0.3 incl. health faults, key lifecycle, chained audit) both exit 0 |
| Decision register | `D-001` ... `D-017` in `docs/decision_log/DECISION_LOG.md` |
| Hosted CI | Workflow defined (`.github/workflows/ci.yml`, Python 3.11/3.12/3.13 + Qiskit job); GitHub Actions runs for all pushed commits were **queued** (external GitHub backlog), not failed. Local clean-venv runs mirroring the CI steps passed |
| Research-plan gates | G1 open (external) · G2 open (external) · G3 software evidence assembled, review pending · G4–G6 not started |
| Work-package status | WP0 partial · WP1 not started (external) · WP2 not started (external) · WP3 partial (software demonstration) · WP4 partial (software) · WP5 partial (software) · WP6 not started · WP7 not started (physical; software adversarial subset done) · WP8 not started |

---

## 2. Work packages vs. the adopted plan (v2)

Status vocabulary: **Software done** = listed deliverables exist and are tested in software on synthetic/simulated data; **Partial** = software portion exists, plan exit criterion not met; **Not started**; **External** = blocked on host-lab / literature / IP inputs.

| WP | Plan deliverable | Status | Delivered so far | Still missing / evidence gap |
|---|---|---|---|---|
| **WP0** Repository & pre-registration | Repo, CI, decision log, pre-registration draft | **Partial** | Repository layout, README, licence, `CITATION.cff`, CI workflow, decision log D-001...D-017, 148 tests, 3,300-trial adversarial report | Hosted CI runs have not executed yet (queued); timestamped OSF/Zenodo pre-registration draft not written |
| **WP1** Prior-art & access lock | Literature matrix (15–25 verified entries), novelty memo, written access/data/IP terms | **Not started (external)** | Starting literature matrix and `docs/plan/HOST_LAB_QUESTIONS.md` | Clause-level reads (NIST SP 800-90B + errata, ETSI TR 104 171, FONQP 2026, QEnclave/QTEE/HSM-QCC), patent search, novelty memo, host-lab answers and access terms |
| **WP2** Source characterisation | Source model, baseline dataset manifest, calibration schema | **Not started (external)** | Data dictionary and data-governance placeholders; synthetic source generator only | Laboratory telemetry route, baseline sessions, source model. If unavailable: explicit synthetic-only fallback per plan |
| **WP3** Health policy | Envelope + RCT/APT checks calibrated on development sessions; held-out validation | **Partial (software demonstration only)** | `telemetry.py`, `envelope.py`, `health_policy.py`, `faults.py`, `stats.py`; health policy v0.3; 42 tests (`test_health_policy` 33, `test_stats` 9); E0/E2–E6 synthetic/simulated fault variants | Envelope limits and RCT/APT parameters are demonstration values; no calibration on FONQP telemetry, no entropy assessment, no held-out evaluation, no reordering/timing anomaly coverage |
| **WP4** Evidence protocol | Schema, canonical encoding + vectors, Ed25519, persistent freshness ledger, policy versioning, key lifecycle, adversarial report, restart semantics | **Partial (software only)** | Protocol v0.3 `EvidenceRecord`, canonical CBOR + strict parser, frozen v0.3 vector, Ed25519 with derived key ids, persistent freshness ledger, `KeyRegistry` (rotation/revocation/runtime removal, persistence), hash-chained audit log, restart/crash semantics table, 33-scenario adversarial report | Protected key custody (HSM / lab key procedure), signed revocation list, external audit-head anchoring / signed checkpoints, rollback resistance, hardware-backed freshness, formal verification |
| **WP5** Release controller & consumer | Fail-closed state machine (BOOT...RECOVER), Qiskit simulator consumer, audit log, end-to-end tests | **Partial (software only)** | `ReleaseGate` state machine with sticky `FAULT`, authorised recovery, token + audit + keyring + ledger checks on recovery; hash-chained audit log; `VerifiedWorkflowConsumer` and optional `QiskitWorkflowConsumer` (seeded `StatevectorSampler`); `run_protocol_demo.py` | Hardware/SoC boundary with buffer ownership (TOCTOU / I8), protected key storage, real workflow integration; consumer is stateless (no direct-replay tracking) |
| **WP6** Hardware gate & formal properties | RTL, buffer ownership, assertions, SymbiYosys/SMT checks, synthesis/timing | **Not started** | In software only: explicit state machine, invariants I1–I8 stated and unit/adversarial-tested | All RTL, all formal proofs, FPGA/SoC implementation, hardware-backed rollback/power-loss durability |
| **WP7** Evaluation | Fault matrix E0–E12, ablations, repeated sessions, held-out evaluation | **Not started (physical)** | Software-only adversarial subset: E7–E12 scenarios plus health-policy fault variants E0/E2–E6 in software tests | Physical E2–E5/E10–E11, baseline-vs-software-vs-hardware comparison, ablations, held-out sessions, frozen evaluation dataset |
| **WP8** Dissemination | Manuscript, thesis chapter, reproducibility package, industry note | **Not started** | Repository, README, CITATION, protocol/threat-model/status documentation, generated report | Manuscript, figures, Zenodo release, thesis chapter, claim/evidence audit at G6 |

---

## 3. Implemented software inventory

| Module (`src/pea/`) | Role | Primary tests |
|---|---|---|
| `keys.py` | Ed25519 signing/verification via `cryptography`; domain-separated `key_id`; TEST-ONLY fixtures | `test_protocol`, `test_key_lifecycle` |
| `protocol.py` | `EvidenceRecord` v0.3 (18 fields), restricted deterministic CBOR, strict canonical decoding, domain-separated `evidence_id` / signing message, health-report binding | `test_protocol` |
| `keyring.py` | `KeyRegistry` (`pea-keyring/0.1`): `active`/`retired`/`revoked`/`removed`; `register_active`, `register_retired`, `rotate`, `revoke`, `remove`, `authenticate`, `reload`; optional atomic JSON persistence with strict validation and unkeyed SHA-256 checksum | `test_key_lifecycle` |
| `ledger.py` | `FreshnessLedger`: monotonic counter + consumed batch/evidence ids, atomic temp+fsync+replace JSON, unkeyed SHA-256 checksum, strict validation | `test_gate`, `test_restart_semantics` |
| `audit.py` | Hash-chained JSONL audit log (`pea-audit-chain/0.1`): `log` re-verifies before append, `verify() -> (count, head_hash)`, `read_events()`, duplicate-JSON-key rejection, trailing-newline and partial/blank-line detection | `test_audit_integrity`, `test_gate`, `test_restart_semantics` |
| `gate.py` | `ReleaseGate`: `BOOT -> SELF_CHECK -> WAIT_REQUEST -> CAPTURE_BATCH -> CHECK_HEALTH -> VERIFY_EVIDENCE -> CHECK_FRESHNESS_AND_JOB -> RELEASE / DENY -> WAIT_REQUEST`, sticky `FAULT`, token recovery; allow-lists for policy/config/calibration; registry-backed authentication; live audited `rotate_key`/`revoke_key`/`remove_key`; reload of audit/keyring/ledger on `self_check`/`recover` | `test_gate`, `test_key_lifecycle`, `test_audit_integrity`, `test_restart_semantics` |
| `consumer.py` | `VerifiedWorkflowConsumer` / `MockVerifiedConsumer` (independent re-verification via `Verifier` or shared `KeyRegistry`) and optional `QiskitWorkflowConsumer` (seeded `StatevectorSampler`, `[qiskit]` extra) | `test_consumer` |
| `telemetry.py` | `TelemetryVector` (`pea-telemetry/0.1`) and domain-separated `telemetry_digest` | `test_health_policy` |
| `envelope.py` | Demonstration telemetry envelope (power, temperature, detector bias, ADC clipping, calibration age, clock/pulse status, approved config/calibration ids) | `test_health_policy` |
| `health_policy.py` | Health policy v0.3: batch checks, demonstration RCT/APT-style checks, frozen `HealthAssessment` with ordered reason codes, `health_report_digest` | `test_health_policy` |
| `stats.py` | Exact binomial tails and one-sided Clopper-Pearson bounds (log-space, stdlib only) | `test_stats`, `test_health_policy`, `test_adversarial` |
| `faults.py` | Deterministic **SYNTHETIC/SIMULATED** fault generator for E0 and E2–E6 | `test_health_policy` |
| `adversarial.py` | Repeatable 33-scenario adversarial harness over fresh synthetic batches, temporary ledgers/keyrings and gates | `test_adversarial` |
| `source.py` | Synthetic byte-batch generator | `test_pipeline`, `test_protocol` |
| `health.py` | Legacy basic format/operational batch checks (MVP) | `test_pipeline` |
| `provenance.py`, `controller.py` | Legacy MVP (HMAC, in-memory replay state); superseded by protocol v0.2/v0.3, kept as baseline | `test_pipeline` (16 tests) |

Repository-level scripts: `run_demo.py` (legacy MVP), `run_protocol_demo.py` (protocol v0.3 end-to-end, incl. health faults, key lifecycle and audit verification), `run_adversarial_suite.py` (generates the Markdown + JSON report), `tools/docx_to_md.py` (regenerates Markdown from the `.docx` sources).

---

## 4. Test inventory (148 tests)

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
| `tests/test_adversarial.py` | 7 | Harness coverage, declared reason codes, determinism, accounting of failing/raising trials, argument validation |
| **Total** | **148** | 3 Qiskit tests are skipped when the optional extra is not installed |

Frozen vector: `tests/vectors/evidence_v0_3_vector.json` (deterministic TEST-ONLY key, `SyntheticSource(seed=12345)`, 2048-byte batch, `job-vector-001`, counter 7).

---

## 5. Verification record

All checks below were run from `C:\TEE\photonic-entropy-assurance` on 31 December 2026 against the code recorded in commit `cd4422a` (before the commit that adds this status document).

| # | Check | Command / artefact | Result |
|---|---|---|---|
| 1 | Full test suite (local venv, Python 3.15.2, Qiskit installed) | `python -m unittest discover -s tests` | **148 tests OK**, exit 0 |
| 2 | Clean temporary venv, `[dev]` only (no Qiskit), editable install | `pip install -e .[dev]` then `python -m unittest discover -s tests` | **148 tests OK, 3 skipped**, exit 0; `pea.__version__ == 0.5.0` |
| 3 | Legacy MVP demo | `python run_demo.py` | exit 0 (local venv and clean venv) |
| 4 | Protocol v0.3 demo | `python run_protocol_demo.py` | exit 0 (local venv and clean venv); printed 29 chained audit events verified, key events `['key_rotated', 'key_revoked', 'key_removed', 'key_rotated']` |
| 5 | Adversarial report, packaged run | `python run_adversarial_suite.py --repetitions 100 --seed 20261231 --json experiments/reports/adversarial_suite_seed20261231.json --markdown experiments/reports/ADVERSARIAL_TEST_REPORT.md` | **33 scenarios, 3,300 trials, 3,300 blocked**, overall 95% LB **0.9991** (0.9990926...), per-scenario LB **0.9705**, all passed; report records package `0.5.0`, Python 3.15.2 |
| 6 | Adversarial smoke check (clean venv, CI-equivalent, 10 repetitions) | `python run_adversarial_suite.py --repetitions 10 --seed 20261231` | **330 / 330 blocked**, overall 95% LB 0.9910, all passed, exit 0 |
| 7 | Byte-code compilation | `python -m compileall -q src run_demo.py run_protocol_demo.py run_adversarial_suite.py` | exit 0 |
| 8 | Whitespace / conflict check | `git diff --check` | clean |
| 9 | Remote state | GitHub API `commits/main`, raw `README.md` | commit `cd4422a` on `main`; raw README showed package `0.5.0` and `33 scenarios`; working tree clean and synced |
| 10 | Hosted CI | GitHub API `actions/runs` | Runs for `12f894c`, `964cfe7`, `81c91e2`, `49f5999`, `cd4422a` all **queued** (external GitHub backlog); no failing conclusion recorded. Step 2/6 reproduce the workflow steps locally |

Documentation consistency checks performed during the increment: stale counts (`122 tests`, `27 scenarios`, `2,700 trials`, `0.9989`) and stale package labels (`0.4.0`) were searched and removed from current-facing documents (historical DECISION_LOG entries D-012/D-016 and the v0.2 protocol spec are intentionally retained as history); mangled section symbols in D-014/D-015 were repaired to `§`.

---

## 6. Adversarial evidence (software only)

- **Source:** `src/pea/adversarial.py`; **runner:** `run_adversarial_suite.py`; **reports:** `experiments/reports/ADVERSARIAL_TEST_REPORT.md` (human-readable) and `experiments/reports/adversarial_suite_seed20261231.json` (machine-readable).
- **Design:** every trial uses a fresh synthetic batch, a fresh temporary ledger, gate (and key registry where relevant) and TEST-ONLY keys. A trial counts as blocked only when the attack is denied without an exception **and** the scenario's stated invariant holds (for example, no freshness state consumed on a policy denial, and the untouched valid bundle is still accepted).
- **Packaged result:** seed `20261231`, 100 repetitions per scenario, 33 scenarios, 3,300/3,300 blocked, overall one-sided 95% Clopper-Pearson lower bound 0.9991, per-scenario lower bound 0.9705.
- **Not included in these 3,300 trials:** audit-chain edit/insert/delete/reorder/blank/partial/duplicate-key/newline tampering (covered by `tests/test_audit_integrity.py`), keyring malformed/tamper load rejection (covered by `tests/test_key_lifecycle.py`), partial audit line after simulated crash (covered by `tests/test_restart_semantics.py`).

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
| E11, E12 | 1 | `E11_tampered_audit_faults_gate` (new in 0.5.0) |
| E12 | 10 | `E12_malformed_signature_inputs`, `E12_malformed_evidence_inputs`, `E12_malformed_health_report_inputs`, `E12_malformed_batch_inputs`, `E12_revoked_active_key_denied`, `E12_removed_key_unavailable`, `E12_retired_key_still_verifies_after_rotation`, `E12_revoked_retired_key_denied`, `E12_consumer_rejects_revoked_key`, `E12_consumer_rejects_non_release_objects` (five key-lifecycle scenarios new in 0.5.0) |
| E12, E6 | 3 | `E12_unapproved_configuration_evidence`, `E12_unapproved_calibration_evidence`, `E12_policy_version_mismatch` |
| **Total** | **33** | |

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
| documentation commit after `cd4422a` | `0.5.0` | v0.3 | Adds this status/delivery record and its links from README and docs index (documentation only, no code change) |

Earlier commit `12f894c` also includes the plan v2 implementation-status note. Historical specifications are kept: `docs/protocol/EVIDENCE_PROTOCOL_V0_2.md` (superseded) and the v0.2 vector was intentionally replaced when v0.3 domains were introduced.

---

## 9. Research-plan gates

| Gate | Criterion (plan v2) | Current state | Needed to close |
|---|---|---|---|
| **G1** (end M2) | Specific non-duplicative claim + documented access terms | **Open** — no prior-art/patent/host-lab clearance yet | Clause-level literature reads, patent search, FONQP/IIT Kharagpur answers, written access/data/IP terms |
| **G2** (end M3) | Telemetry route and baseline data exist, or synthetic-only scope explicitly approved | **Open** — synthetic fallback in use | Host-lab telemetry route + baseline sessions, or explicit documented decision to run the synthetic-only track |
| **G3** (end M5) | All tested replay/substitution/cross-job attacks denied; restart semantics defined | **Software evidence assembled for review; not closed** | Review of `experiments/reports/ADVERSARIAL_TEST_REPORT.md`, protocol v0.3 spec §5–§9 and threat model; decision to accept residual risks or require changes (e.g. protected audit anchoring, hardware claims deferred) |
| **G4** (end M8) | Invariants I1–I8 checked for stated scope; no alternate path in tested architecture | **Not started** | RTL release gate, formal/SMT checks, buffer ownership (I8), hardware feasibility decision |
| **G5** (end M9) | Dataset + analysis plan frozen before final analysis | **Not started** | Held-out evaluation dataset manifest (or documented software-only scope), frozen analysis plan |
| **G6** (end M11) | Claim/evidence audit passes; all claims traceable to artefacts | **Not started** | Manuscript, figures, reproducibility package, claim/evidence audit |

---

## 10. What this record does NOT establish

- **No physical or hardware result.** No photonic source (FONQP), optical/electronic fault injection, FPGA/SoC, RTL, timing/latency measurement or power-loss test has been performed.
- **No entropy or randomness claim.** All payloads are deterministic synthetic bytes; telemetry is synthetic/simulated; RCT/APT-style checks are demonstration parameters under an assumed 8 bits/byte and are not NIST SP 800-90B validation or a min-entropy estimate; Qiskit counts come from a seeded simulator.
- **No formal proof.** Invariants I1–I8 are tested in software only (with explicitly identified gaps, e.g. I4/I8 hardware boundary); no SMT/SymbiYosys proof exists.
- **No malicious-host or rollback resistance.** Ledger and keyring checksums and the audit hash chain are **unkeyed**; a writer with file access can rewrite state and recompute them. Audit tail truncation is undetectable without an externally anchored head hash. Audit log is single-writer, flushed per record but not fsync'd, and completeness is not provable (a crash after ledger commit can omit the `"released"` record).
- **No protected key custody or revocation infrastructure.** Private keys remain in TEST-ONLY process memory; no HSM/secure element, PKI, signed revocation list, hardware-backed revocation or post-quantum signatures. Runtime key changes are visible only to gate/consumer instances sharing the registry object, or after reload at gate `self_check`/`recover`/restart.
- **No guaranteed sudden-power-loss durability or cross-file atomicity.** Temporary files are fsync'd before `os.replace` but the parent directory is not fsync'd, and ledger/keyring/audit are separate files with no atomic multi-file transaction.
- **Consumer is stateless.** Replay resistance applies to gate-mediated delivery, not to direct re-submission of a captured `ApprovedRelease` object.
- **No novelty claim.** Novelty remains conditional on G1 prior-art, patent and host-lab overlap clearance; public visibility (D-013) is not a novelty or IP clearance.
- **Hosted CI badge.** The workflow is defined and mirrored locally, but GitHub Actions runs had not completed at the time of this record.

---

## 11. Open items and next steps (in recommended order)

1. **Record and review Gate G3 software package** (protocol v0.3 spec, threat model T1–T13, 33-scenario report, restart semantics): decide whether residual risks are acceptable for a software-only milestone or require changes before G4.
2. **Hosted CI confirmation** once GitHub Actions clears the queue; no code change expected if local clean-venv parity holds (148 tests, 3 skipped without Qiskit; demos; 10-rep adversarial smoke).
3. **WP1 external inputs (priority blocker):** clause-level reads of FONQP 2026, NIST SP 800-90B + errata, ETSI TR 104 171, QEnclave/QTEE/HSM-QCC; expand `LITERATURE_MATRIX.csv` to 15–25 verified entries; patent search; send/log `HOST_LAB_QUESTIONS.md`; write novelty memo and access/data/IP terms; record decisions (D-018+) as answers arrive.
4. **WP2/WP3 decision:** if host-lab access and telemetry are confirmed, collect baseline sessions and calibrate envelope/RCT/APT thresholds on development sessions (bump `health_policy_id`/`policy_id` on any policy change), then freeze held-out protocol. If not confirmed by the Month-2 gate, record the explicit synthetic-only scope decision and label C1 as framework only.
5. **Pre-registration draft** (OSF/Zenodo) from `STATISTICAL_ANALYSIS_PLAN.md` and the frozen experiment matrix before held-out data.
6. **Key/audit hardening (WP4/WP5, before hardware claims):** lab key procedure with restricted-permission secret or secure element; signed audit checkpoints / external anchoring of `verify()` head hash; operator rotation/revocation procedure; multi-writer and recovery rules; tests for keyring/audit rollback and key compromise.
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
| What were the adversarial results (per scenario, reason codes, bounds)? | `experiments/reports/ADVERSARIAL_TEST_REPORT.md`, `experiments/reports/adversarial_suite_seed20261231.json` |
| Why was each scope/protocol decision taken? | `docs/decision_log/DECISION_LOG.md` (D-001...D-017) |
| Schema and telemetry notes | `docs/data_dictionary/DATA_DICTIONARY.md` |
| Literature starting point and host-lab questions | `docs/literature/LITERATURE_MATRIX.csv`, `docs/plan/HOST_LAB_QUESTIONS.md` |
| Original proposal and roadmap (archival) | `docs/proposal/PROPOSAL.md`, `docs/roadmap/ROADMAP.md` (and `.docx`) |
| Repository overview, quick start, claim discipline | `README.md`, `docs/README.md`, `CITATION.cff` |
