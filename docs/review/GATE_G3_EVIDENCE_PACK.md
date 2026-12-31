# Gate G3 Evidence Pack and Claim Register

| Field | Value |
|---|---|
| Purpose | Evidence pack for Gate **G3** review (end of Month 5 in `docs/plan/BEST_RESEARCH_PLAN.md`) and claim/evidence register for the software prototype |
| Status | **Assembled for review — Gate G3 is NOT closed; reviewer sign-off pending** |
| Prepared | 31 December 2026 |
| Evidence baseline | Package `0.6.0`, wire protocol v0.3 (`pea-evidence/0.3`), commit `a995a1d` (which includes test-only fix `5338d6d` on top of the 0.6.0 feature commit `0a54e6c`) |
| Scope of evidence | **Software-only on deterministic synthetic bytes**, TEST-ONLY keys, local files, trusted host. No physical, hardware, RTL, formal-proof or entropy evidence exists |
| Reviewer | _to be assigned_ |
| Related | `docs/status/IMPLEMENTATION_STATUS.md`, `docs/protocol/EVIDENCE_PROTOCOL_V0_3.md`, `docs/threat_model/THREAT_MODEL.md`, `experiments/reports/ADVERSARIAL_TEST_REPORT.md`, `experiments/protocols/EXPERIMENT_MATRIX.md`, `docs/plan/PREREGISTRATION_DRAFT.md`, `docs/decision_log/DECISION_LOG.md` |

---

## 1. Gate G3 criterion and what is being reviewed

Plan v2 (`docs/plan/BEST_RESEARCH_PLAN.md` §6 WP4 exit criterion, §7.1 Month 5 gate):

> **G3 (end M5):** all tested replay/substitution/cross-job attacks denied; restart semantics defined.

This pack gives a reviewer the evidence needed to decide whether that criterion is met **for the software-only
prototype on synthetic data** and whether the listed residual risks are acceptable for a software-only milestone
before WP6 (hardware gate / formal properties) work is planned. It is a review input, not a sign-off and not a
security certification. Nothing in this pack establishes a physical, hardware, formal-proof, entropy or novelty
result.

Review outcome requested (section 8): accept / accept with conditions / not accepted, recorded in
`docs/decision_log/DECISION_LOG.md`.

---

## 2. Evidence index

| Artefact | Path | What it supports |
|---|---|---|
| Implemented protocol / health policy specification | `docs/protocol/EVIDENCE_PROTOCOL_V0_3.md` | Wire format v0.3, canonical CBOR, Ed25519, key registry, checkpoints, ledger, gate state machine/reasons, restart semantics (§5.1), adversarial harness (§5.2), invariants I1–I8 status (§7), declared limitations (§9) |
| Threat model | `docs/threat_model/THREAT_MODEL.md` | Assets, adversary capabilities, assumptions, threats T1–T13 with controls/tests/status, permitted claims (§5) |
| Experiment matrix | `experiments/protocols/EXPERIMENT_MATRIX.md` | E0–E12 coverage status and software-vs-physical labels |
| Adversarial report (human) and data (machine) | `experiments/reports/ADVERSARIAL_TEST_REPORT.md`, `experiments/reports/adversarial_suite_seed20261231.json` | 35 scenarios x 100 repetitions, seed 20261231, package 0.6.0: 3,500/3,500 blocked, overall 95% one-sided Clopper–Pearson lower bound 0.9991, per-scenario 0.9705, observed reason codes and invariants |
| Implementation | `src/pea/` (`keys`, `protocol`, `telemetry`, `envelope`, `health_policy`, `stats`, `faults`, `ledger`, `audit`, `keyring`, `checkpoint`, `keycustody`, `gate`, `consumer`, `adversarial`, `source`; legacy MVP `provenance`, `controller`, `health`) | The code under test |
| Test suite | `tests/` (11 files, 174 tests; see section 6) | Unit/integration evidence for each claim |
| Operator CLI and demo | `run_audit_checkpoint.py`, `run_protocol_demo.py` | End-to-end demonstration incl. anchor rollback and recovery (section [11]) |
| Verification record | `docs/status/IMPLEMENTATION_STATUS.md` §5 | Commands, results, CI run identifiers and known exceptions |
| Decision record | `docs/decision_log/DECISION_LOG.md` D-001…D-023 | Why each scope/design decision was taken (D-019 pre-registration/G3 pack; D-020 WP1 literature matrix expansion, D-021 WP1 clause-level notes/novelty memo draft, D-022 WP1 related-work reads/novelty memo v0.2 and D-023 WP1 audit-log prior-art reads/novelty memo v0.3, not G3 evidence) |
| Pre-registration draft | `docs/plan/PREREGISTRATION_DRAFT.md` | Unfrozen registration draft for future held-out evaluation (not evidence for G3) |

