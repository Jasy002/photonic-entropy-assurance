# Evidence Protocol v0.2 — Implementation Specification (software prototype)

> **Historical record.** This v0.2 specification was superseded on 31 December 2026 by
> [`EVIDENCE_PROTOCOL_V0_3.md`](EVIDENCE_PROTOCOL_V0_3.md), which adds the v0.3 health policy (telemetry envelope and
> demonstration RCT/APT checks), bumps the evidence/key/signing domains to v0.3 and replaces the frozen test vector.
> The v0.2 code, vector and field semantics described below no longer exist in the working tree; keep this file
> only as the record of the first software increment. The ledger, gate, audit and consumer rules are carried over
> unchanged unless stated in the v0.3 document.

Status: **software prototype implemented** (31 December 2026) for WP4/WP5 of `docs/plan/BEST_RESEARCH_PLAN.md`.
Scope: synthetic test bytes only, research-grade, **not** a production security boundary and **not** a hardware
root of trust. Formal properties I1–I8 remain **unproved**; this document reports what is tested in software and what
is still assumed or deferred. See `docs/threat_model/THREAT_MODEL.md` for adversaries and residual risk.

| Item | Value |
|---|---|
| Schema version | `pea-evidence/0.2` |
| Package version | `0.2.0` (extra `[qiskit]` optional; `[dev]` for docs/tests) |
| Encoding | deterministic CBOR, RFC 8949 §4.2 (`cbor2.dumps(..., canonical=True)`) |
| Signature | Ed25519 (via `cryptography`, OpenSSL backend); 64 bytes |
| Hash | SHA-256 |
| Freshness | single-writer JSON ledger with SHA-256 integrity checksum, atomic replace |
| Source data | `SyntheticSource` **only** — no photonic source, no entropy estimation |
| Tests | 66 unit tests (`python -m unittest discover -s tests`); 3 Qiskit tests skipped unless `[qiskit]` installed |

The earlier 7-field HMAC MVP (`src/pea/provenance.py`, `src/pea/controller.py`, 16 tests in `tests/test_pipeline.py`)
is retained only as the historical MVP baseline. HMAC is a shared-secret MAC, not a signature, and is not used by
protocol v0.2.

---

## 1. Roles and trust boundary

```text
SyntheticSource (untrusted stand-in for photonic PPES)
   │  batch {batch_id, job_id, payload}
   ▼
Health check (host-side, demo-only thresholds) ──► HealthReport (counts, reasons, passed)
   │
   ▼
Evidence builder + signer (Ed25519 private key in process memory; demo/test custody only)
   │  EvidenceRecord + signature
   ▼
ReleaseGate  ──►  ApprovedRelease (immutable bytes + evidence + signature)  ──►  Consumer (re-verifies)
```

In this software prototype the host performs acquisition, health assessment, signing and gating in one process.
Consequently there is **no protection against a malicious host**; the trust boundary is a Python API boundary only.
Variant B (secure-element signing + hardware gate) and Variant C (in-gate signature verification) of the plan are
required before making host-adversary claims.

## 2. Canonical encoding profile

Records are encoded as deterministic CBOR maps with text-string keys. The profile is intentionally restricted:

- only maps, arrays, text strings, byte strings, unsigned/non-negative integers, booleans and null;
- no floating point, no tags, no indefinite-length items, no duplicate keys (the strict parser plus canonical
  re-encode check in §3.5 rejects anything that is not byte-identical to the canonical re-encoding);
- map keys sorted per RFC 8949 §4.2 (length-first, then bytewise lexicographic), as produced by `cbor2`'s
  `canonical=True` mode.

A frozen test vector fixes the exact bytes: `tests/vectors/evidence_v0_2_vector.json` (deterministic TEST-ONLY key
`bytes(range(32))`, `SyntheticSource(seed=12345)`, batch 2048 bytes, `job-vector-001`, counter 7). The test
`FrozenVectorTests` reproduces payload digest, health counts, `evidence_id`, canonical CBOR, signing message and
signature **byte-for-byte**. Any change to encoding or field semantics must bump the schema version and replace the
vector deliberately.

