# Evidence Protocol v0.3 and Health Policy v0.3 — Implementation Specification (software prototype)

Status: **software prototype implemented** (31 December 2026) for WP3/WP4/WP5 of `docs/plan/BEST_RESEARCH_PLAN.md`.
Supersedes `docs/protocol/EVIDENCE_PROTOCOL_V0_2.md` as the authoritative specification; v0.2 remains in the
repository as the historical record of the first software increment. Package **0.5.0** adds a software-only
key-lifecycle registry (rotation, revocation, runtime key removal) and a hash-chained audit log verified at gate
startup/recovery; package **0.6.0** adds software-signed audit/ledger checkpoints (local anchor file, operator key
loading from environment/PEM, create/verify CLI) verified at gate startup/recovery. The signed wire protocol,
schema, domain strings, health policy and frozen vector remain **v0.3**.
Scope: synthetic test bytes and synthetic/simulated telemetry only, research-grade, **not** a production security
boundary and **not** a hardware root of trust. Formal properties I1–I8 remain **unproved**; this document reports
what is tested in software and what is still assumed or deferred. See `docs/threat_model/THREAT_MODEL.md` for
adversaries and residual risk.

| Item | Value |
|---|---|
| Evidence schema version | `pea-evidence/0.3` |
| Health policy id | `pea-health-envelope-v0.3` (report digest domain `pea-health-report-v0.3\x00`) |
| Telemetry schema version | `pea-telemetry/0.1` (map digest is SHA-256 over canonical CBOR, no domain prefix) |
| Envelope policy id (demonstration) | `pea-envelope-synthetic-v0.3` |
| Package version | `0.6.0` (extra `[qiskit]` optional; `[dev]` for docs/tests) |
| Encoding | deterministic CBOR, RFC 8949 §4.2 (`cbor2.dumps(..., canonical=True)`) |
| Signature | Ed25519 (via `cryptography`, OpenSSL backend); 64 bytes |
| Hash | SHA-256 |
| Freshness | single-writer JSON ledger with SHA-256 integrity checksum, atomic replace (unchanged from v0.2) |
| Key lifecycle (software) | `KeyRegistry` (`src/pea/keyring.py`), document `pea-keyring/0.1`; statuses `active` / `retired` / `revoked` / `removed`; optional atomic JSON persistence |
| Audit log (software) | hash-chained JSONL (`src/pea/audit.py`), document `pea-audit-chain/0.1`, unkeyed SHA-256 chain verified on read, `self_check` and `recover` |
| Audit/ledger checkpoint (software) | signed JSON anchor (`src/pea/checkpoint.py`), document `pea-audit-checkpoint/0.1`, Ed25519 signature over a domain-separated canonical payload binding audit count/head hash and ledger counter/checksum; optional gate anchor via `audit_anchor_path` + `audit_anchor_verifier` |
| Source data | `SyntheticSource` **only** — no photonic source, no entropy estimation |
| Tests | 174 unit tests (`python -m unittest discover -s tests`); 3 Qiskit tests skipped unless `[qiskit]` installed |

The earlier 7-field HMAC MVP (`src/pea/provenance.py`, `src/pea/controller.py`, 16 tests in `tests/test_pipeline.py`)
is retained only as the historical MVP baseline. HMAC is a shared-secret MAC, not a signature, and is not used by
protocol v0.3.

### Changes from v0.2

1. **Health policy v0.3** (`src/pea/health_policy.py`) replaces the demo-only `HealthReport` in the signed path:
   batch checks plus demonstration repetition count test (RCT) and adaptive proportion test (APT) plus an
   interpretable telemetry envelope. The old `pea.health.HealthReport`/`assess_batch` remain in the repository
   only as the legacy MVP check and as the batch-statistics helper used inside v0.3.
2. **Telemetry vector and envelope** (`src/pea/telemetry.py`, `src/pea/envelope.py`): per-batch synthetic
   telemetry with a canonical digest and a fail-closed envelope policy. Missing mandatory telemetry is FAIL, never
   imputed.
3. **Synthetic/simulated fault generator** (`src/pea/faults.py`): deterministic, labelled E0/E2–E6 cases for
   software evaluation of the health policy.
4. **Health binding changed:** the signed digest now covers the full v0.3 `HealthAssessment` (domain-separated),
   including the telemetry digest, envelope flags, demonstration RCT/APT statistics and reasons.
5. **Domain strings bumped to v0.3** for `evidence_id`, signing message, `key_id` and the Qiskit simulator seed,
   so v0.2 and v0.3 artefacts can never be confused. The frozen vector was replaced by
   `tests/vectors/evidence_v0_3_vector.json`.
6. Package version bumped to `0.3.0`. The gate, ledger, audit and consumer behaviour are otherwise as in v0.2
   (see §5–§6 and the v0.2 document for the unchanged low-level rules).
7. **Post-v0.3 software increment (package `0.4.0`, wire format unchanged):** adds the repeatable adversarial
   evaluation harness (`src/pea/adversarial.py`, `run_adversarial_suite.py`), its consolidated report
   (`experiments/reports/ADVERSARIAL_TEST_REPORT.md`) and explicit software restart/crash-boundary tests
   (`tests/test_restart_semantics.py`). Schema, domain strings, vector and gate/consumer rules are unchanged
   from v0.3; the protocol remains **v0.3**.
8. **Post-v0.3 key-lifecycle and audit increment (package `0.5.0`, wire format unchanged):** adds
   `src/pea/keyring.py` (`KeyRegistry`: register/rotate/revoke/remove, `active`/`retired`/`revoked`/`removed`
   status, optional atomic JSON persistence, lookup at every gate/consumer verification), live key-lifecycle
   methods on `ReleaseGate` (`rotate_key`, `revoke_key`, `remove_key`), registry support in
   `VerifiedWorkflowConsumer`, and a hash-chained audit log (`src/pea/audit.py`) verified by `AuditLogger.verify`
   and by the gate at `self_check`/`recover`. New tests: `tests/test_key_lifecycle.py`,
   `tests/test_audit_integrity.py`; the adversarial harness now has 33 scenarios (3,300 trials at 100 repetitions)
   including software key-lifecycle and audit-tamper cases. Schema, domain strings, vector, health policy and the
   freshness ledger format are unchanged; the protocol remains **v0.3**.
9. **Post-v0.3 signed-checkpoint increment (package `0.6.0`, wire format unchanged):** adds
   `src/pea/checkpoint.py` (document `pea-audit-checkpoint/0.1`: sign/verify/write/load a checkpoint over the audit
   chain position and optional ledger state; verify that the chain and ledger extend the anchor),
   `src/pea/keycustody.py` (load operator checkpoint keys from an environment variable or PEM file, never echoing
   key material), `run_audit_checkpoint.py` (`create`/`verify` CLI) and optional `audit_anchor_path` /
   `audit_anchor_verifier` on `ReleaseGate` (verified in `self_check`/`recover`; failure faults with
   `audit_anchor_failure`). A ledger `integrity_checksum` property exposes the loaded ledger checksum for anchoring.
   New tests: `tests/test_audit_anchor.py`; the adversarial harness now has 35 scenarios (3,500 trials at 100
   repetitions), adding audit tail-rollback/rewrite and ledger-rollback/checkpoint-forgery cases. The frozen vector
   and the signed wire format are unchanged; the protocol remains **v0.3**.

---

## 1. Roles and trust boundary

```text
SyntheticSource (untrusted stand-in for photonic PPES)  +  synthetic/simulated TelemetryVector
   │  batch {batch_id, job_id, payload}
   ▼
Health policy v0.3 (host-side, demonstration parameters) ──► HealthAssessment (counts, RCT/APT, envelope, reasons)
   │
   ▼
Evidence builder + signer (Ed25519 private key in process memory; demo/test custody only)
   │  EvidenceRecord v0.3 + signature
   ▼
ReleaseGate  ──►  ApprovedRelease (immutable bytes + evidence + signature)  ──►  Consumer (re-verifies)
```