Frozen reference vector: `tests/vectors/evidence_v0_3_vector.json` (unchanged since package 0.3.0; reproduced
byte-for-byte by `tests/test_protocol.py`).

---

## 3. Claim register — permitted software claims (at G3 / package 0.6.0)

Each claim is limited to the evidence column and must always carry its stated limits when cited. Claim IDs
`K-01`…`K-12` are internal to this pack.

| ID | Claim (permitted wording, software-only scope) | Primary evidence | Limits that must be stated |
|---|---|---|---|
| **K-01** | With TEST-ONLY Ed25519 keys on synthetic data, the software verifies canonical-CBOR v0.3 `EvidenceRecord`s fail-closed: modified payload bytes, truncated payloads, modified signed fields, tampered signatures, untrusted keys, substituted health reports, malformed signature/evidence/report/batch inputs and unapproved configuration/calibration/policy versions were rejected without crashing in every packaged adversarial trial. | E8/E9/E10/E12 scenarios (100/100 each) in `experiments/reports/ADVERSARIAL_TEST_REPORT.md`; `tests/test_protocol.py` (15), `tests/test_gate.py` (23), `tests/test_consumer.py` (12); protocol §3–§4. | Software only; TEST-ONLY keys; synthetic data; no entropy claim; digital signatures via `cryptography`/OpenSSL Ed25519 (correctness assumed); not physical fault injection. |
| **K-02** | In the local single-writer JSON ledger model, the gate denied replay on the same gate, after gate restart, after reset + self-check, after fault recovery, with a reused counter or a stale lower counter (E7, 100/100 each), and policy/key-lifecycle denials consumed no freshness state in the tested scenarios. | E7 scenarios and denial invariants in the report; `tests/test_gate.py`, `tests/test_restart_semantics.py` (8); ledger spec protocol §5. | Single-writer, single-process local file; ledger checksum is unkeyed; rollback is detectable only relative to a configured signed checkpoint and not to the anchored state itself; no hardware anti-rollback or guaranteed power-loss durability. |
| **K-03** | The gate binds batch, evidence and request to the requested job and the consumer independently re-verifies evidence, payload digest and job (via `Verifier` or shared `KeyRegistry`); wrong-job batches, tampered releases, wrong-job releases, revoked-key releases and non-release objects were rejected in every packaged trial (E9/E8/E12, 100/100 each). | E9 scenarios, `E8_consumer_rejects_tampered_release`, `E9_consumer_rejects_wrong_job`, `E12_consumer_rejects_*`; `tests/test_consumer.py`; protocol §6. | The consumer is stateless by design: direct re-submission of a captured `ApprovedRelease` object is **not** prevented; the Qiskit consumer is a seeded `StatevectorSampler` simulator on synthetic bytes, not quantum hardware or a real workflow. |
| **K-04** | `ReleaseGate` is an explicit fail-closed state machine (`BOOT -> SELF_CHECK -> WAIT_REQUEST -> CAPTURE_BATCH -> CHECK_HEALTH -> VERIFY_EVIDENCE -> CHECK_FRESHNESS_AND_JOB -> RELEASE or DENY -> WAIT_REQUEST`) with sticky `FAULT`, token-authorised recovery, reason-coded decisions and policy/configuration/calibration allow-lists; release before `self_check`, on any failed check, or while faulted is denied; recovery requires a verifying audit chain, a valid key registry with at least one trusted key, a valid ledger and (when configured) a verifying checkpoint. | `tests/test_gate.py` (23), `tests/test_restart_semantics.py` (8), `tests/test_audit_anchor.py` (26); protocol §5, §7 (I1–I8 status); threat model §4. | In-process software under a trusted-host assumption; invariants are **tested in software only**, not formally proved; no RTL, hardware boundary, TOCTOU/buffer-ownership protection (I8 only partially addressed) or malicious-host resistance. |
| **K-05** | `KeyRegistry` stores Ed25519 **public** keys only with statuses `active` / `retired` / `revoked` / `removed`; active and retired keys verify, revoked keys are denied `key_revoked`, removed keys `key_unavailable`; rotation keeps retired keys verifying in-flight evidence; revocation and removal are terminal tombstones; optional persistence is atomic with an unkeyed checksum and reloads fail-closed at `self_check`/`recover`. | Five E12 key-lifecycle scenarios (100/100 each); `tests/test_key_lifecycle.py` (15); protocol §4.4; threat model T9/T13. | Software registry; unkeyed checksum; no keyring-file rollback detection (the signed checkpoint binds audit/ledger, not the keyring); runtime changes are visible via a shared registry object or after reload; no HSM/secure element/PKI/hardware-backed revocation or signed revocation list; private keys remain TEST-ONLY process/env/PEM material. |
| **K-06** | `AuditLogger` writes an append-only SHA-256 hash-chained JSONL log of canonical decision metadata (never keys, signatures or payload bytes); it detects edit/insert/delete/reorder/blank-line/partial-line/duplicate-key/missing-trailing-newline/sequence-or-hash mismatch on read and before append, and the gate faults (`audit_integrity_failure`) at `self_check`/`recover` on a tampered chain, refusing recovery until repaired. | `tests/test_audit_integrity.py` (10); `E11_tampered_audit_faults_gate` (100/100); protocol §6; threat model T13. | Unkeyed chain: a file writer can recompute it; single-writer and not fsync'd per append; completeness is not provable (a crash after ledger commit can omit the `"released"` event); tail truncation is detectable only against a configured signed checkpoint. |
| **K-07** | A checkpoint (`pea-audit-checkpoint/0.1`), signed by a separate Ed25519 key over a domain-separated canonical payload binding audit chain version, record count, head hash, UTC timestamp and optional ledger `last_counter` + integrity checksum, lets a configured gate detect audit tail truncation/rewriting and ledger rollback relative to the anchored position, ledger checksum divergence at the anchored counter, and missing/malformed/badly signed checkpoints; the gate faults (`audit_anchor_failure`) and refuses recovery until the original files are restored, after which token recovery succeeds. Audit appends and ledger advances beyond the anchor remain accepted. | `tests/test_audit_anchor.py` (26 tests, 1 POSIX-only); `E11_audit_checkpoint_blocks_audit_tail_tampering` and `E11_audit_checkpoint_blocks_ledger_rollback_and_forgery` (100/100 each); `run_protocol_demo.py` section [11]; protocol §4.5. | Local **software-signed** anchor file, opt-in at gate construction; the checkpoint key must be kept off the service host and the anchor file must not be rewritable by the adversary for the rollback argument to hold; an attacker able to replace the anchor together with the audit/ledger files, or holding the checkpoint key, is not detected; rollback to exactly the anchored state is indistinguishable; the anchor binds a point in time, not later records; no external timestamping, transparency log, HSM or hardware anti-rollback. |
| **K-08** | Software restart/reset/simulated-crash semantics are defined and tested: a crash before the atomic ledger replace leaves the old state and is retryable; a crash after the replace or after commit burns the batch, denies replay and returns no release; a handled ledger-write error latches `FAULT` and recovers on the old ledger; a checksum-failing ledger, tampered audit chain, partial audit tail, corrupt/missing keyring or failing configured checkpoint faults at boot until repaired plus recovery token; `reset()` returns to `BOOT` without modifying the ledger and requires `self_check`. | `tests/test_restart_semantics.py` (8), `tests/test_audit_integrity.py`, `tests/test_key_lifecycle.py`, `tests/test_audit_anchor.py`; protocol §5.1; threat model T11–T13. | Simulated process crash (Python exceptions at defined boundaries) in one process, not hardware power-loss timing; temp files are fsync'd before `os.replace` but the parent directory is not fsync'd; no atomic cross-file transaction; hardware reset timing remains WP6. |
| **K-09** | Health policy v0.3 deterministically computes a `HealthAssessment` from synthetic/simulated telemetry using a demonstration envelope (power, temperature, detector bias, ADC clipping, calibration age, clock/pulse status, approved IDs) and demonstration RCT/APT-style byte checks (assumed 8 bits/byte, sliding-window APT variant); the report digest is bound into the signed evidence; every declared E0/E2–E6 synthetic/simulated fault variant is accepted (E0) or rejected with its primary reason code (E2–E6) in unit tests. | `tests/test_health_policy.py` (33), `tests/test_stats.py` (9); protocol §2; experiment matrix E0/E2–E6; threat model permitted claims. | **Demonstration parameters only**, not calibrated on real telemetry; **not** NIST SP 800-90B validation and not a min-entropy/entropy claim; APT is a sliding-window variant, not the exact NIST procedure; envelope limits arbitrary; sample reordering/timing anomalies without a count change are not covered; all fault variants are synthetic/simulated, not physical. |
| **K-10** | Packaged seeded software adversarial run at package 0.6.0 (`--repetitions 100 --seed 20261231`, 35 scenarios): 3,500/3,500 trials blocked with the stated invariants holding; overall one-sided 95% Clopper–Pearson lower bound 0.9991444426913083 (0.9991); per-scenario lower bound 0.9704869503929601 (0.9705); all scenarios passed. | `experiments/reports/ADVERSARIAL_TEST_REPORT.md`, `experiments/reports/adversarial_suite_seed20261231.json`; `tests/test_adversarial.py` (7); protocol §5.2. | Finite seeded software trials on deterministic synthetic bytes with TEST-ONLY keys and local files; not a proof about arbitrary implementations/adversaries; not physical or hardware evidence; covers only the 35 listed scenarios; exploratory (pre-registration, seed used before any freeze); does not cover keyring rollback, rollback to the anchored state, a compromised checkpoint key, simultaneous anchor+data rewrite, malicious host, direct consumer replay, or hardware/power-loss faults. |
| **K-11** | `run_audit_checkpoint.py` (`create` and `verify` subcommands) creates and verifies checkpoints against the audit chain and ledger using keys supplied only via environment variables or PEM files; it prints a JSON summary without key material and exits 2 with an `ERROR:` line on failure; `keycustody` loaders enforce owner-only permissions (0600/0400) on POSIX for private keys, skip the check on Windows (ACLs not inspected), and never echo key material or passwords in error messages. | `tests/test_audit_anchor.py` `KeyCustodyTests` and `CheckpointCliTests` (incl. subprocess run, encrypted PEM, wrong password, missing/corrupt files); protocol §4.5. | Software-only operator key custody; no HSM/secure element; environment variables and PEM files are readable by a same-user or privileged attacker; no PKI; CLI is not a production key-management tool. |
| **K-12** | The repository CI workflow runs the unit suite on Python 3.11, 3.12 and 3.13 (`[dev]`) and a `qiskit-consumer` job; hosted CI passed all four jobs on `5338d6d` (run `53012098456`) and on the documentation commit `a995a1d` (run `53012275101`). Local test totals: **174 tests** — local venv with Qiskit: 174 OK, 1 skipped (POSIX-only); clean `[dev]`-only Windows venv: 174 OK, 4 skipped (3 Qiskit + 1 POSIX-only). | `docs/status/IMPLEMENTATION_STATUS.md` §4–§5; `.github/workflows/ci.yml`. | CI runs unit tests only (not the demos, the 3,500-trial report or the CLI subprocess on every version); Linux Ubuntu runners; no third-party security audit or independent reproduction; CI passes do not validate claim strength beyond the tests. |