## 3. EvidenceRecord v0.2

### 3.1 Fields

| Field | Type | Constraint / meaning |
|---|---|---|
| `schema_version` | text | must equal `"pea-evidence/0.2"` |
| `evidence_id` | bytes(16) | first 16 bytes of `SHA-256("pea-evidence-id-v0.2\x00" ‖ CBOR(body without evidence_id))` |
| `source_id` | text | non-empty approved source identifier |
| `acquisition_id` | text | non-empty acquisition instance |
| `configuration_id` | text | non-empty; gate can require membership in an approved set |
| `calibration_id` | text | non-empty; gate can require membership in an approved set |
| `controller_id` | text | non-empty controller identifier |
| `firmware_digest` | bytes(32) | measured firmware/bitstream identity (supplied by caller; not measured by this code) |
| `batch_id` | text | non-empty; copied from the batch and equal at the gate |
| `job_id` | text | non-empty; consumer job binding, checked against the expected job |
| `sample_count` | uint | `len(payload)` at build time; checked against payload length at the gate |
| `payload_digest` | bytes(32) | `SHA-256(payload)` exactly as released |
| `raw_digest` | bytes(32) or null | optional raw-sample digest; `build_evidence_record` defaults to `None` |
| `health.passed` | bool | must be `true` for release |
| `health.policy_id` | text | non-empty; must equal the gate's approved health policy id |
| `health.report_digest` | bytes(32) | digest of the full `HealthReport` (§3.2) |
| `counter` | uint | positive; strictly greater than the last consumed counter |
| `timestamp` | uint or null | optional non-negative integer; supplementary only — clock trust is not established and builders default to `None` |
| `policy_version` | text | non-empty; must equal the gate's approved policy version |
| `key_id` | text | 16 lowercase hex chars; see §3.3 |

Strict parsing (`evidence_from_map`) requires the exact field set (missing or extra fields raise `ProtocolError`)
and exact types; booleans are not accepted as integers; integers are not accepted as booleans.

### 3.2 Health summary binding

`assess_batch(payload)` returns a frozen `HealthReport`:

- `passed: bool`, `reasons: tuple[str, ...]`;
- signed **integer counts**: `sample_count`, `unique_count`, `saturation_count`, `repeated_adjacent_count`;
- derived floats for display only: `unique_fraction`, `saturation_fraction`, `repeated_adjacent_fraction`.

The signature covers the summary, not the floats:

```text
report_digest = SHA-256(CBOR_canonical({
  "policy_id": <health policy id, default "pea-health-demo-v1">,
  "passed": <bool>,
  "sample_count": <uint>,
  "unique_count": <uint>,
  "saturation_count": <uint>,
  "repeated_adjacent_count": <uint>,
  "reasons": [<text>, ...]
}))
```

The gate is given the full `HealthReport` independently of the evidence: it recomputes `report_digest` and compares
it to the signed digest (constant-time), requires `report.passed is True` and `evidence.health.passed is True`,
and requires `health.policy_id` to match the approved id. A host that substitutes a different report or merely
asserts PASS is therefore rejected. **The health thresholds remain demo-only** (`sample_count >= 128`,
byte diversity `>= 0.20`, extreme-byte fraction `<= 0.05`, adjacent repeats `<= 0.10`); they are not derived from
photonic telemetry and say nothing about entropy.

### 3.3 Keys and signatures

- Public key: raw 32-byte Ed25519 public key from `cryptography`; private key: 32 raw bytes, PKCS#8 PEM supported
  with optional password for fixtures.
- `key_id = SHA-256("pea-key-id-v0.2\x00" ‖ raw_public_key).hex()[:16]`.
- Signing message: `b"pea-evidence-v0.2\x00" ‖ SHA-256(CBOR_canonical(record_map_including_evidence_id))`.
- `signature = Ed25519_sign(private_key, signing_message)` (deterministic, 64 bytes).
- Verification returns `False` (never raises) for wrong type, wrong length, wrong key id, wrong key or bad
  signature. Ed25519 signing/verification is delegated to `cryptography`; no custom cryptographic primitive is
  implemented in this repository.