In this software prototype the host performs acquisition, telemetry generation, health assessment, signing and
gating in one process. Consequently there is **no protection against a malicious host**: a host can fabricate
telemetry and health reports. The telemetry digest binds the telemetry *object* to the signed health report, but
it does not prove that the telemetry came from a sensor. Variant B (secure-element signing + hardware gate) and
Variant C (in-gate signature verification) of the plan are required before making host-adversary claims, and the
real telemetry channels and envelope limits must be supplied by the host laboratory (WP1/WP2).

## 2. Health policy v0.3 (`src/pea/health_policy.py`)

### 2.1 Telemetry vector (`src/pea/telemetry.py`)

A frozen `TelemetryVector` with schema `pea-telemetry/0.1`:

| Field | Type | Constraint |
|---|---|---|
| `session_id` | text | non-empty |
| `batch_id` | text | non-empty; cross-checked against the batch |
| `sample_count` | int | `>= 0`; cross-checked against payload length |
| `optical_power_dbm` | float or null | finite; ints are normalised to float |
| `temperature_c` | float or null | finite; ints normalised to float |
| `detector_bias_v` | float or null | finite; ints normalised to float |
| `adc_clipping_count` | int or null | `>= 0` |
| `clock_status` | enum text | `OK` / `LOST` / `UNKNOWN` |
| `pulse_status` | enum text | `OK` / `DEGRADED` / `UNKNOWN` |
| `configuration_id` | text | non-empty |
| `calibration_id` | text | non-empty |
| `calibration_age_s` | int or null | `>= 0` |
| `schema_version` | text | must equal `pea-telemetry/0.1` |

`None` means "not measured / unknown". The three physical readings are normalised to float so the canonical map is
stable; integers, booleans, non-finite floats and unknown enum values are rejected with `TelemetryError`.
`telemetry_digest = SHA-256(CBOR_canonical(map of the 13 fields))`. Floats are permitted **only** in this
telemetry map, not in evidence records or health-report bodies.

Not included in the vector (see `docs/data_dictionary/DATA_DICTIONARY.md`): `job_id` (bound separately in the
evidence record), `sample_rate_hz`, `firmware_digest` (in `EvidenceContext`), local/UTC timestamps. These stay
TBC until the host laboratory confirms what can be instrumented.

### 2.2 Envelope policy (`src/pea/envelope.py`)

`EnvelopePolicy` holds interpretable per-field limits and approved identifier sets. Bounds are **inclusive**.
`evaluate_envelope(telemetry, policy=SYNTHETIC_ENVELOPE_POLICY, *, expected_batch_id=None, expected_sample_count=None,
expected_configuration_id=None, expected_calibration_id=None)` returns an `EnvelopeResult(passed, reasons,
telemetry_digest, policy_id)` and never imputes a value. All failing checks are reported.

Reason codes:

- per reading: `<name>_missing` (value is `None`) or `<name>_out_of_range` for `optical_power_dbm`,
  `temperature_c`, `detector_bias_v`; `adc_clipping_missing` / `adc_clipping_exceeded`;
  `calibration_age_missing` / `calibration_age_exceeded`;
- status: `clock_not_ok` (`clock_status != "OK"`), `pulse_not_ok` (`pulse_status != "OK"`);
- identity: `configuration_not_approved`, `calibration_not_approved`;
- cross-checks: `telemetry_batch_id_mismatch`, `telemetry_sample_count_mismatch`,
  `telemetry_configuration_mismatch`, `telemetry_calibration_mismatch`.

`SYNTHETIC_ENVELOPE_POLICY` is a **demonstration** policy for the synthetic fault generator and has no physical
meaning: `policy_id="pea-envelope-synthetic-v0.3"`, optical power −12.0…−2.0 dBm, temperature 18.0…30.0 °C,
detector bias 2.8…3.4 V, `max_adc_clipping_count=0`, `max_calibration_age_s=7 days`, allowed configuration ids
`{"synthetic-config-001"}`, allowed calibration ids `{"synthetic-calibration-001"}`. It is **not calibrated on
FONQP telemetry** and must not be presented as a real source envelope. Policy construction validates ranges
(`low < high`, finite), non-negative integer limits and non-empty string identifier sets.

### 2.3 Demonstration RCT and APT

Defined for an **assumed** 8 bits per byte (uniform synthetic bytes) with per-test false-positive target
`alpha = 2^-20`; constants are exposed in `health_policy.py`:

- **RCT cutoff** (`rct_cutoff(alpha, assumed_h_bits)`): `1 + ceil(-log2(alpha) / H)` → **4** for the defaults.
  `rct_max_run(payload)` is the longest run of identical consecutive bytes; the check fails when
  `max_run >= cutoff`. A payload shorter than the cutoff is untestable and fails with
  `rct_insufficient_samples` (never passes trivially).
- **APT cutoff** (`apt_cutoff(window=1024, alpha, assumed_h_bits)`): the smallest integer `C` such that
  `P(Binomial(window, 2^-H) >= C) <= alpha` → **18** for the defaults. `apt_max_count(payload, window)` is the
  maximum, over all full windows of length `window`, of the count of the window's first byte inside that window.
  The check fails when `max_count >= cutoff`; a payload shorter than the window fails with
  `apt_insufficient_samples`.

`apt_cutoff` is evaluated with exact binomial tail sums (`src/pea/stats.py`, log-space terms, no SciPy).
**Claim boundary:** these are *RCT/APT-style demonstration checks for synthetic data*. They are not the exact
NIST SP 800-90B procedures (the APT uses every sliding window rather than non-overlapping windows, and the
cutoffs assume 8 bits/byte rather than being derived from a measured min-entropy assessment); no SP 800-90B
validation or entropy claim is made. A real source requires cutoffs derived from its entropy assessment and
envelope limits calibrated on laboratory development sessions.

### 2.4 `HealthAssessment` and reason codes

`assess_health(payload, telemetry, *, expected_batch_id, policy=SYNTHETIC_ENVELOPE_POLICY,
health_policy_id=HEALTH_POLICY_ID, rct_cutoff_value=DEFAULT_RCT_CUTOFF, apt_window=APT_WINDOW,
apt_cutoff_value=DEFAULT_APT_CUTOFF, expected_configuration_id=None, expected_calibration_id=None)` returns a
frozen `HealthAssessment`:

- identity/outcome: `policy_id`, `passed`, `batch_passed`, `envelope_passed`, `reasons` (tuple, ordered, deduplicated
  by construction), and `passed == (len(reasons) == 0)`;
- batch counts from `pea.health.assess_batch`: `sample_count`, `unique_count`, `saturation_count`,
  `repeated_adjacent_count`;
- RCT/APT: `rct_cutoff`, `rct_max_run`, `rct_passed`, `apt_window`, `apt_cutoff`, `apt_max_count`, `apt_passed`;
- envelope binding: `telemetry_digest` (32 bytes), `calibration_age_s` (int or null), `clock_status`,
  `pulse_status`.

Reasons aggregate from all stages (no short-circuit). Batch reasons are the legacy demo codes
`batch_too_small`, `empty_batch`, `low_byte_diversity_demo_check`, `high_extreme_byte_fraction_demo_check`,
`high_adjacent_repeat_fraction_demo_check`; then `rct_insufficient_samples` / `rct_failed`; then
`apt_insufficient_samples` / `apt_failed`; then the envelope codes listed in §2.2. The batch thresholds remain
**demo-only** (`sample_count >= 128`, unique fraction `>= 0.20`, extreme-byte fraction `<= 0.05`, adjacent
repeats `<= 0.10`) and are not derived from photonic telemetry.

### 2.5 Signed health report digest

```text
report_digest = SHA-256("pea-health-report-v0.3\x00" || CBOR_canonical({
  "policy_id": <health policy id>,
  "passed": <bool>,
  "batch_passed": <bool>,
  "sample_count": <uint>,
  "unique_count": <uint>,
  "saturation_count": <uint>,
  "repeated_adjacent_count": <uint>,
  "rct_cutoff": <uint>, "rct_max_run": <uint>, "rct_passed": <bool>,
  "apt_window": <uint>, "apt_cutoff": <uint>, "apt_max_count": <uint>, "apt_passed": <bool>,
  "envelope_passed": <bool>,
  "telemetry_digest": <bytes(32)>,
  "calibration_age_s": <uint|null>,
  "clock_status": <text>, "pulse_status": <text>,
  "reasons": [<text>, ...]
}))
```