---

## 4. Non-claims (must not be inferred from this pack)

- **No physical or hardware result:** no photonic source (FONQP), optical/electronic fault injection, FPGA/SoC,
  RTL, timing/latency measurement or power-loss test has been performed.
- **No entropy or randomness claim:** payloads are deterministic synthetic bytes; telemetry is synthetic/simulated;
  RCT/APT-style checks use demonstration parameters under an assumed 8 bits/byte and are not an entropy
  assessment; Qiskit counts come from a seeded simulator.
- **No formal proof:** I1–I8 are tested in software only; no SMT/SymbiYosys proof or RTL exists; I4/I8 hardware
  boundary and I5 persistence/durability are explicitly open.
- **No malicious-host, protected-key or full rollback resistance:** gate, keys, keyring, ledger, audit log and
  checkpoint are in the host process/filesystem; unkeyed checksums/chain can be recomputed by a file writer;
  checkpoint protection ends where the key/anchor file are exposed; keyring rollback is not covered; direct
  consumer replay of a captured `ApprovedRelease` is not prevented.
- **No guarantee of sudden-power-loss durability or cross-file atomicity** (no directory fsync, no atomic
  multi-file transaction, audit completeness gap at crash).
- **No novelty or IP clearance:** G1 is open; repository visibility (D-013) is not clearance; no priority claim.
- **No production readiness and no third-party audit.**

