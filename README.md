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
| `docs/plan/HOST_LAB_QUESTIONS.md` | Questions and outreach log for the prospective host laboratory (FONQP, IIT Kharagpur) |
| `docs/protocol/EVIDENCE_PROTOCOL_V0_3.md` | **Implemented protocol v0.3 / health policy v0.3 specification (package 0.4.0)**: telemetry envelope, demonstration RCT/APT, synthetic fault generator, adversarial harness, restart/crash semantics, canonical CBOR, Ed25519, ledger, gate state machine, invariant/test status |
| `docs/protocol/EVIDENCE_PROTOCOL_V0_2.md` | Historical first-increment specification (superseded by v0.3; kept as record) |
| `docs/threat_model/THREAT_MODEL.md` | Draft threat model v0.3 (threats T1–T12, assumptions, controls, status) |
| `docs/data_dictionary/DATA_DICTIONARY.md` | Telemetry, health report and evidence schema notes |
| `docs/literature/LITERATURE_MATRIX.csv` | Verified starting literature/standards matrix |
| `docs/decision_log/DECISION_LOG.md` | Decisions D-001… with rationale; append-only |
| `experiments/protocols/` | Experiment matrix E0–E12 and pre-registration statistical analysis plan |
| `experiments/reports/ADVERSARIAL_TEST_REPORT.md` | Generated software adversarial report (27 scenarios x 100 trials, synthetic data; not a proof or hardware result) |
| `experiments/run_manifests/` | Run manifest template |
| `configs/`, `data/`, `notebooks/`, `figures/`, `paper/` | Placeholders and data-governance notes for upcoming work |
| `src/pea/` | Assurance prototype: legacy MVP (`provenance`, `controller`) + protocol v0.3 (`keys`, `protocol`, `ledger`, `audit`, `gate`, `consumer`, `source`, `health`, `health_policy`, `telemetry`, `envelope`, `faults`, `stats`) + adversarial harness (`adversarial`) |
| `tests/`, `tests/vectors/` | 122 unit tests (3 optional Qiskit) and the frozen protocol v0.3 test vector |
| `run_demo.py`, `run_protocol_demo.py`, `run_adversarial_suite.py` | Legacy MVP demo, protocol v0.3 end-to-end demo (incl. health envelope fault cases), and repeatable adversarial suite |
| `tools/docx_to_md.py` | Regenerates the Markdown copies from the `.docx` sources |

## Quick start

Requires Python 3.11+. Core dependencies: `cryptography` (Ed25519 via OpenSSL), `cbor2` (deterministic CBOR). Qiskit is optional.