Only restricted CBOR types appear in the body (no floats). The evidence record carries
`health{passed, policy_id, report_digest}`; the gate receives the full `HealthAssessment` independently of the
evidence and recomputes the digest with the policy id taken from the evidence. A substituted report, a changed
telemetry digest or a host-asserted PASS is therefore rejected. The gate's approved health policy id defaults to
`pea-health-envelope-v0.3` and must match both `evidence.health.policy_id` and `health_report.policy_id`.

### 2.6 Synthetic and simulated fault generator (`src/pea/faults.py`)

`generate_case(master_seed, index, fault_id, variant=None, *, policy=SYNTHETIC_ENVELOPE_POLICY)` is deterministic
in its arguments and returns `FaultCase(fault_id, variant, execution_label, description, batch, telemetry,
expected_detection, expected_reason)`. `generate_cases(fault_id, n, *, seed=20261231)` cycles variants. Execution
labels are **`SYNTHETIC`** (software-generated payload or metadata fault) or **`SIMULATED`** (software emulation of
an instrument/hardware-level fault); neither is a physical measurement or laboratory perturbation.

| Class | Variants | Label | Primary expected reason(s) |
|---|---|---|---|
| E0 | `normal` | SYNTHETIC | none; must pass |
| E2 | `attenuation`, `thermal_drift` | SIMULATED | `optical_power_dbm_out_of_range`, `temperature_c_out_of_range` |
| E2 | `missing_optical_power` | SYNTHETIC | `optical_power_dbm_missing` |
| E3 | `adc_clipping` | SIMULATED | `adc_clipping_exceeded` (extremes in payload also trip demo/APT checks) |
| E4 | `stuck_run` (64 equal bytes), `repeated_pattern` (0x42 every 16 bytes) | SYNTHETIC | `rct_failed`; `apt_failed` |
| E5 | `missing_samples` (32 bytes removed; telemetry keeps the count) | SYNTHETIC | `telemetry_sample_count_mismatch` |
| E5 | `clock_lost`, `pulse_degraded` | SIMULATED | `clock_not_ok`, `pulse_not_ok` |
| E6 | `stale_calibration`, `calibration_not_approved`, `configuration_not_approved` | SYNTHETIC | `calibration_age_exceeded`, `calibration_not_approved`, `configuration_not_approved` |

**Not covered by this generator / health policy:** sample reordering and timing discontinuities without a count
change (E5 sequence/timing row) are not detectable by a byte-level health test or payload digest; that needs
host-lab sequence/timing instrumentation bound into acquisition metadata. E1/E7–E12 remain gate/protocol
scenarios covered by the protocol tests, not by the fault generator.

## 3. Canonical encoding and frozen vector

Unchanged from v0.2: deterministic CBOR (RFC 8949 §4.2, `cbor2` `canonical=True`) with a restricted profile
(maps, arrays, text, bytes, unsigned integers, booleans, null; no floats, tags, indefinite lengths or duplicate
keys) and a strict parser that rejects non-canonical input.

The frozen vector is `tests/vectors/evidence_v0_3_vector.json` (deterministic TEST-ONLY key `bytes(range(32))`,
`SyntheticSource(seed=12345)`, batch 2048 bytes, `job-vector-001`, counter 7, explicit synthetic telemetry and
context, `firmware_digest = SHA-256(b"synthetic-vector-firmware-v0.3")`). `FrozenVectorTests` reproduces payload
digest, health counts, RCT/APT statistics, telemetry digest, health-report digest, `evidence_id`, canonical CBOR,
signing message and signature **byte-for-byte**. The earlier v0.2 vector was deleted when the v0.3 domains and
health binding replaced it; any future change to encoding or field semantics must bump the schema version and
replace the vector deliberately.

## 4. EvidenceRecord v0.3

### 4.1 Fields

The 18 top-level fields and their constraints are unchanged from v0.2; only the schema version and the domain
strings change, and the health field now binds the v0.3 report:

| Field | Type | Constraint / meaning |
|---|---|---|
| `schema_version` | text | must equal `"pea-evidence/0.3"` |
| `evidence_id` | bytes(16) | first 16 bytes of `SHA-256("pea-evidence-id-v0.3\x00" ‖ CBOR(body without evidence_id))` |
| `source_id`, `acquisition_id`, `configuration_id`, `calibration_id`, `controller_id` | text | non-empty identifiers |
| `firmware_digest` | bytes(32) | measured firmware/bitstream identity (supplied by caller; not measured by this code) |
| `batch_id`, `job_id` | text | non-empty; copied from the batch and checked at the gate |
| `sample_count` | uint | `len(payload)` at build time; checked against payload length at the gate |
| `payload_digest` | bytes(32) | `SHA-256(payload)` exactly as released |
| `raw_digest` | bytes(32) or null | optional raw-sample digest; defaults to `None` |
| `health.passed` | bool | must be `true` for release |
| `health.policy_id` | text | must equal the gate's approved health policy id |
| `health.report_digest` | bytes(32) | digest of the full v0.3 `HealthAssessment` (§2.5) |
| `counter` | uint | positive; strictly greater than the last consumed counter |
| `timestamp` | uint or null | optional; supplementary only — clock trust is not established, builders default to `None` |
| `policy_version` | text | non-empty; must equal the gate's approved policy version |
| `key_id` | text | 16 lowercase hex chars; see §4.2 |

Strict parsing (`evidence_from_map`) requires the exact field set and exact types; booleans are not accepted as
integers and vice versa. The public constants `SCHEMA_VERSION`, `SIGNING_DOMAIN`, `EVIDENCE_ID_DOMAIN` and
`HEALTH_POLICY_ID` in `src/pea/protocol.py` reflect the v0.3 values.

### 4.2 Keys and signatures

- `key_id = SHA-256("pea-key-id-v0.3\x00" ‖ raw_public_key).hex()[:16]`.
- Signing message: `b"pea-evidence-v0.3\x00" ‖ SHA-256(CBOR_canonical(record_map_including_evidence_id))`.
- `signature = Ed25519_sign(private_key, signing_message)` (64 bytes, via `cryptography`/OpenSSL).
- Verification returns `False` (never raises) for wrong type, wrong length, wrong key id, wrong key or bad
  signature. Key custody remains in-process memory only; `private_bytes()`/`to_pem()` are for test fixtures only.
- The single-key `Verifier` API and `verify_record` are unchanged. Multiple keys and lifecycle state are provided
  by `KeyRegistry` (§4.4); `ReleaseGate` and `VerifiedWorkflowConsumer` accept either a `Verifier` (wrapped as a
  private one-key in-memory registry) or a shared `KeyRegistry`.

### 4.4 Key lifecycle registry (`src/pea/keyring.py`, package 0.5.0)

`KeyRegistry` stores Ed25519 **public** keys only (never private material) with one status per key:

| Status | Trusted for verification? | Meaning |
|---|---|---|
| `active` | yes | Current signing key; at most one key is active. New evidence is expected to be signed by it. |
| `retired` | yes | Former active key retained after a rotation so in-flight/queued evidence can still verify. |
| `revoked` | no | Compromised or withdrawn key; terminal. Evidence naming it is denied `key_revoked`. |
| `removed` | no | Key removed from runtime use / unavailable; terminal. Evidence naming it is denied `key_unavailable`. The public-key record is kept as a tombstone so removal stays terminal and distinguishable from an unknown key. |

Operations: `register_active(verifier)`, `register_retired(verifier)`, `rotate(new_verifier)` (retires the current
active key, activates the new one, refuses an already-known key including revoked/removed ones, and returns the
previous active id or `None`), `revoke(key_id)` (terminal, idempotent), `remove(key_id)` (terminal, idempotent),
`authenticate(key_id, message, signature)`, `status`, `active_key_id`, `trusted_key_ids`, `snapshot`, `reload`.
`revoke` of a removed key and `remove` of a revoked key raise `KeyLifecycleError`; a known key id can never be
re-admitted by `register_*` or `rotate`. Revoking or removing the active key leaves no active key: the gate and
consumer fail closed for that key until a new key is rotated in. A gate with at least one trusted key (active or
retired) can pass `self_check`; with none it faults (`no_trusted_keys`).