Key custody in this prototype is **in-process memory only**. `Signer.private_bytes()`/`to_pem()` exist for test
fixtures and must not be used to store production keys. `.gitignore` excludes key/secret patterns; the frozen
vector key is a public TEST-ONLY key.

### 3.4 Construction and signing API (`src/pea/protocol.py`)

| Function / class | Purpose |
|---|---|
| `EvidenceContext` | approved identity fields supplied by the caller: `source_id`, `acquisition_id`, `configuration_id`, `calibration_id`, `controller_id`, `firmware_digest`, `policy_version` |
| `build_evidence_record(batch, health_report, counter, context, key_id, *, timestamp=None, raw_digest=None, health_policy_id=...)` | copies payload length and SHA-256 into a record; computes `evidence_id`; does **not** sign and does **not** approve anything |
| `canonical_record_bytes(record)` / `evidence_to_map(record)` | canonical CBOR bytes / map form |
| `sign_record(record, signer)` | requires `record.key_id == signer.key_id`; returns 64-byte signature |
| `verify_record(record, signature, verifier)` | fail-closed `bool` check |
| `decode_canonical_record_bytes(data)` | strict decode; recomputes `evidence_id`; requires byte-identical canonical re-encoding |

### 3.5 Decoding rules

`decode_canonical_record_bytes(data)`:

1. `data` must be `bytes`/`bytearray`; CBOR decode errors become `ProtocolError`;
2. `evidence_from_map` validates exact keys, types and constraints and recomputes `evidence_id`;
3. re-encoding the parsed record must equal the input bytes exactly (rejects non-canonical key order, duplicate
   keys, trailing bytes and alternative encodings of the same values).

## 4. Freshness ledger (`src/pea/ledger.py`)

State is one JSON document at a caller-chosen path (not in Git; tests/demo use a temporary directory):

```json
{
  "payload": {
    "version": "pea-ledger/0.1",
    "last_counter": 0,
    "consumed_batch_ids": [],
    "consumed_evidence_ids": []
  },
  "integrity_sha256": "<hex SHA-256 of sorted compact JSON of payload>"
}
```

- **Atomic write:** temp file in the same directory → `flush` + `os.fsync` → `os.replace`.
- **Strict load:** exact document/payload key sets, version check, non-negative integer counter, non-empty unique
  batch ids, 32-hex-character unique evidence ids, integrity checksum verification; in-memory state is committed
  only after full validation.
- **Freshness predicate:** `counter > last_counter`, `batch_id` not consumed, `evidence_id_hex` not consumed.
  `commit` re-checks freshness under a re-entrant lock, writes atomically, then updates memory. A failed write
  leaves memory and disk unchanged (a later valid batch with the same counter is still possible after recovery).
- **Fail-closed:** missing ledger with `create_if_missing=False`, unreadable file, malformed JSON, schema mismatch,
  integrity mismatch or write failure raises `LedgerError`. The gate maps ledger failures to sticky `FAULT`.

**Limits (must be stated in any claim):** the integrity field is an unkeyed SHA-256 checksum, not a MAC. An
adversary with write access to the ledger file can rewrite the document *and* its checksum, rolling state back
(e.g. restoring an earlier copy of the whole file). The lock covers one in-process `FreshnessLedger` instance
only; concurrent processes sharing a file are not coordinated. Persistent counters in protected non-volatile
storage, anti-rollback hardware and a hardware root of trust are Variant B/C requirements (WP6).

## 5. Release gate (`src/pea/gate.py`)

### 5.1 Constructor

`ReleaseGate(verifier, ledger, *, approved_policy_version, approved_health_policy_id="pea-health-demo-v1",
approved_configuration_ids=None, approved_calibration_ids=None, gate_id="pea-gate-001", recovery_token=None,
audit_logger=None)`

The gate starts in `BOOT`. An `AuditLogger(None)` is a no-op logger. `approved_configuration_ids` /
`approved_calibration_ids` are optional allow-lists; when `None` those checks are skipped. `recovery_token` is
software demo custody only.