```powershell
# Windows PowerShell (from the repository root)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python -m unittest discover -s tests -v    # 122 tests; 3 Qiskit tests skipped unless [qiskit] installed
python run_demo.py                         # legacy MVP (HMAC, in-memory replay state)
python run_protocol_demo.py                # protocol v0.3 (health envelope, Ed25519, persistent ledger, fault + recovery)
python run_adversarial_suite.py            # 27 scenarios x 100 trials (~25 s, synthetic software only)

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

**Package 0.4.0: protocol v0.3 / health policy v0.3 software prototype (partial WP3/WP4/WP5)** — see `docs/protocol/EVIDENCE_PROTOCOL_V0_3.md`:

- **Health policy v0.3** (`src/pea/health_policy.py`, `telemetry.py`, `envelope.py`, `faults.py`, `stats.py`): an interpretable telemetry envelope (optical power, temperature, detector bias, ADC clipping, calibration age, clock/pulse status, approved configuration/calibration ids) plus demonstration RCT- and APT-style checks over bytes, aggregated into a frozen `HealthAssessment` (counts, statistic values vs cutoffs, envelope outcome, telemetry digest, ordered reason codes). Missing mandatory telemetry fails closed and is never imputed. A deterministic **synthetic/simulated fault generator** covers E0 and E2–E6 with explicit `SYNTHETIC`/`SIMULATED` labels. Envelope limits and RCT/APT parameters are **demonstration values** for synthetic data — not calibrated on the FONQP source, not an entropy assessment and not NIST SP 800-90B validation.
- **EvidenceRecord v0.3** (`src/pea/protocol.py`): strict 18-field schema (identity, configuration, calibration, firmware digest, job binding, payload digest, health summary, counter, policy version, key id), deterministic CBOR encoding (RFC 8949 §4.2), domain-separated `evidence_id`, strict decoding with canonical re-encode check, frozen reproducible test vector. The signed health digest binds the full v0.3 health report including the telemetry digest.
- **Ed25519 signatures** (`src/pea/keys.py`): fail-closed signing/verification via `cryptography`; key id derived from the public key; no custom cryptography. HMAC is no longer used by the v0.3 path.
- **Persistent freshness ledger** (`src/pea/ledger.py`): strict monotonic counter + consumed batch/evidence IDs in one JSON file, atomic write via temp-file fsync + `os.replace`, SHA-256 integrity checksum, strict validation, fail-closed on corruption. Replay is rejected within a session, after gate restart, after reset + self-check and after fault recovery. Simulated process-crash tests (`tests/test_restart_semantics.py`) show: crash before the atomic replace leaves the request unconsumed and retryable (stale temp file ignored); crash after the replace burns the batch and replay is denied; no double release in the tested model.
- **Fail-closed release gate** (`src/pea/gate.py`): explicit states `BOOT -> SELF_CHECK -> WAIT_REQUEST -> CAPTURE_BATCH -> CHECK_HEALTH -> VERIFY_EVIDENCE -> CHECK_FRESHNESS_AND_JOB -> RELEASE | DENY -> WAIT_REQUEST`; sticky `FAULT`; authorised `recover(token)`; configuration/calibration allow-lists; policy denial consumes no freshness state; reason-coded decisions.
- **Verified consumers** (`src/pea/consumer.py`): accept only `ApprovedRelease` objects and independently re-verify digest, length, signature, policy, health summary and job binding. `QiskitWorkflowConsumer` (optional `[qiskit]`, Qiskit >= 2.0) runs a deterministic `StatevectorSampler` circuit seeded from the verified digest — a workflow integration demonstration, not evidence of quantum or photonic randomness.
- **Repeatable adversarial harness** (`src/pea/adversarial.py`, `run_adversarial_suite.py`): 27 scenarios seeded with fresh synthetic batches, temporary ledgers and gates, covering replay (same gate, restart, reset, fault recovery, reused/stale counter), modification/substitution/signature/key attacks, cross-job reuse, health-policy spoof/downgrade and signed failed report, malformed inputs, unapproved config/calibration/policy, and consumer-boundary rejections. The packaged run (100 repetitions per scenario, seed 20261231) blocked 2,700/2,700 trials (overall 95% one-sided Clopper–Pearson lower bound 0.9989, per-scenario lower bound 0.9705); see `experiments/reports/ADVERSARIAL_TEST_REPORT.md`. This is finite software test evidence on synthetic data with test keys, not a formal proof or hardware result.
- **Append-only JSONL audit log** (`src/pea/audit.py`): decision metadata (IDs, reason codes, counters, policy/key ids); never keys, signatures or payload bytes.
- **Tests:** 122 unit tests covering keys, canonical encoding, frozen vector, tampering, substitution, cross-job reuse, replay across restart, health-report substitution, malformed input, fault injection, authorised/unauthorised recovery, audit hygiene, consumer re-verification, telemetry/envelope checks, RCT/APT demonstration checks, exact binomial statistics, every synthetic/simulated E0/E2–E6 fault variant, simulated crash/restart boundaries and adversarial-harness behaviour.

**Legacy MVP** (`src/pea/provenance.py`, `src/pea/controller.py`, 16 tests in `tests/test_pipeline.py`) is kept as the original baseline: HMAC-SHA-256 demo key, 7-field evidence, in-memory replay state. It is superseded by protocol v0.2/v0.3 and is not used by `run_protocol_demo.py`.

## What the software does NOT do or prove

- It does not generate, estimate or certify photonic/quantum randomness, min-entropy or NIST SP 800-90B compliance; all data is synthetic.
- Health checks are demonstration parameters on synthetic data: the envelope limits are arbitrary round numbers, the RCT/APT-style cutoffs assume 8 bits/byte uniform bytes (the APT uses sliding windows), and none of it is calibrated on source telemetry, an entropy assessment or held-out laboratory data. The batch thresholds of the legacy check remain demo-only.
- **No hardware root of trust:** signing key, gate and ledger are in the host process. The software gate cannot resist a malicious host, ledger rollback (the checksum is unkeyed), concurrent writers or memory/DMA tampering after verification. Invariant I8 (released bytes = verified bytes) is only partially addressed.
- **No guaranteed sudden-power-loss durability:** the ledger fsyncs the temporary file before `os.replace` but does not fsync the parent directory; the restart/crash tests model process death, not storage-device or filesystem failure. Crash-after-commit can burn a batch and may leave the `"released"` audit record missing or partial.
- Invariants I1–I8 are **tested in software only**; no SMT/SymbiYosys proofs or RTL exist yet, and no FPGA/SoC implementation exists.
- No key rotation/revocation procedure, runtime key-removal handling, audit tamper-evidence, secure key storage, timestamp/clock trust, or post-quantum signatures.
- Qiskit consumer counts come from a seeded statevector simulator, not quantum hardware. The consumer is stateless in this prototype: replay resistance applies to gate-mediated delivery, not to direct re-submission of a captured `ApprovedRelease`.
- The adversarial suite covers only its 27 listed software scenarios; it does not cover ledger rollback, audit tampering, malicious-host bypass, hardware/RTL faults or power-loss timing. Sample reordering/timing anomalies without a count change are not covered by the health policy.
- `run_demo.py` / `tests/test_pipeline.py` still demonstrate the legacy HMAC/in-memory MVP and should not be cited as protocol v0.3 properties.

## Twelve-month execution at a glance

Read `docs/plan/BEST_RESEARCH_PLAN.md` for the full plan. Summary: **WP0–WP8** across a gated 12-month track (M.Tech / first paper) with a software-only synthetic fallback if host-lab access or FPGA hardware is not confirmed by the Month-2 gate; an optional 18–24-month doctoral extension covers full physical validation and hardware evaluation. Current software status: WP3/WP4/WP5 **partial** (health envelope and synthetic fault scaffold, protocol and gate software paths, adversarial report and restart/crash semantics implemented; key lifecycle, audit tamper-evidence, calibration on real telemetry, hardware gate, formal proofs, pre-registration freeze and physical experiments outstanding).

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