Authentication returns `(True, None)` for a valid signature under an `active` or `retired` key, otherwise
`(False, reason)` with `key_revoked`, `key_unavailable`, or `invalid_evidence_authentication` (unknown key id,
bad length/type, bad signature). It never raises on malformed input.

`ReleaseGate.rotate_key` / `revoke_key` / `remove_key` apply the change through the registry under the gate lock
and append an audit event (`key_rotated`, `key_revoked`, `key_removed`; refusals are logged as
`key_change_refused_fault_state` or `key_change_rejected` and return `False`). Key operations do not reset the
freshness ledger or the audit chain. If the audit append fails after the registry change, the gate latches
`FAULT`; the registry change has already been persisted and is reloaded on recovery. The gate re-resolves the
key for every request, so a runtime change applies immediately to an already-constructed gate.

Persistence is optional: `KeyRegistry(path)` uses document `pea-keyring/0.1` (version, sorted public-key entries,
unkeyed SHA-256 integrity checksum over the canonical payload; atomic temp+fsync+replace; strict validation with
duplicate JSON keys rejected, key ids recomputed from public keys, at most one active key). `self_check()` and
`recover()` call `reload()` before admitting service, so a rotation/revocation already written to the file is
adopted after restart/recovery; a missing/corrupt/checksum-failing keyring faults the gate
(`key_registry_unavailable`) until repaired, and a failed reload leaves the previous in-memory registry unchanged.
Runtime changes are visible to every gate/consumer **sharing the registry object** (single-process, single-writer
behaviour). A `Verifier`-constructed gate/consumer gets its own private one-key registry and does not see later
rotations unless it is constructed with a shared `KeyRegistry` (a gate exposes its registry as
`gate.key_registry`). Limits: the file is public keys and statuses only, not protected storage; an attacker with
file-write access can edit statuses and recompute the unkeyed checksum. This is not a hardware revocation
mechanism, not a PKI, and revoking a key does not erase copies of evidence already released under it.

### 4.5 Signed audit/ledger checkpoints (`src/pea/checkpoint.py`, package 0.6.0)

The audit hash chain alone cannot detect tail truncation, and the ledger checksum is unkeyed, so either file can be
rolled back by a writer with file access. A **checkpoint** is a small signed JSON document (`pea-audit-checkpoint/0.1`)
that anchors a position in both files to an operator-held Ed25519 key (separate from evidence-signing keys):

```json
{
  "format": "pea-audit-checkpoint/0.1",
  "payload": {
    "audit_chain_version": "pea-audit-chain/0.1",
    "audit_record_count": 29,
    "audit_head_hash": "<64 lowercase hex>",
    "created_utc": "2026-12-31T12:00:00.000+00:00",
    "ledger_last_counter": 5,
    "ledger_integrity_sha256": "<64 lowercase hex>"
  },
  "key_id": "<checkpoint Ed25519 key id>",
  "signature": "<128 hex chars>"
}
```

- `sign_checkpoint(signer, *, audit_record_count, audit_head_hash, ledger_last_counter=None,
  ledger_integrity_sha256=None, created_utc=None)` builds the payload and signs
  `b"pea-audit-checkpoint-v0.1\x00" || canonical JSON(payload)` (`sort_keys`, compact separators, ASCII). Ledger fields
  are optional and must be supplied together; `ledger_last_counter` comes from `FreshnessLedger.last_counter` and
  `ledger_integrity_sha256` from the new `FreshnessLedger.integrity_checksum` property (SHA-256 of the canonical
  ledger payload, the same value stored as `integrity_sha256`). A zero-record anchor must bind the genesis hash.
- `verify_checkpoint(document, verifier)` checks the exact document shape (four keys, no unknowns, strict duplicate-key
  rejection at load), `format`, chain version, payload field types/ranges, the key id and the Ed25519 signature;
  failures raise `CheckpointError` with a reason prefix (`checkpoint_malformed_structure`,
  `checkpoint_malformed_payload`, `checkpoint_unsupported_format`, `checkpoint_unsupported_audit_chain`,
  `checkpoint_key_id_mismatch`, `checkpoint_signature_invalid`, ...).
- `verify_anchor(document, verifier, *, audit, ledger=None)` verifies the signature and then requires the current
  audit chain to **extend** the anchor: `len(events) >= audit_record_count` (else `audit_rollback_detected`) and, for a
  non-zero anchor, the `entry_hash` of record `audit_record_count` to equal `audit_head_hash` (else
  `audit_anchor_mismatch`); chain integrity itself is checked by `AuditLogger.read_events()` (an `AuditIntegrityError`
  propagates). When the checkpoint binds ledger state, a ledger is required (`ledger_required_for_checkpoint`), and the
  current ledger must have `last_counter >= ledger_last_counter` (else `ledger_rollback_detected`); if the counters are
  equal the ledger checksum must equal `ledger_integrity_sha256` (else `ledger_anchor_mismatch`). A ledger advance
  beyond the anchored counter and audit appends beyond the anchored record are accepted.