### 5.2 States and transitions

```text
BOOT ──self_check()──► SELF_CHECK ──ok──► WAIT_REQUEST
                                  └─fail─► FAULT
WAIT_REQUEST ──authorize()──► CAPTURE_BATCH → CHECK_HEALTH → VERIFY_EVIDENCE
                                                → CHECK_FRESHNESS_AND_JOB → RELEASE → WAIT_REQUEST
                                                                         └─any reason─► DENY → WAIT_REQUEST
FAULT ──authorize()/self_check()/reset()──► stays FAULT (requests denied "gate_faulted")
FAULT ──recover(token)──► RECOVER ──ok──► WAIT_REQUEST ;  └─fail─► FAULT
```

- `self_check()` is explicit: any `authorize` before a successful `self_check` is denied with
  `self_check_required`; it reloads the ledger and checks policy configuration and key presence. Audit write
  failure during self-check latches `FAULT`.
- `reset()` returns to `BOOT` (so `self_check()` must run again) and is ignored in `FAULT`.
- `recover(token)` works **only** from `FAULT`, compares `token` with `recovery_token` in constant time (if no
  token was configured, recovery is impossible), reloads the ledger, and returns to `WAIT_REQUEST` on success.
  `Decision.state` / `gate.state` is the post-call state; `DENY` and `RELEASE` are transient internal states.
- **Sticky FAULT:** a ledger commit failure, an unexpected internal exception or an audit-log write failure during
  a decision latches `FAULT`; all subsequent requests are denied until an authorised recovery succeeds. A faulted
  gate refuses `self_check()`.

### 5.3 Request evaluation and reason codes

All checks run fail-closed and all applicable reasons are collected (no short-circuit that could hide details):

| Stage | Checks | Reason codes |
|---|---|---|
| request shape | batch has `bytes` payload, non-empty `batch_id` and `job_id`; `expected_job_id` non-empty text; evidence is an `EvidenceRecord` | `malformed_batch_or_job`, `malformed_evidence` |
| health | report is a `HealthReport`; `report.passed is True`; recomputed `report_digest` equals signed digest; policy id equals approved id; `evidence.health.passed is True` | `malformed_health_report`, `health_check_failed`, `health_report_digest_mismatch`, `health_policy_mismatch`, `evidence_reports_health_failure` |
| authentication and binding | Ed25519 signature over the canonical record; `evidence.batch_id == batch.batch_id`; `evidence.job_id == batch.job_id == expected_job_id`; `evidence.policy_version == approved_policy_version`; `SHA-256(payload) == evidence.payload_digest`; `len(payload) == sample_count`; config/calibration in allow-lists when configured | `invalid_evidence_authentication`, `batch_id_mismatch`, `job_id_mismatch`, `policy_version_mismatch`, `payload_digest_mismatch`, `sample_count_mismatch`, `configuration_not_approved`, `calibration_not_approved` |
| freshness | ledger predicate for counter, batch id, evidence id (read-only) | `stale_or_replayed_counter`, `replayed_batch_id`, `replayed_evidence_id` |
| release | persist ledger commit, then construct `ApprovedRelease` | `ledger_commit_failed` (FAULT), `release_construction_failed` (FAULT) |
| lifecycle | pre-conditions, unexpected errors, audit failure | `gate_faulted`, `self_check_required`, `internal_error` (FAULT), `audit_log_failed` (FAULT) |

A policy denial consumes **no** freshness state: the same valid request can be accepted later (for example after
a wrong-job attempt), and a denied tampered batch does not advance `last_counter`. If the gate crashes after the
ledger commit but before the consumer receives the release, the batch is burned rather than reused (fail-safe).

### 5.4 ApprovedRelease

`ApprovedRelease(payload: bytes, evidence: EvidenceRecord, signature: bytes(64), gate_id: non-empty text)` is an
immutable value object. It is minted only in the `RELEASE` step of the gate and returned in
`Decision(accepted=True, reasons=(), state=WAIT_REQUEST, release=...)`; denied decisions carry `release=None`.
The payload is an immutable `bytes` copy. **This is a Python object boundary, not a memory-protection
boundary**: the gate does not own a DMA buffer and cannot prevent an out-of-scope hardware agent from changing
memory. Invariant I8 (released bytes = verified bytes) is therefore only partially addressed (§7).