---

## 5. Residual risk register for G3

Disposition is for the reviewer; the column "Proposed" is the author's recommendation, not an acceptance.

| ID | Residual risk / gap | Current evidence or gap | Proposed disposition for software-only G3 | Reviewer disposition |
|---|---|---|---|---|
| R-G3-01 | Signing and checkpoint keys are software-only (process memory, env var or PEM file); no HSM/secure element/PKI. | `src/pea/keycustody.py`, `tests/test_audit_anchor.py`; threat model T9; protocol §9 items 2, 7. | Accept for software-only milestone; keep explicit in every claim; required before hardware/production claims. | _pending_ |
| R-G3-02 | Local files are writable by the host/adversary: ledger, keyring and audit checksums/chain are unkeyed; signed checkpoint detects audit/ledger rollback only relative to the anchored position and only if the key is off-host and the anchor is not rewritable; keyring rollback not covered; anchored-state rollback indistinguishable. | K-02, K-05, K-06, K-07 limits; threat model T13; protocol §4.5, §9 items 3, 7. | Accept with limits stated; follow-up: checkpoint key custody procedure / external anchoring before any hardware or deployment claim. | _pending_ |
| R-G3-03 | Trusted-host assumption: no protection against a malicious/compromised host, memory/DMA tampering, TOCTOU or buffer ownership (I8 partially addressed). | Plan §3.1, §3.4; protocol §7 (I8); threat model §2–§3. | Accept as out of scope for software-only G3; belongs to WP6 (I8 model) and explicit non-claims. | _pending_ |
| R-G3-04 | No RTL, formal/SMT proofs or cycle-accurate reset/power-loss model; invariants are software-tested only. | Protocol §7; plan WP6/G4 not started; threat model T11. | Accept as G4 work; no formal property may be cited as proved. | _pending_ |
| R-G3-05 | Power-loss durability and cross-file consistency not guaranteed (no parent-directory fsync; no multi-file transaction; audit `"released"` record may be missing after crash; simulated crashes only). | K-08 limits; protocol §5.1; `tests/test_restart_semantics.py`. | Accept with documented crash model; note as input to WP6 persistence design. | _pending_ |
| R-G3-06 | Health policy is a demonstration (arbitrary envelope limits, assumed 8 bits/byte, sliding-window APT variant) with no calibration, no held-out sessions, no entropy assessment; reordering/timing anomalies without count change not covered. | K-09 limits; protocol §2, §9 items 1, 6; experiment matrix E2–E6. | Accept: C1 is not claimed; Track S fallback / G2 decision pending; no entropy or detection claim. | _pending_ |
| R-G3-07 | Consumer is stateless (captured `ApprovedRelease` can be re-submitted directly); Qiskit consumer is a seeded simulator. | K-03 limits; protocol §6; threat model §5. | Accept as stated design limitation; direct-replay tracking is future work. | _pending_ |
| R-G3-08 | Single-writer/single-process assumptions; no multi-writer/concurrency control; POSIX private-key permission check only where supported (Windows ACLs not inspected). | Protocol §5, §9 items 3, 8; `tests/test_audit_anchor.py`. | Accept; document deployment assumptions; multi-writer rules are future WP4/WP5 work. | _pending_ |
| R-G3-09 | External dependencies and environment assumptions: `cryptography`/OpenSSL Ed25519 correctness, OS atomic `os.replace`/fsync semantics, `tempfile` behaviour, Python stdlib JSON/canonicalisation. | Protocol §3–§5; threat model §3; D-007, D-008. | Accept as stated assumptions; pinned dependencies/CI cover integration only. | _pending_ |
| R-G3-10 | G1 not cleared (prior art, patent, host-lab overlap); repository is public without lab data; no novelty claim. | `docs/decision_log/DECISION_LOG.md` D-013; status §9–§10; plan WP1. | Accept as an ongoing gate; no novelty/IP claim until G1. | _pending_ |

