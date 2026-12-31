# Photonic Entropy Assurance

**Hardware-Assisted Runtime Assurance and Provenance for Photonic Physical Entropy in Quantum-Computing Workflows**

Research repository of **Jasmine Sultana** ([Jasy002](https://github.com/Jasy002)) · ORCID [0009-0002-4044-8611](https://orcid.org/0009-0002-4044-8611)

[![CI](https://github.com/Jasy002/photonic-entropy-assurance/actions/workflows/ci.yml/badge.svg)](https://github.com/Jasy002/photonic-entropy-assurance/actions/workflows/ci.yml)

> **Status (31 December 2026):** proposed work, software prototype started. Laboratory access, hardware availability, IP clearance, novelty and experimental results are **not yet confirmed**. The software in this repository is a **synthetic software-only assurance prototype** — it does not use or certify photonic/quantum randomness, and its invariants are **tested in software only, not formally proved**.
>
> **Visibility:** this repository is **public** since 31 December 2026 at the author's direction (decision D-013). It contains the research proposal/plan documents, synthetic software and a synthetic test vector only — no host-lab data, credentials, keys or third-party confidential material. Novelty claims remain conditional on prior-art, patent and host-lab overlap clearance.

---

## What is in this repository

| Path | Contents |
|---|---|
| `docs/proposal/` | Full doctoral-level research proposal (`.docx` canonical + generated `PROPOSAL.md`) |
| `docs/roadmap/` | Complete 12-month research roadmap and execution plan v1 (`.docx` + generated `ROADMAP.md`) |
| `docs/review/PROPOSAL_AND_PLAN_REVIEW.md` | Independent review of both documents, reference verification results, MVP defect findings, required revisions |
| `docs/plan/BEST_RESEARCH_PLAN.md` | **Adopted research plan v2**: sharper claims with falsification conditions, protocol design, gated timeline, fallbacks |
| `docs/plan/PREREGISTRATION_DRAFT.md` | **Unfrozen pre-registration draft v0.1** (not timestamped or registered): Track P physical / Track S software-only synthetic fallback, hypotheses H1–H6 with falsification rules, endpoints and decision rules, threshold procedure, sample-size anchors, freeze block, amendments log and checklist |
| `docs/plan/HOST_LAB_QUESTIONS.md` | Questions and outreach log for the prospective host laboratory (FONQP, IIT Kharagpur) |
| `docs/status/IMPLEMENTATION_STATUS.md` | **What has been done so far** — delivery record for package 0.6.0: software delivered per work package, module/test inventory, verification results, decision register, commit history, gate status, claim limits and next steps |
| `docs/protocol/EVIDENCE_PROTOCOL_V0_3.md` | **Implemented protocol v0.3 / health policy v0.3 specification (package 0.6.0)**: telemetry envelope, demonstration RCT/APT, synthetic fault generator, software key-lifecycle registry (rotation/revocation/runtime removal), hash-chained audit log, signed audit/ledger checkpoints, adversarial harness, restart/crash semantics, canonical CBOR, Ed25519, ledger, gate state machine, invariant/test status |
| `docs/protocol/EVIDENCE_PROTOCOL_V0_2.md` | Historical first-increment specification (superseded by v0.3; kept as record) |
| `docs/review/GATE_G3_EVIDENCE_PACK.md` | **Gate G3 evidence pack and claim register** (package 0.6.0): evidence index, bounded software claims K-01…K-12 with mandatory limits, non-claims, residual risks R-G3-01…R-G3-10, verification snapshot and blank sign-off block — assembled for review, G3 **not closed** |
| `docs/threat_model/THREAT_MODEL.md` | Draft threat model v0.3 (threats T1–T13, assumptions, controls, status) |
| `docs/data_dictionary/DATA_DICTIONARY.md` | Telemetry, health report and evidence schema notes |
| `docs/literature/` | Literature/standards matrix (22 entries, metadata-verified; L03/L04 clause-level notes: `NOTES_NIST_SP800_90B.md`, `NOTES_ETSI_TR_104_171.md`, selected clauses only; L05–L07 related-work note: `NOTES_TEE_RELATED_WORK.md`, QEnclave/QTEE read, HSM-QCC public page only; L18–L22 audit-log prior-art/primitive note: `NOTES_AUDIT_LOG_PRIOR_ART.md`, Schneier & Kelsey and Crosby & Wallach read, RFC 6962/8032/8949 selected sections/clauses; none is a conformance/compliance/legal audit) and `NOVELTY_PRIOR_ART_MEMO_DRAFT.md` v0.3 (draft; not a patent search, novelty determination or clearance; G1 open) |
| `docs/decision_log/DECISION_LOG.md` | Decisions D-001… with rationale; append-only |
| `experiments/protocols/` | Experiment matrix E0–E12 and statistical analysis plan (statistical annex to `docs/plan/PREREGISTRATION_DRAFT.md`) |
| `experiments/reports/ADVERSARIAL_TEST_REPORT.md` | Generated software adversarial report (35 scenarios x 100 trials, synthetic data; not a proof or hardware result) |
| `experiments/run_manifests/` | Run manifest template |
| `configs/`, `data/`, `notebooks/`, `figures/`, `paper/` | Placeholders and data-governance notes for upcoming work |
| `src/pea/` | Assurance prototype: legacy MVP (`provenance`, `controller`) + protocol v0.3 (`keys`, `protocol`, `ledger`, `audit`, `checkpoint`, `keycustody`, `gate`, `consumer`, `source`, `health`, `health_policy`, `telemetry`, `envelope`, `faults`, `stats`, `keyring`) + adversarial harness (`adversarial`) |
| `tests/`, `tests/vectors/` | 174 unit tests (3 optional Qiskit) and the frozen protocol v0.3 test vector |
| `run_demo.py`, `run_protocol_demo.py`, `run_adversarial_suite.py`, `run_audit_checkpoint.py` | Legacy MVP demo, protocol v0.3 end-to-end demo (incl. health envelope fault cases and signed checkpoint), repeatable adversarial suite, and operator CLI to create/verify signed audit/ledger checkpoints |
| `tools/docx_to_md.py` | Regenerates the Markdown copies from the `.docx` sources |

## Quick start

Requires Python 3.11+. Core dependencies: `cryptography` (Ed25519 via OpenSSL), `cbor2` (deterministic CBOR). Qiskit is optional.

```powershell
# Windows PowerShell (from the repository root)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python -m unittest discover -s tests -v    # 174 tests; 3 Qiskit tests skipped unless [qiskit] installed
python run_demo.py                         # legacy MVP (HMAC, in-memory replay state)
python run_protocol_demo.py                # protocol v0.3 (health envelope, Ed25519, persistent ledger, key lifecycle, audit, checkpoint)
python run_adversarial_suite.py            # 35 scenarios x 100 trials (~30 s, synthetic software only)

# Optional: exercise the Qiskit simulator consumer (adds a large download)
python -m pip install -e ".[qiskit]"
python -m unittest discover -s tests -v
python run_protocol_demo.py
```

```bash
# Linux / macOS equivalent
python3 -m venv .venv && source .venv/bin/activate
python -m pip install -e ".[dev]"
python -m unittest discover -s tests -v
python run_demo.py
python run_protocol_demo.py
python run_adversarial_suite.py
```

The test commands also work without installation because the test files add `src/` to `sys.path`; the dependencies above must still be installed.

## What the software does (as of 31 December 2026)

**Package 0.6.0: protocol v0.3 / health policy v0.3 + software key lifecycle, hash-chained audit and signed audit/ledger checkpoints (partial WP3/WP4/WP5)** — see `docs/protocol/EVIDENCE_PROTOCOL_V0_3.md`:

- **Health policy v0.3** (`src/pea/health_policy.py`, `telemetry.py`, `envelope.py`, `faults.py`, `stats.py`): an interpretable telemetry envelope (optical power, temperature, detector bias, ADC clipping, calibration age, clock/pulse status, approved configuration/calibration ids) plus demonstration RCT- and APT-style checks over bytes, aggregated into a frozen `HealthAssessment` (counts, statistic values vs cutoffs, envelope outcome, telemetry digest, ordered reason codes). Missing mandatory telemetry fails closed and is never imputed. A deterministic **synthetic/simulated fault generator** covers E0 and E2–E6 with explicit `SYNTHETIC`/`SIMULATED` labels. Envelope limits and RCT/APT parameters are **demonstration values** for synthetic data — not calibrated on the FONQP source, not an entropy assessment and not NIST SP 800-90B validation.
- **EvidenceRecord v0.3** (`src/pea/protocol.py`): strict 18-field schema (identity, configuration, calibration, firmware digest, job binding, payload digest, health summary, counter, policy version, key id), deterministic CBOR encoding (RFC 8949 §4.2), domain-separated `evidence_id`, strict decoding with canonical re-encode check, frozen reproducible test vector. The signed health digest binds the full v0.3 health report including the telemetry digest.
- **Ed25519 signatures** (`src/pea/keys.py`): fail-closed signing/verification via `cryptography`; key id derived from the public key; no custom cryptography. HMAC is no longer used by the v0.3 path.
- **Key-lifecycle registry** (`src/pea/keyring.py`, package 0.5.0): `KeyRegistry` holds Ed25519 **public** keys with status `active`, `retired`, `revoked` or `removed`; supports initial registration, rotation (old active key becomes `retired`), revocation and runtime key removal (both terminal and idempotent), and optional atomic JSON persistence (`pea-keyring/0.1`, strict validation, unkeyed SHA-256 checksum). The gate and verified consumers accept either a `Verifier` (backward compatible, wrapped as a one-key in-memory registry) or a shared `KeyRegistry` and resolve the key at every verification: active and retired keys verify, a revoked key is denied `key_revoked`, a removed key is denied `key_unavailable`, an unknown key or bad signature stays `invalid_evidence_authentication`. Key-lifecycle denials consume no freshness state; rotation does not reset the ledger. The gate exposes audited `rotate_key` / `revoke_key` / `remove_key`; `self_check` and `recover` reload a file-backed registry, so a persisted change survives restart. Limits: keys are TEST-ONLY/in-process, the registry file is not protected storage and its checksum is unkeyed (anyone with file-write access can edit it), runtime changes are seen only through a shared registry object or after reload/restart, and there is no HSM/PKI/hardware-backed revocation.
- **Persistent freshness ledger** (`src/pea/ledger.py`): strict monotonic counter + consumed batch/evidence IDs in one JSON file, atomic write via temp-file fsync + `os.replace`, SHA-256 integrity checksum, strict validation, fail-closed on corruption. Replay is rejected within a session, after gate restart, after reset + self-check and after fault recovery. Simulated process-crash tests (`tests/test_restart_semantics.py`) show: crash before the atomic replace leaves the request unconsumed and retryable (stale temp file ignored); crash after the replace burns the batch and replay is denied; no double release in the tested model.
- **Fail-closed release gate** (`src/pea/gate.py`): explicit states `BOOT -> SELF_CHECK -> WAIT_REQUEST -> CAPTURE_BATCH -> CHECK_HEALTH -> VERIFY_EVIDENCE -> CHECK_FRESHNESS_AND_JOB -> RELEASE | DENY -> WAIT_REQUEST`; sticky `FAULT`; authorised `recover(token)`; configuration/calibration allow-lists; policy denial consumes no freshness state; reason-coded decisions. In package 0.5.0 `self_check` also verifies the audit hash chain and reloads the key registry, `recover` requires a verifying audit chain, a valid key registry with at least one trusted key, and a valid ledger, and evidence authentication goes through `KeyRegistry.authenticate` (adding `key_revoked` / `key_unavailable`). In package 0.6.0 a gate constructed with `audit_anchor_path` and `audit_anchor_verifier` additionally verifies the signed checkpoint at `self_check` and `recover`: if the checkpoint is missing/corrupt/badly signed, or the audit chain or ledger is behind or diverges from the anchored position, the gate faults with `audit_anchor_failure` and refuses recovery until the state is repaired (default behaviour without an anchor is unchanged).
- **Verified consumers** (`src/pea/consumer.py`): accept only `ApprovedRelease` objects and independently re-verify digest, length, signature (through a `Verifier` or shared `KeyRegistry`, so runtime revocation/removal is honoured), policy, health summary and job binding. `QiskitWorkflowConsumer` (optional `[qiskit]`, Qiskit >= 2.0) runs a deterministic `StatevectorSampler` circuit seeded from the verified digest — a workflow integration demonstration, not evidence of quantum or photonic randomness.
- **Repeatable adversarial harness** (`src/pea/adversarial.py`, `run_adversarial_suite.py`): 35 scenarios seeded with fresh synthetic batches, temporary ledgers/keyrings/audit files/checkpoints and gates, covering replay (same gate, restart, reset, fault recovery, reused/stale counter), modification/substitution/signature/key attacks, cross-job reuse, health-policy spoof/downgrade and signed failed report, malformed inputs, unapproved config/calibration/policy, five software key-lifecycle cases (revoked active key, removed active key, retired-key verification after rotation, revoked retired key, consumer rejection after revocation), a tampered-audit-chain case (edited record faults the boot self-check and blocks recovery until repaired), two signed-checkpoint cases (audit tail truncation/rewrite and ledger rollback/checkpoint forgery fault the boot self-check and block recovery until restored), and consumer-boundary rejections. The packaged run (100 repetitions per scenario, seed 20261231) blocked 3,500/3,500 trials (overall 95% one-sided Clopper-Pearson lower bound 0.9991, per-scenario lower bound 0.9705); see `experiments/reports/ADVERSARIAL_TEST_REPORT.md`. This is finite software test evidence on synthetic data with test keys, a local software key registry, audit file and checkpoint file, not a formal proof or hardware result.
- **Hash-chained audit log** (`src/pea/audit.py`, package 0.5.0): append-only JSONL with `seq`, `prev_hash` and `entry_hash` (`pea-audit-chain/0.1`, SHA-256 over the canonical record, genesis `"0" * 64`). Records hold decision metadata (IDs, reason codes, counters, policy/key ids, key statuses) and never keys, signatures or payload bytes. `log()` re-reads and verifies the chain before appending; `read_events()` / `verify()` reject malformed JSON, duplicate JSON keys, missing fields, blank or partial lines, a missing trailing newline, sequence/previous-hash/entry-hash mismatches. `self_check` and `recover` verify the chain, and edit/delete/reorder/truncation tests are in `tests/test_audit_integrity.py`. Limits: the chain alone is unkeyed (a file writer can rewrite and recompute it), it is single-writer and not fsync'd per append, tail truncation is undetectable unless an external signed checkpoint is configured, and a crash can leave the last complete record missing (the chain proves consistency, not completeness).
- **Signed audit/ledger checkpoints** (`src/pea/checkpoint.py`, `src/pea/keycustody.py`, `run_audit_checkpoint.py`, package 0.6.0): a checkpoint document (`pea-audit-checkpoint/0.1`) records the audit chain version, record count and head hash, optionally the freshness-ledger `last_counter` and integrity checksum, a UTC timestamp, and is signed with a separate Ed25519 key over a domain-separated canonical payload. `verify_checkpoint` validates structure and signature; `verify_anchor` / `verify_anchor_file` check that the audit chain extends the anchored position (count and anchored record hash) and that the ledger is at or beyond the anchored counter (and matches the anchored checksum at that counter); `sign_checkpoint` / `write_checkpoint` / `load_checkpoint` create, atomically write and strictly load checkpoints. The operator CLI `run_audit_checkpoint.py create|verify` reads the checkpoint key/public key from an environment variable or PEM file via `keycustody` (never from command-line key material; error messages never echo secrets). Tested in `tests/test_audit_anchor.py` (26 tests: tampering, malformed documents, rollback/divergence, ledger binding, gate integration, key loading, CLI). Limits: the checkpoint key and file are software-only and local; an attacker who can rewrite the checkpoint file and the data files, or who holds the checkpoint key, is not detected; rollback to exactly the anchored state is indistinguishable from that state; the anchor binds a point in time, not later records; no HSM/protected key custody, external timestamping, transparency log or hardware anti-rollback.
- **Tests:** 174 unit tests covering keys, key lifecycle (rotation/revocation/removal, persistence, reload, gate/consumer enforcement), canonical encoding, frozen vector, tampering, substitution, cross-job reuse, replay across restart, health-report substitution, malformed input, fault injection, authorised/unauthorised recovery, audit hygiene and hash-chain integrity, signed checkpoints and anchoring (audit/ledger rollback detection, forgery, operator key loading and CLI), consumer re-verification, telemetry/envelope checks, RCT/APT demonstration checks, exact binomial statistics, every synthetic/simulated E0/E2-E6 fault variant, simulated crash/restart boundaries and adversarial-harness behaviour.

**Legacy MVP** (`src/pea/provenance.py`, `src/pea/controller.py`, 16 tests in `tests/test_pipeline.py`) is kept as the original baseline: HMAC-SHA-256 demo key, 7-field evidence, in-memory replay state. It is superseded by protocol v0.2/v0.3 and is not used by `run_protocol_demo.py`.

## What the software does NOT do or prove

- It does not generate, estimate or certify photonic/quantum randomness, min-entropy or NIST SP 800-90B compliance; all data is synthetic.
- Health checks are demonstration parameters on synthetic data: the envelope limits are arbitrary round numbers, the RCT/APT-style cutoffs assume 8 bits/byte uniform bytes (the APT uses sliding windows), and none of it is calibrated on source telemetry, an entropy assessment or held-out laboratory data. The batch thresholds of the legacy check remain demo-only.
- **No hardware root of trust:** signing key, gate, key registry, audit log, ledger and checkpoint key/file are in the host process/filesystem. The unkeyed ledger/keyring checksums can be recomputed by a file writer; a signed checkpoint detects audit/ledger rollback below the anchored position only when the checkpoint key is kept off the host and the attacker cannot rewrite the anchor file (or keeps the old signed file), and rollback to exactly the anchored state is indistinguishable. The software gate cannot resist a malicious host, concurrent writers or memory/DMA tampering after verification. Invariant I8 (released bytes = verified bytes) is only partially addressed.
- **No guaranteed sudden-power-loss durability:** the ledger and key registry fsync the temporary file before `os.replace` but do not fsync the parent directory; the restart/crash tests model process death, not storage-device or filesystem failure. Crash-after-commit can burn a batch and may leave the `"released"` audit record missing (valid chain with a gap) or partial (the next `self_check` faults on the broken chain until the file is repaired). There is no atomic transaction across ledger, keyring and audit files.
- Invariants I1–I8 are **tested in software only**; no SMT/SymbiYosys proofs or RTL exist yet, and no FPGA/SoC implementation exists.
- **Key lifecycle, audit and checkpoints are software-only:** there is no protected key custody (HSM/secure element), PKI, signed revocation list, hardware-backed revocation, external timestamping or transparency log, hardware anti-rollback storage, clock trust, or post-quantum signature support. The signed checkpoint is a local software-signed file whose verification covers only the anchored position; a checkpoint key on the same host, or an attacker able to replace both the checkpoint and the data/ledger files, defeats the rollback check. Runtime key changes are visible only through a shared registry object (or after restart/recovery reload).
- Qiskit consumer counts come from a seeded statevector simulator, not quantum hardware. The consumer is stateless in this prototype: replay resistance applies to gate-mediated delivery, not to direct re-submission of a captured `ApprovedRelease`.
- The adversarial suite covers only its 35 listed software scenarios; checkpoint scenarios assume the attacker can modify the audit/ledger/checkpoint files but not the checkpoint signing key, and they do not cover rollback to exactly the anchored position, a compromised checkpoint key, a simultaneous rewrite of anchor and data files plus a re-signed anchor, malicious-host bypass, hardware/RTL faults or power-loss timing. Audit-chain tamper tests cover edit/delete/reorder/blank/partial/duplicate-key/missing-newline and tail truncation relative to an anchor, not a malicious writer who recomputes the unkeyed chain without a configured anchor. Sample reordering/timing anomalies without a count change are not covered by the health policy.
- `run_demo.py` / `tests/test_pipeline.py` still demonstrate the legacy HMAC/in-memory MVP and should not be cited as protocol v0.3 properties.

## Twelve-month execution at a glance

For the consolidated record of what has been built, tested and verified so far — per work package, with exact commands, results, decision IDs, gate status and open items — see **`docs/status/IMPLEMENTATION_STATUS.md`**.

Read `docs/plan/BEST_RESEARCH_PLAN.md` for the full plan. Summary: **WP0-WP8** across a gated 12-month track (M.Tech / first paper) with a software-only synthetic fallback if host-lab access or FPGA hardware is not confirmed by the Month-2 gate; an optional 18-24-month doctoral extension covers full physical validation and hardware evaluation. Current software status: WP3/WP4/WP5 **partial** (health envelope and synthetic fault scaffold, protocol and gate software paths, adversarial report and restart/crash semantics, software key lifecycle (rotation/revocation/runtime removal), hash-chained audit and local software-signed audit/ledger checkpoints implemented; calibration on real telemetry, protected key custody, externally protected anchoring, hardware gate, formal proofs, pre-registration freeze (draft v0.1 exists, unfrozen and unregistered) and physical experiments outstanding; Gate G3 evidence pack is assembled for review but G3 is not closed).

## Claim discipline (applies to every file in this repository)

- Use **PPES** (photonic physical entropy source) unless a quantum security proof justifies "QRNG".
- Never equate statistical tests with entropy or quantum certification.
- Never report simulated or synthetic faults as physical measurements.
- Never claim novelty for generic provenance, attestation, monitoring, FPGA gating or QTEE; the contribution is conditional on prior-art and host-lab overlap clearance.
- Never put private keys, lab secrets or restricted raw data in Git.

## Citation and licence

See `CITATION.cff`. Code is MIT-licensed (`LICENSE`); research documents under `docs/` are © 2026 Jasmine Sultana, shared for academic review, all rights reserved unless a separate document licence is added.

## Contact

Open an issue on this repository or contact the author through GitHub ([@Jasy002](https://github.com/Jasy002)).