## 6. Consumers and audit

### 6.1 Consumers (`src/pea/consumer.py`)

- `VerifiedWorkflowConsumer.verify_release(release, expected_job_id=None)` accepts only an `ApprovedRelease`,
  then independently re-checks: evidence type, payload is bytes, `SHA-256(payload)` equals signed `payload_digest`,
  payload length equals `sample_count`, (`release.signature`, `evidence`) verifies under the consumer's own
  `Verifier`, `policy_version`, `health.policy_id`, `health.passed is True`, and (if given) `job_id`. Consumer
  reason codes: `invalid_release_object`, `malformed_evidence`, `malformed_payload`, `payload_digest_mismatch`,
  `sample_count_mismatch`, `invalid_evidence_authentication`, `policy_version_mismatch`,
  `health_policy_mismatch`, `health_not_passed`, `job_id_mismatch`. `submit()` returns `REJECTED` with reasons or
  calls `_consume`; anything that is not an `ApprovedRelease` (including raw payloads, evidence records, dicts)
  is rejected.
- `MockVerifiedConsumer` returns submission metadata for pipelines without Qiskit.
- `QiskitWorkflowConsumer` (optional extra `[qiskit]`, `qiskit>=2.0`) requires a verified release, derives a
  simulator seed from `SHA-256("pea-qiskit-seed-v0.2\x00" ‖ payload_digest)[:8]`, builds a `num_qubits`-qubit
  circuit (default 3; H on each qubit, `RZ` angle `payload[i] / 256 × 2π`, cnot chain, measurement), and runs
  `StatevectorSampler(seed=seed).run([circuit], shots=shots)` (default 1024 shots). Same release → same counts
  (tested). **This is a simulator workflow demonstration, not a QRNG, not a quantum processor, and not evidence of
  quantum or photonic entropy.** Qiskit 2.6.3 on Python 3.15.2 was used for local verification.

### 6.2 Audit log (`src/pea/audit.py`)

`AuditLogger(path)` appends one JSON object per line with `event`, UTC timestamp (`utc_time`) and fields such as
`gate_id`, reason codes, `evidence_id`, `batch_id`, `job_id`, `counter`, `policy_version`, `key_id`, `last_counter`.
It records no signature, key material or payload bytes (tested). Default `None` path is a no-op. The log is
**not** tamper-evident: it is not hash-chained, not anchored externally and not write-protected; a failure to
append during a decision latches `FAULT`.

## 7. Invariants and verification status

| ID | Property (plan §3.4) | Software implementation | Status in this prototype |
|---|---|---|---|
| I1 | release → health passed ∧ envelope passed | `CHECK_HEALTH` rejects failed report/policy/digest mismatch; `evidence.health.passed` must be true | **Tested in software**; no envelope exists (demo checks only); RTL/formal pending |
| I2 | release → valid evidence signature | Ed25519 verify fail-closed; untrusted key rejected; malformed signature never raises | **Tested in software**; assumption: `cryptography`/OpenSSL Ed25519 correctness and key secrecy; formal contract pending |
| I3 | release → digest matches | payload SHA-256 and length compared in constant time; consumer re-checks | **Tested in software**; hardware buffer ownership not addressed |
| I4 | release → job binding | evidence job equals batch job and expected job | **Tested in software**; RTL formal pending |
| I5 | consumed counter/evidence is never accepted again | strict counter + consumed batch/evidence IDs in a persisted JSON ledger; survives gate restart | **Tested in software for one host/process and restarts**; not rollback-resistant against a host that can rewrite ledger + checksum; not multi-process safe |
| I6 | after reset, no release before self-test and state recovery | `reset()` → `BOOT`; `authorize` before `self_check` denied; corrupt ledger at boot → `FAULT`; recovery requires token; repaired state required | **Tested in software**; power-loss/RTL semantics pending |
| I7 | fault state blocks output until authorised recovery | sticky `FAULT` on commit failure, internal error, audit failure; `recover` only from `FAULT` with token and valid ledger | **Tested in software** (fault injection via mocks); RTL formal pending |
| I8 | released bytes = bytes covered by verified digest | payload copied to immutable `bytes`; digest verified in gate and re-verified by consumer | **Partial only**; no TOCTOU-safe buffer ownership or DMA protection — requires Variant B/C hardware (WP6) |