- `write_checkpoint(path, document)` writes atomically (temp + fsync + `os.replace`, parent directory not fsync'd) and
  `load_checkpoint(path)` reads strictly (duplicate JSON keys rejected). `verify_anchor_file` combines load + verify.
- **Gate anchoring.** `ReleaseGate(..., audit_anchor_path=..., audit_anchor_verifier=...)` (both or neither; the
  verifier must be a `Verifier`) makes `self_check` and `recover` call `verify_anchor_file` after the audit chain,
  key registry and ledger reloads. Any `CheckpointError` or `AuditError` faults the gate with
  `audit_anchor_failure` (the fault event records the detail, e.g. `audit_rollback_detected` or
  `ledger_rollback_detected`), and recovery is refused until the checkpoint, audit file and ledger are repaired.
  Wiring is opt-in: gates constructed without anchor arguments behave exactly as in 0.5.0. `self_check` appends
  `self_check_started` before checking the anchor, so a rollback of exactly one record surfaces as
  `audit_anchor_mismatch` rather than a count shortfall. `gate.audit_anchor_path` exposes the configured path.
- **Operator key loading and CLI.** `src/pea/keycustody.py` loads checkpoint keys from an environment variable
  (`load_signer_from_env(key_env=..., password_env=...)`, `load_verifier_from_env(...)`) or a PEM file
  (`load_signer_from_file`, `load_verifier_from_file`); on POSIX a private-key file readable/writable by group or
  others is refused unless `enforce_permissions=False` (Windows ACLs are not inspected). Errors never echo key
  material or passwords. `run_audit_checkpoint.py create --audit ... --ledger ... --out ...` signs a checkpoint over
  the current chain/ledger; `run_audit_checkpoint.py verify --checkpoint ... --audit ... [--ledger ...]` verifies it;
  keys come from `--signing-key-env` / `--signing-key-file` / `--public-key-env` / `--public-key-file` (and optional
  `--password-env`), defaulting to `PEA_CHECKPOINT_KEY_PEM` / `PEA_CHECKPOINT_PUBLIC_KEY_PEM`. The CLI prints a JSON
  summary without key material and exits with code 2 on error.
- **Limits (software-only).** The checkpoint key is software-only and must be kept off the service host for the
  rollback argument to hold; a local anchor file writable by the same attacker can itself be rolled back or replaced
  together with the data files; a holder of the checkpoint key can sign any anchor; rollback to exactly the anchored
  audit position with an identical ledger at the anchored counter is indistinguishable from that state; the anchor
  binds a point in time, not records written after it. No HSM/secure element, external timestamping, transparency log,
  hardware anti-rollback or malicious-host resistance.

### 4.3 Construction and decoding API (`src/pea/protocol.py`)

`EvidenceContext`, `build_evidence_record(batch, health_report, counter, context, key_id, *, timestamp=None,
raw_digest=None, health_policy_id=HEALTH_POLICY_ID)`, `canonical_record_bytes`, `evidence_to_map`, `sign_record`,
`verify_record`, `decode_canonical_record_bytes`, `health_report_digest`, `make_health_summary` behave as in v0.2
except that `health_report` must be a `HealthAssessment`. `decode_canonical_record_bytes` validates the map,
recomputes `evidence_id` and requires byte-identical canonical re-encoding (rejects non-canonical key order,
duplicate keys, trailing bytes and alternative encodings).

## 5. Freshness ledger, release gate and software key lifecycle

The freshness ledger (`src/pea/ledger.py`) is unchanged from v0.2. The gate (`src/pea/gate.py`) keeps the v0.2
state machine, request checks and reason codes with the v0.3 health checks, and in package 0.5.0 additionally
verifies the audit chain and reloads the key registry during `self_check`/`recover`, authenticates evidence
through the key registry, and exposes `rotate_key` / `revoke_key` / `remove_key`. In package 0.6.0 a gate constructed
with `audit_anchor_path` and `audit_anchor_verifier` also verifies the signed audit/ledger checkpoint during
`self_check`/`recover` (section 4.5). In summary:

- Ledger: one JSON document with an unkeyed SHA-256 integrity checksum, atomic temp+fsync+replace writes, strict
  load validation, freshness predicate `counter > last_counter` and unseen batch/evidence ids; any failure raises
  `LedgerError`; single-writer/one-process only, no rollback resistance against a host with file write access.
- Gate states: `BOOT -> SELF_CHECK -> WAIT_REQUEST -> CAPTURE_BATCH -> CHECK_HEALTH -> VERIFY_EVIDENCE ->
  CHECK_FRESHNESS_AND_JOB -> RELEASE | DENY -> WAIT_REQUEST`; sticky `FAULT` on ledger commit failure, unexpected
  internal error, audit failure, audit-chain verification failure, key-registry reload failure, missing trusted
  key or (when configured) audit-anchor verification failure; `recover(token)` only from `FAULT`, and only after the
  audit chain verifies, the key registry reloads, the ledger reloads, the configured checkpoint verifies against
  the chain and ledger, and at least one trusted key exists; `reset()` returns to `BOOT` (ignored in `FAULT`); any
  `authorize` before `self_check` is denied.
- Request checks and reason codes are as listed in v0.2 section 5.3, with the health stage checking the
  `HealthAssessment` type, `report.passed is True`, recomputed digest, report policy id and evidence health
  policy id, and the evidence stage authenticating through `KeyRegistry.authenticate`. Unknown key id or bad
  signature still yields `invalid_evidence_authentication` (backward compatible); a known revoked key yields
  `key_revoked` and a known removed key yields `key_unavailable`. A policy denial (including a key-lifecycle
  denial) consumes no freshness state; a crash after ledger commit burns the batch (fail-safe).
- Key lifecycle: section 4.4. `self_check` and `recover` reload a path-backed registry from its file; the gate
  requires at least one trusted key (active or retired) to enter `WAIT_REQUEST`; live changes via `rotate_key`,
  `revoke_key`, `remove_key` take effect on the next request and do not reset the ledger or audit chain.
- Audit: every gate decision, lifecycle event, fault and key change is appended to the hash-chained audit log
  (section 6); an audit append/verification failure on a denial path adds `audit_log_failed` and latches `FAULT`;
  on the release path the ledger commit already happened, so the batch is burned before the gate faults.
- Checkpoint anchor: section 4.5. When an anchor is configured, `self_check`/`recover` additionally require the
  signed checkpoint to verify and the audit chain and ledger to be at or beyond the anchored position; otherwise
  the gate faults (`audit_anchor_failure`) until the checkpoint, audit file and ledger are repaired. Anchor
  arguments are optional and default to `None` (no behaviour change for existing callers).
- `ApprovedRelease` is an immutable Python value object (`payload`, `evidence`, `signature`, `gate_id`); this is
  an API contract, not a memory-protection or DMA boundary.

### 5.1 Restart, reset and simulated crash semantics

The gate lock (`threading.RLock`) serialises `authorize`, `self_check`, `reset`, `recover` and the key-lifecycle
methods within one process: `reset()` cannot interleave with an in-flight `authorize()`. A crash during a
transaction is modelled and tested as the process dying at a boundary (the `SystemExit` / `KeyboardInterrupt` path
is not caught by the gate) followed by a fresh `ReleaseGate`, `FreshnessLedger` and (where applicable)
`KeyRegistry`/`AuditLogger` over the same files (`tests/test_restart_semantics.py`, `tests/test_key_lifecycle.py`,
`tests/test_audit_integrity.py`, `tests/test_audit_anchor.py`).

| Boundary / event | Persistent state | After restart or recovery | Client-visible effect |
|---|---|---|---|
| Crash before the atomic ledger `os.replace` (during temp write/fsync or before rename) | Old ledger intact; a partial or complete `.tmp` file may remain | Temp files are ignored by `reload`; the old counter/consumed sets apply; stale temp files are harmless | No release; the same request is not consumed and may be retried |
| Crash after `os.replace` but before the in-memory ledger update or before returning the release | New ledger is already committed on disk | Counter, batch ID and evidence ID are consumed; replay is denied (`stale_or_replayed_counter`, `replayed_batch_id`, `replayed_evidence_id`); a fresh higher counter is accepted | No release returned; the batch is burned (fail-safe at-most-once; never a double release) |
| Crash after ledger commit during the `"released"` audit append, leaving a complete JSONL prefix | Ledger committed; the `"released"` record is absent and the chain still verifies | Gate reloads the ledger and starts normally; freshness is enforced from the ledger; the audit gap is not repaired or provable (the chain attests consistency, not completeness) | No release returned to the caller; batch burned |
| Crash after ledger commit during the `"released"` audit append, leaving a partial last line | Ledger committed; the audit file does not verify | `self_check` faults (`audit_integrity_failure`); `recover` is refused until the partial fragment is removed or the file restored; after repair, token recovery reloads the committed ledger and starts | No release returned to the caller; batch burned; service blocked until the audit file is repaired |
| Handled `OSError` while writing the ledger | Temp file removed; old ledger intact; gate latches `FAULT` | `recover(token)` reloads the valid old ledger; uncommitted request may then be retried | Denied `ledger_commit_failed`; no release |
| Corrupt, truncated, schema-invalid or checksum-failing ledger at boot | Ledger unreadable; `self_check()` fails and latches `FAULT` | `recover(token)` fails until the ledger is repaired; then token + valid reload restore service | All requests denied `gate_faulted` until recovery |
| Clean restart (no crash) | Ledger, key registry, audit chain and (if configured) signed checkpoint as committed | `self_check()` verifies the audit chain, reloads the key registry and the ledger, and verifies the configured checkpoint anchor; replay denied | Normal service |
| Key rotation/revocation/removal persisted in the keyring file, then restart | Keyring file atomically replaced (temp+fsync+replace) before the in-memory update; the audit event is appended afterwards | A fresh gate/consumer loading the keyring file sees the new statuses; `self_check`/`recover` reload the file before service | Retired keys still verify; revoked/removed keys are denied; freshness state is not reset |
| Crash before the keyring `os.replace`, or corrupt/missing keyring at boot | Old keyring intact (if replace not reached) or the keyring is unreadable | `self_check` faults (`key_registry_unavailable`); `recover` is refused until the keyring is repaired; a failed reload leaves the previous in-memory registry unchanged; after repair, token + valid reload restore service | Requests denied `gate_faulted`; ledger unaffected |
| Runtime key change via a shared registry object | In-memory registry updated (and the keyring file if path-backed); audit event appended | Applies immediately at the next verification on the same gate/consumer; if the audit append fails the gate latches `FAULT` after the registry change | Evidence from a revoked key denied `key_revoked`; removed key denied `key_unavailable`; no freshness consumed |
| Tampered audit chain at boot (edited/inserted/deleted/reordered record, blank or partial line, missing trailing newline, duplicate JSON key) | Audit JSONL on disk invalid | `self_check` verifies the chain and faults (`audit_integrity_failure`); `recover` is refused until the audit file is repaired/restored | Gate refuses service (`gate_faulted`) |
| Audit tail truncated/rewritten below a configured checkpoint, or ledger rolled back / substituted below or at the anchored counter, at boot | Signed checkpoint valid (or forged/missing) but the chain or ledger no longer extends it | `self_check` verifies audit chain and reloads ledger, then the anchor check fails (`audit_anchor_failure`, detail e.g. `audit_rollback_detected`, `audit_anchor_mismatch`, `ledger_rollback_detected`, `ledger_anchor_mismatch`, `checkpoint_signature_invalid`); `recover` is refused until the original checkpoint, audit file and ledger are restored; after restoration token recovery succeeds and freshness state is reloaded from the restored ledger | Gate refuses service (`gate_faulted`); rollback is detected relative to the anchored position; no release under the rolled-back state |
| Audit chain tampered at runtime after a successful `self_check` | Audit file modified out-of-band | The next append re-reads and verifies the chain, fails, and the gate latches `FAULT`; on the release path the ledger commit has already happened, so the batch is burned; on a denial path the decision carries `audit_log_failed` | Denied; further requests `gate_faulted` until the audit file is repaired + token recovery |
| `reset()` in a non-`FAULT` state | Ledger, key registry and audit chain unchanged (a reset event is appended) | State becomes `BOOT`; `authorize` is denied `self_check_required` until `self_check()` succeeds | No release before self-check |
| `reset()` in `FAULT` | Unchanged | `FAULT` is sticky; only `recover(token)` with a valid audit chain, key registry and ledger leaves it | Denied `gate_faulted` |
| Invalid signature, evidence, health, job, policy, key status or freshness | No ledger commit | Policy denial returns to `WAIT_REQUEST`; the untouched valid bundle remains acceptable | Denied with reason codes; no freshness state consumed |

**Durability limit.** The ledger and key registry fsync their temporary files before `os.replace`, but this
implementation does not fsync the parent directory and makes no claim about storage-device or filesystem cache
behaviour under sudden power loss (as opposed to a process crash). The table defines the tested software restart
model; guaranteed power-loss durability, atomic cross-file transactions and rollback resistance require protected
non-volatile storage and are Variant B/C work. The audit log is flushed per record but not fsync'd and is not
authoritative for freshness. Its hash chain detects local edits, insertions, deletions, reorders and partial
trailing lines on load, but it is unkeyed (a writer with file access can recompute it). Tail truncation and ledger
rollback are detected **relative to a configured signed checkpoint** (section 4.5): with `audit_anchor_path` and
`audit_anchor_verifier`, `self_check`/`recover` fault (`audit_anchor_failure`) when the chain or ledger falls below
or diverges from the anchored position. That anchor is itself a local software-signed file: an attacker who can
rewrite the checkpoint together with the audit/ledger files (or who holds the checkpoint key) is not detected, and
state rolled back to exactly the anchored position is indistinguishable from that state. There is no cross-file
transaction: a crash can leave a key-lifecycle change or a ledger commit persisted while its audit event is
missing, and a checkpoint taken after that may bind the gap; the anchor does not repair or prove completeness.

### 5.2 Adversarial evaluation harness and report

`src/pea/adversarial.py` (`run_suite`) and `run_adversarial_suite.py` consolidate the negative-path scenarios into
a repeatable, seeded software evaluation. The 35 scenarios cover E7 replay (same gate, fresh gate/restart, reset +
self-check, fault recovery, reused counter, stale lower counter), E8 modification/substitution/signature/key
attacks, E9 cross-job reuse, E10 health-policy spoof/downgrade and signed failed health report, E12 malformed
inputs/unapproved configuration/calibration/policy version, five software key-lifecycle scenarios (runtime
revocation of the active key, runtime removal of the active key, retired-key verification after rotation,
revocation of a retired key, consumer rejection after revocation), an E11/E12 tampered-audit-chain scenario
(edited record -> boot self-check faults -> recovery refused -> repaired -> recovery succeeds and a fresh bundle is
accepted), two E11/E12 signed-checkpoint scenarios (`E11_audit_checkpoint_blocks_audit_tail_tampering`: audit tail
truncated two or more records, truncated by one record, or rewritten to the anchored length with a different head;
`E11_audit_checkpoint_blocks_ledger_rollback_and_forgery`: ledger rolled back to an earlier counter, replaced by a
valid alternate ledger at the anchored counter, or checkpoint signature forged; each boot self-check faults with
`audit_anchor_failure`, recovery is refused until the original files are restored, and a fresh higher-counter
bundle is then accepted), and consumer-boundary rejections. Every trial uses a fresh synthetic batch, fresh
temporary ledger/gate/keyring/audit/checkpoint, and test-only keys; a trial counts as blocked only when the attack
is denied without an exception **and** the scenario invariant holds (for example, no freshness state consumed on
denial and the untouched valid bundle still accepted). The report gives per-scenario counts, observed reason codes
and exact one-sided 95% Clopper-Pearson lower bounds.

The packaged run at package `0.6.0` (`python run_adversarial_suite.py --repetitions 100 --seed 20261231`) executed
3,500 trials (35 scenarios x 100 repetitions), all 3,500 blocked, overall one-sided 95% lower bound 0.9991
(per-scenario 0.9705); full output is in `experiments/reports/ADVERSARIAL_TEST_REPORT.md` and
`experiments/reports/adversarial_suite_seed20261231.json`. These are finite software trials on deterministic
synthetic bytes with test keys, a local software key registry, a local hash-chained audit file, a local signed
checkpoint file and a local ledger. They are not a formal proof, not a hardware or physical result, and do not
cover a malicious host, keyring rollback (the checksum is unkeyed), rollback to exactly the anchored position, a
compromised checkpoint key or a simultaneous rewrite of checkpoint and data files with a re-signed checkpoint,
direct re-submission of a captured `ApprovedRelease` to the stateless consumer, protected key storage, or power-loss
timing. Audit-chain unit tests (`tests/test_audit_integrity.py`) and checkpoint tests
(`tests/test_audit_anchor.py`) additionally cover edit/insert/reorder/blank/partial/duplicate-key/trailing-newline
tampering, tamper at boot and at runtime, post-commit audit failure, checkpoint document tampering, rollback and
ledger binding, operator key loading and the CLI; the 26 checkpoint tests are not part of the 3,500 seeded trials.

## 6. Consumers, key lifecycle and audit

- `VerifiedWorkflowConsumer`/`MockVerifiedConsumer` accept a `Verifier` or a shared `KeyRegistry` and re-verify an
  `ApprovedRelease` exactly as in v0.2 (payload digest, length, signature, policy version, health policy id,
  `health.passed`, job id), except that signature verification goes through `KeyRegistry.authenticate`; a known
  revoked/removed key produces `REJECTED` with `key_revoked`/`key_unavailable`, an unknown key or bad signature
  `invalid_evidence_authentication`. The consumer checks the signed health summary and does not re-run the health
  policy. It is stateless: no replay tracking, no audit writes, and runtime lifecycle changes are seen only when
  it shares the registry object with the gate (or is constructed with a registry that is later mutated/reloaded).
- `QiskitWorkflowConsumer` (optional `[qiskit]`, `qiskit>=2.0`) derives its `StatevectorSampler` seed from
  `SHA-256("pea-qiskit-seed-v0.3\x00" || payload_digest)[:8]` and remains a **seeded simulator demonstration**, not
  a QRNG or quantum processor and not evidence of quantum or photonic entropy.
- `AuditLogger` (`src/pea/audit.py`, package 0.5.0) writes an append-only JSONL **hash chain** (`pea-audit-chain/0.1`).
  Each record has `event`, `utc_time`, caller fields, `seq` (1-based contiguous), `prev_hash` (genesis `"0" * 64`
  or the previous record's `entry_hash`) and `entry_hash = SHA-256(b"pea-audit-chain-v0.1\x00" || canonical JSON of
  all other fields)`. Records contain decision metadata (IDs, reason codes, counters, policy/key ids, key statuses)
  and never private keys, signatures or payload bytes. `log()` re-reads and verifies the whole file before
  extending it (so out-of-band tampering is detected before an append), then writes one line and flushes (no fsync).
  `read_events()` and `verify()` verify the chain and raise `AuditIntegrityError` on malformed JSON, duplicate JSON
  keys, missing fields, blank or partial lines, a missing trailing newline, sequence mismatch, previous-hash
  mismatch, entry-hash mismatch or a non-object record; `verify()` returns `(record_count, head_hash)`.
  `ReleaseGate.self_check()` and `recover()` call `verify()` and fault on failure, and every gate audit failure path
  latches `FAULT`. Limits: the chain is unkeyed (a file writer can edit a record and recompute the whole chain), it
  is single-writer, tail truncation is undetectable unless a signed checkpoint is configured as an anchor, and a
  crash may drop the last complete record (the chain cannot prove completeness). It is not consulted for freshness
  and does not replace the ledger.
- `src/pea/checkpoint.py` (package 0.6.0) provides the local software-signed checkpoint anchor described in section
  4.5, with `src/pea/keycustody.py` for environment/PEM key loading and `run_audit_checkpoint.py` as operator CLI.
  A gate configured with `audit_anchor_path`/`audit_anchor_verifier` verifies the checkpoint in
  `self_check`/`recover` and faults (`audit_anchor_failure`) on rollback below the anchored audit/ledger position,
  divergence at the anchored position, or a missing, malformed or badly signed checkpoint. Limits: the checkpoint
  key and file are software-only and local; external timestamping, transparency logs, HSM key custody and hardware
  anti-rollback are not implemented.

## 7. Invariants and verification status

| ID | Property (plan §3.4) | Software implementation | Status in this prototype |
|---|---|---|---|
| I1 | release → health passed ∧ envelope passed | `CHECK_HEALTH` requires a consistent `HealthAssessment` with `passed=True`, matching policy id and digest; passing requires batch, RCT/APT and envelope checks with no reasons | **Tested in software** on synthetic/simulated data; envelope limits and RCT/APT parameters are demonstration values; RTL/formal and physical validation pending |
| I2 | release → valid evidence signature | Ed25519 verify fail-closed; untrusted key rejected; malformed signature never raises; key registry verifies active/retired keys and denies revoked (`key_revoked`) / removed (`key_unavailable`) keys at gate and consumer; runtime rotation/revocation/removal tested; the separate checkpoint key signs audit/ledger anchors only | **Tested in software** on synthetic data (unit tests + E12 adversarial scenarios + checkpoint tests); assumptions: `cryptography`/OpenSSL Ed25519 correctness and key secrecy, trusted host and keyring file; key registry persistence is software-only with an unkeyed checksum; formal contract and hardware key custody pending |
| I3 | release → digest matches | payload SHA-256 and length compared in constant time; consumer re-checks | **Tested in software**; hardware buffer ownership not addressed |
| I4 | release → job binding | evidence job equals batch job and expected job | **Tested in software**; RTL formal pending |
| I5 | consumed counter/evidence is never accepted again | strict counter + consumed batch/evidence IDs in a persisted JSON ledger; survives gate restart, simulated crash boundaries and key-lifecycle changes (rotation/revocation/removal do not reset freshness) | **Tested in software for one host/process, restarts and simulated process crashes** before/after atomic ledger replace (`tests/test_restart_semantics.py`): a crash before replace leaves the request unconsumed; a crash after replace burns the batch and replay is denied; a key-lifecycle denial consumes no freshness state and a rotation preserves the counter; no double release in the tested model. **Residual:** the ledger itself is not rollback-resistant against a host that rewrites the ledger + unkeyed checksum; a configured signed checkpoint detects ledger rollback below the anchored counter and checksum mismatch at that counter (tested in `tests/test_audit_anchor.py` and `E11_audit_checkpoint_blocks_ledger_rollback_and_forgery`), but not rollback to the anchored state itself or an attacker holding the checkpoint key; no directory fsync, so sudden power-loss durability is not guaranteed; not multi-process safe |
| I6 | after reset, no release before self-test and state recovery | `reset()` → `BOOT`; `authorize` before `self_check` denied; corrupt/checksum-failing ledger, tampered audit chain, corrupt/missing key registry or (when configured) a failing checkpoint anchor at boot → `FAULT`; recovery requires token and valid audit/keyring/ledger reloads plus a verifying configured checkpoint; reset preserves the ledger, keyring and audit chain | **Tested in software** including restart/reset, ledger checksum-failure, tampered-audit, corrupt-keyring and checkpoint rollback/forgery tests; true power-loss reset timing and RTL semantics pending |
| I7 | fault state blocks output until authorised recovery | sticky `FAULT` on commit failure, internal error, audit failure/tamper, key-registry reload failure, missing trusted key, audit-anchor verification failure or boot validation failure; `recover` only from `FAULT` with token, a verifying audit chain, a valid key registry with at least one trusted key, a valid ledger and (when configured) a verifying checkpoint anchor | **Tested in software** (write `OSError`, commit failure, corrupt ledger, internal error, audit failure at boot/runtime, partial audit line after crash, no trusted keys, corrupt keyring, audit/ledger rollback or forged checkpoint below a configured anchor; wrong token refused; recovery refused while audit/keyring/ledger/anchor invalid and succeeds after repair); RTL formal pending |
| I8 | released bytes = bytes covered by verified digest | payload copied to immutable `bytes`; digest verified in gate and re-verified by consumer | **Partial only**; no TOCTOU-safe buffer ownership or DMA protection — requires Variant B/C hardware (WP6) |

Nothing in this table is a formal proof. Machine-checked properties on RTL (SymbiYosys/SMT) remain WP6 and must
be reported separately from tests, as required by the plan. The Qiskit and software gate are not hardware.

## 8. Tests and traceability

Run from the repository root (Python 3.11+):

```bash
python -m pip install -e ".[dev]"        # cryptography, cbor2, python-docx, pytest
python -m unittest discover -s tests -v  # 174 tests; 3 Qiskit tests skipped unless installed
python -m pip install -e ".[qiskit]"     # optional: enables QiskitWorkflowConsumer tests
python run_demo.py                       # legacy MVP demo (HMAC, in-memory state)
python run_protocol_demo.py              # protocol v0.3 demo incl. health faults, key lifecycle, chained audit and signed checkpoint
python run_adversarial_suite.py          # 35 scenarios x 100 trials (synthetic, software only)
python run_audit_checkpoint.py --help    # operator CLI: create/verify signed audit+ledger checkpoints (keys from env/PEM)
```

Test files: `tests/test_pipeline.py` (legacy MVP, 16), `tests/test_protocol.py` (keys, canonical CBOR,
tamper/signature/parsing, frozen v0.3 vector), `tests/test_gate.py` (lifecycle, binding, health, freshness, faults,
recovery, audit), `tests/test_consumer.py` (mock + optional Qiskit), `tests/test_health_policy.py` (telemetry,
envelope, RCT/APT demonstration checks, health report digest, synthetic fault generator, every E0/E2-E6 variant),
`tests/test_stats.py` (exact binomial tails and Clopper-Pearson intervals with reference values),
`tests/test_restart_semantics.py` (simulated process crashes before/after atomic ledger replace, ledger write
failure, checksum failure at boot, partial audit line on restart, reset/self-check and replay),
`tests/test_key_lifecycle.py` (registry statuses, rotation, revocation, runtime removal, terminal/idempotent
transitions, persistent file validation and tamper/duplicate-key rejection, failed-write atomicity, gate and
consumer integration, live registry reload on self-check/recover, retired-only service, fault-state refusal),
`tests/test_audit_integrity.py` (genesis/sequence/prev-hash/entry-hash chain, cross-instance append, edit /
delete / reorder / blank / partial / duplicate-key / missing-newline tamper detection, reserved fields, tail
truncation limit, boot and runtime tamper, post-commit audit failure and repair),
`tests/test_audit_anchor.py` (26 tests: checkpoint sign/verify round-trip and deterministic signatures, argument and
malformed-document rejection, atomic write failure, rollback/divergence detection against the audit chain, ledger
counter/checksum binding and rollback, gate anchoring at `self_check`/`recover` and fault reason ordering, key
loading from environment/PEM including encrypted keys, error/secret redaction, POSIX permission refusal when
applicable, and the `run_audit_checkpoint.py` CLI including a subprocess run), and `tests/test_adversarial.py`
(35-scenario harness coverage, reason codes, determinism, accounting of failing/raising trials and argument
validation).

The generated report `experiments/reports/ADVERSARIAL_TEST_REPORT.md` plus the tests above are the evidence for the
status column in section 7 and for T5-T7, T9-T12 in the threat model; see also the coverage column in
`experiments/protocols/EXPERIMENT_MATRIX.md`. Tests and reports are software evidence on synthetic/simulated data,
not formal proofs, hardware results or physical experiments.

## 9. Declared limitations (residual risk)

1. **No physical source, no entropy claim.** All payloads are deterministic synthetic bytes and all telemetry is
   synthetic or simulated; the envelope is a demonstration policy, and RCT/APT-style checks are demonstration
   parameters under an assumed 8 bits/byte. Nothing here is min-entropy estimation, NIST SP 800-90B validation
   or a measurement of the FONQP source.
2. **Host is trusted in this software variant.** Signing key, key registry, telemetry and health assessment are in
   the host process; a malicious host can sign arbitrary evidence, fabricate telemetry or edit the registry/audit
   files. Host-adversary claims require Variant B/C.
3. **Ledger rollback, concurrency and power loss.** Plain SHA-256 checksum, single-writer, no anti-rollback
   storage. A host with file-write access can roll back state; a configured signed checkpoint detects ledger/audit
   rollback *below the anchored position* (and ledger checksum mismatch at the anchored counter), but the anchor is
   a local software-signed file with the limits in item 7 below. Process-crash/restart boundaries are tested, but the
   parent directory is not fsync'd and sudden power-loss durability is not guaranteed. Do not present I5 as a
   hardware-backed guarantee.
4. **TOCTOU / I8** is not enforced at a hardware data boundary; only a Python immutable-bytes contract exists.
5. **Clock trust** is not established; `timestamp` is optional/supplementary and defaults to `None`.
6. **Key lifecycle is software-only.** `KeyRegistry` adds rotation, revocation and runtime removal with
   `active`/`retired`/`revoked`/`removed` statuses and optional atomic JSON persistence, enforced at every gate and
   consumer verification. Private keys remain in process memory / TEST-ONLY fixtures; the keyring file holds public
   keys and statuses protected only by an unkeyed SHA-256 checksum, so a host with file-write access can edit
   statuses and recompute it. There is no secure element/HSM, PKI, signed revocation list, hardware-backed
   revocation, multi-writer coordination or post-quantum migration; runtime changes are visible only to instances
   sharing the registry object (or after restart/recovery reload), and revocation does not erase already-released
   evidence. Protected key custody and revocation remain Variant B/C work.
7. **Audit chain is tamper-evident only against local inconsistency; checkpoints are local software anchors.** The
   JSONL hash chain (`pea-audit-chain/0.1`) uses an unkeyed SHA-256 and is not fsync'd per append; a writer with
   file access can recompute the chain, and a crash can drop the last complete record without breaking the chain.
   It is not consulted for freshness. Signed checkpoints (`pea-audit-checkpoint/0.1`) let a gate detect audit tail
   truncation/rewriting and ledger rollback relative to a configured anchor, but the checkpoint key and anchor file
   are software-only and local: an attacker who can rewrite the anchor together with the data files, or who holds
   the checkpoint signing key, is not detected; rollback to exactly the anchored state is indistinguishable from
   that state; the anchor binds a point in time, not later records; and external timestamping, transparency logs,
   HSM/secure-element key custody and hardware anti-rollback are not implemented.
8. **Qiskit consumer** demonstrates workflow integration on the `StatevectorSampler` simulator only; counts are
   seeded from the (synthetic) payload digest and are not random or quantum.
9. **Fault generator coverage** is limited to the E0/E2-E6 synthetic/simulated cases in section 2.6; sample
   reordering, timing jitter and physical drift are not covered; no physical experiment has been run.
10. **Adversarial harness scope.** The 3,500-trial report covers the 35 listed software scenarios on synthetic data
    with test keys, a local software key registry, a local hash-chained audit file, a local signed checkpoint file
    and a local ledger. Checkpoint scenarios assume an attacker who can modify the audit, ledger or checkpoint files
    but not the checkpoint signing key; they do not cover keyring file tampering/rollback, rollback to exactly the
    anchored state, a compromised checkpoint key, a re-signed checkpoint over rewritten data, malicious-host bypass,
    direct consumer replay of a captured release, hardware/RTL faults or power-loss timing. Its counts are finite
    test evidence, not a proof.
11. **Formal verification** (I1-I8) and FPGA/SoC implementation are not started; Gate G3 software evidence is
    assembled for review, and G4-G6 remain open.

## 10. Next steps (plan WP3-WP6)

1. **Calibration and held-out protocol (WP2/WP3).** Replace the demonstration envelope and assumed-entropy
   RCT/APT parameters with limits and cutoffs derived from laboratory development sessions and a defensible
   entropy assessment; freeze the analysis plan before held-out data. Bump `policy_id` / `health_policy_id` with
   any change.
2. **Key-management and audit hardening (WP4/WP5).** Move signing keys out of TEST-ONLY process memory into the
   lab key procedure (file/environment secret with restricted permissions or a secure element/HSM), keep the
   checkpoint key off the service host or publish checkpoints to an external timestamp/transparency service,
   define operator rotation/revocation procedures and multi-writer/recovery rules, and test audit/keyring rollback
   and key compromise scenarios. The package 0.5.0 registry/hash chain and package 0.6.0 local signed checkpoint
   are software mechanisms, not protected key storage or an externally protected audit anchor.
3. **Variant B/C boundary (WP6).** Protected key + hardware/SoC gate that owns the payload buffer, enforces
   commit-then-release semantics and provides rollback-resistant, power-loss-durable counter storage. Only then
   revisit I5-I8 as hardware claims.
4. **RTL and formal checks (WP6).** Implement the release-gate FSM in RTL, run SymbiYosys/SMT checks for
   I1-I4, I6, I7, and report proved vs assumed vs tested separately.
5. **Lab-run mode.** Signed manifests per session, key from a file/environment secret or secure element (never
   committed), rotation/revocation procedure, audit export for the pre-registered evaluation; freeze this
   specification with the pre-registration record before any held-out data collection.

Completed in the package `0.4.0` increment: adversarial evaluation harness + report (27 scenarios x 100 trials)
and explicit restart/crash-boundary semantics and tests (`tests/test_restart_semantics.py`).

Completed in the package `0.5.0` increment: software key-lifecycle registry (rotation, revocation, runtime removal;
shared gate/consumer enforcement; optional atomic persistence; reload on self-check/recover) and hash-chained audit
log with startup/recovery verification and tamper tests; adversarial report regenerated (33 scenarios x 100 trials,
3,300/3,300 blocked, overall one-sided 95% lower bound 0.9991, per-scenario 0.9705).

Completed in the package `0.6.0` increment: software-signed audit/ledger checkpoints (`pea-audit-checkpoint/0.1`)
with structure/signature verification, chain-extension and ledger-binding checks, atomic write and strict load;
optional gate anchoring (`audit_anchor_path`/`audit_anchor_verifier`, `audit_anchor_failure` on fault); operator
key loading from environment/PEM and `run_audit_checkpoint.py create|verify`; `run_protocol_demo.py` section [11];
tests `tests/test_audit_anchor.py` (26 tests, 1 POSIX-only skipped on Windows); adversarial report regenerated
(35 scenarios x 100 trials, 3,500/3,500 blocked, overall one-sided 95% lower bound 0.9991, per-scenario 0.9705).
Wire protocol remains v0.3.