---

## 6. Verification snapshot (evidence baseline `0a54e6c` + `5338d6d`, 31 December 2026)

| Check | Command / source | Result |
|---|---|---|
| Full test suite, local venv (Python 3.15.2, Qiskit installed) | `python -m unittest discover -s tests` | **174 tests OK**, 1 skipped (POSIX-only) |
| Clean temporary venv, `[dev]` only (no Qiskit), Windows | `pip install -e ".[dev]"` then `python -m unittest discover -s tests` | **174 tests OK, 4 skipped** (3 Qiskit + 1 POSIX-only); `pea.__version__ == 0.6.0` |
| Hosted CI, Linux, 4 jobs (`test 3.11`, `test 3.12`, `test 3.13`, `qiskit-consumer`) | GitHub Actions run `53012098456` on `5338d6d`; docs commit `a995a1d` run `53012275101` | **success** (all jobs). Pre-fix status commits `b66413d`/`33c29bb` failed in one new POSIX-only test fixture (default-umask invalid PEM file refused by the permission check before parsing); fixed test-only in `5338d6d` (`os.chmod(..., 0o600)`), no library change. Hosted CI on `[dev]`: 174 tests, 3 skipped; Qiskit job: 0 skipped. |
| Adversarial report, packaged run | `python run_adversarial_suite.py --repetitions 100 --seed 20261231 --json experiments/reports/adversarial_suite_seed20261231.json --markdown experiments/reports/ADVERSARIAL_TEST_REPORT.md` | **35 scenarios, 3,500 trials, 3,500 blocked**, overall 95% LB 0.9991444426913083, per-scenario LB 0.9704869503929601, all passed; report records package 0.6.0, Python 3.15.2 |
| Adversarial smoke, clean `[dev]` venv, 10 repetitions | `python run_adversarial_suite.py --repetitions 10 --seed 20261231` | 350/350 blocked, overall 95% LB 0.9915, exit 0 |
| Demos | `python run_demo.py`; `python run_protocol_demo.py` | exit 0; 29 chained audit events verified; checkpoint section [11]: anchor over 29 events / ledger counter 5, 3-record rollback -> `FAULT`/`audit_anchor_failure`/`audit_rollback_detected`, restore -> `recover` succeeds |
| Compile + whitespace | `python -m compileall -q src run_demo.py run_protocol_demo.py run_adversarial_suite.py run_audit_checkpoint.py`; `git diff --check` | exit 0 / clean |