Nothing in this table is a formal proof. Machine-checked properties on RTL (SymbiYosys/SMT) remain WP6 and must
be reported separately from tests, as required by the plan. The Qiskit and software gate are not hardware.

## 8. Tests and traceability

Run (from the repository root; Python 3.11+):

```bash
python -m pip install -e ".[dev]"        # includes cryptography, cbor2, python-docx, pytest
python -m unittest discover -s tests -v  # 66 tests; Qiskit tests skipped unless installed
python -m pip install -e ".[qiskit]"     # optional: enables QiskitWorkflowConsumer tests
python run_demo.py                       # legacy MVP demo (HMAC, in-memory state)
python run_protocol_demo.py              # protocol v0.2 demo (Ed25519, persistent ledger, fault/recovery)
```

Test files: `tests/test_pipeline.py` (legacy MVP, 16), `tests/test_protocol.py` (keys, canonical CBOR,
tamper/signature/parsing, frozen vector), `tests/test_gate.py` (lifecycle, binding, health, freshness, faults,
recovery, audit), `tests/test_consumer.py` (mock + optional Qiskit). Test names are the evidence for the status
column in §7 and for `T5, T6, T7, T10, T11, T12` in the threat model; see also the coverage column updates in
`experiments/protocols/EXPERIMENT_MATRIX.md`.

## 9. Declared limitations (residual risk)

1. **No physical source, no entropy claim.** All payloads are deterministic synthetic bytes; health checks are
   demo thresholds and not RCT/APT, min-entropy estimation or NIST SP 800-90B validation.
2. **Host is trusted in this software variant.** Signing key lives in process memory; a malicious host can sign
   arbitrary evidence. Host-adversary claims require Variant B/C.
3. **Ledger rollback and concurrency.** Plain SHA-256 checksum, single-writer, no anti-rollback storage. A host
   with file-write access can roll back state. Do not present I5 as a hardware-backed guarantee.
4. **TOCTOU / I8** is not enforced at a hardware data boundary; only a Python immutable-bytes contract exists.
5. **Clock trust** is not established; `timestamp` is optional/supplementary and defaults to `None`.
6. **Key management** (rotation, revocation beyond `key_id`, secure storage, post-quantum migration) is not
   implemented; `sign_record` refuses a key-id mismatch, nothing more.
7. **Audit log** is append-only by convention, not tamper-evident or fsync'd on every append; a single logger
   instance is not a durable forensic store.
8. **Qiskit consumer** demonstrates workflow integration on the `StatevectorSampler` simulator only; counts are
   seeded from the (synthetic) payload digest and are not random or quantum.
9. **Formal verification** (I1–I8) and FPGA/SoC implementation are not started; the plan's gates G3–G4 still apply.

## 10. Next steps (plan WP4–WP6)

1. Replace demo health checks with the calibrated telemetry envelope and RCT/APT on development sessions (WP3);
   bump health policy id with any threshold change.
2. Build the Variant B boundary: protected key + hardware/SoC gate that owns the payload buffer and enforces
   commit-then-release semantics; define the reset/power-loss model. Only then revisit I5–I8 as hardware claims.
3. Implement RTL release-gate FSM and run SymbiYosys/SMT checks for I1–I4, I6, I7; report proved vs assumed vs
   tested separately in `docs/` and the experiment manifests.
4. Add a lab-run mode: signed manifests per session, key in a file/environment secret or secure element (never
   committed), rotation/revocation procedure, and audit export for the pre-registered evaluation.
5. Freeze this specification with the pre-registration record before any held-out data collection.