Test inventory (174 tests): `test_pipeline` 16, `test_protocol` 15, `test_gate` 23, `test_consumer` 12,
`test_health_policy` 33, `test_stats` 9, `test_restart_semantics` 8, `test_key_lifecycle` 15,
`test_audit_integrity` 10, `test_audit_anchor` 26, `test_adversarial` 7.

Scenario composition of the packaged report (all 100/100 blocked): E7 replay 6; E8 gate
modification/substitution 6; E10 health policy 3; E9 gate cross-job 2; malformed inputs 4; unapproved
config/calibration/policy 3; key lifecycle 5; audit tampering 1; signed-checkpoint rollback/forgery 2; consumer
scenarios 3 (tampered release, wrong job, non-release object); **total 35**. By the report's `Exp.` tag column
(a scenario can carry several tags, so these sum to more than 35): E7 6, E8 8, E9 3, E10 3, E11 3, E12 20. The
authoritative per-scenario tags, variants and reason codes are in `experiments/reports/ADVERSARIAL_TEST_REPORT.md`.

---

## 7. G3 review checklist

| # | Question | Evidence | Assessment |
|---|---|---|---|
| 1 | Are all tested replay, modification/substitution and cross-job attacks denied in the software model? | K-01, K-02, K-03, K-10; report 3,500/3,500 blocked; unit tests | **Met in software evidence on synthetic data** (finite trials; no physical/RTL) |
| 2 | Is the restart/reset/simulated-crash model defined and tested? | K-08; protocol §5.1; `tests/test_restart_semantics.py` | **Met for software model**; hardware timing/power-loss durability open (G4/WP6) |
| 3 | Is every claim traceable to an artefact and bounded by stated limits? | Section 3 claim register K-01…K-12; section 4 non-claims; threat model §5 | **Provided for reviewer check** |
| 4 | Are residual risks identified and explicitly accepted or rejected? | Section 5 (R-G3-01…R-G3-10) | **Pending reviewer** |
| 5 | Are key-management, audit-chain and checkpoint limits compatible with a software-only milestone? | K-05, K-06, K-07; R-G3-01, R-G3-02 | **Pending reviewer** |
| 6 | Is any physical/hardware/entropy/formal/novelty claim made that evidence does not support? | Section 4; threat model §5; status §10 | **None found in current-facing docs** (author check); reviewer to confirm |
| 7 | Is pre-registration required before any held-out evaluation? | `docs/plan/PREREGISTRATION_DRAFT.md` (unfrozen); plan §2, G5 | **Required**; draft exists, not frozen or timestamped |

---

## 8. Review outcome and sign-off

**Decision options (select one at review):**

- [ ] **Accepted for software-only G3 milestone** — criterion 1 met in the software/synthetic model; criterion 2
  met for the software restart model; residual risks R-G3-01…R-G3-10 accepted for a software-only milestone and
  carried into WP6 planning and future claim reviews.
- [ ] **Accepted with conditions** — conditions recorded below with owner and due date; G3 remains open until met.
- [ ] **Not accepted** — reasons and required changes recorded below.

| Field | Entry |
|---|---|
| Reviewer name / role | |
| Date (UTC) | |
| Outcome | |
| Conditions or required changes | |
| Residual risks accepted (IDs) / rejected (IDs) | |
| Decision-log entry reference | |
| Signature / record reference | |

**Non-blocking follow-ups suggested by this pack (not conditions unless the reviewer makes them so):**

1. Keep the checkpoint signing key off the service host and document the operator key-custody procedure
   (environment/PEM acquisition, rotation, storage) before any deployment or hardware claim.
2. Define an external/replicated anchoring step (e.g., published checkpoint digest) if audit/ledger rollback
   resistance beyond the local software anchor is to be claimed.
3. Freeze `PREREGISTRATION_DRAFT.md` on OSF/Zenodo (track P or S, numeric thresholds, sample sizes, fresh seeds)
   before any held-out data are collected, and record the G1/G2 decisions that select the track.
4. Carry R-G3-03/R-G3-04/R-G3-05 into WP6 planning: buffer ownership/TOCTOU (I8), fault-latch and reset
   properties (I6/I7), persistent counter durability (I5), and directory fsync/cross-file commit rules.
5. Add multi-writer/concurrency rules or keep the single-writer deployment assumption explicit.
