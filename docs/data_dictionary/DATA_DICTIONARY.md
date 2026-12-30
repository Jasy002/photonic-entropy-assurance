# Data Dictionary (draft v0.2)

Status: schema draft. Fields marked **TBC** depend on what the host laboratory can actually instrument and approve; do not invent sensor variables.

## 1. Telemetry vector `z_j` (per batch)

| Field | Type | Unit / range | Source | Availability |
|---|---|---|---|---|
| `session_id` | string | — | acquisition log | synthetic / TBC |
| `batch_id` | string | — | acquisition adapter | synthetic yes |
| `job_id` | string | — | request | synthetic yes |
| `sample_count` | uint | samples | acquisition | synthetic yes |
| `sample_rate_hz` | float | Hz | acquisition config | TBC |
| `optical_power` | float | e.g. dBm or a.u. | photodiode tap | TBC |
| `temperature_c` | float | °C | lab instrument | TBC |
| `detector_bias_v` | float | V | detector supply monitor | TBC |
| `adc_clipping_count` | uint | count | ADC/capture logic | TBC |
| `clock_status` | enum | OK / LOST / UNKNOWN | clock monitor | TBC |
| `pulse_status` | enum | OK / DEGRADED / UNKNOWN | laser sync monitor | TBC |
| `configuration_id` | string | — | approved config manifest | TBC |
| `calibration_id` | string | — | calibration record | TBC |
| `calibration_age_s` | uint | s | controller/evidence | TBC |
| `firmware_digest` | hex | 32 bytes | measured firmware/bitstream | TBC |
| `timestamps` | object | local monotonic + optional UTC | acquisition/controller | TBC |

Unknown/missing mandatory telemetry is treated as UNKNOWN/FAIL for release.

## 2. HealthReport (implemented v0.2 software fields; demo thresholds)

| Field | Type | Signed via `health.report_digest`? | Meaning |
|---|---|---|---|
| `passed` | bool | yes | True iff `reasons` is empty |
| `sample_count` | int | yes | bytes in batch |
| `unique_count` | int | yes | number of distinct byte values (0–256) |
| `saturation_count` | int | yes | count of bytes in {0x00, 0xFF} |
| `repeated_adjacent_count` | int | yes | count of `i>=1` with `payload[i] == payload[i-1]` |
| `reasons` | tuple[str, ...] | yes (as ordered list) | failed check codes |
| `unique_fraction` | float | no (derived) | `unique_count / 256` (demo diagnostic) |
| `saturation_fraction` | float | no (derived) | `saturation_count / n` (demo diagnostic) |
| `repeated_adjacent_fraction` | float | no (derived) | `repeated_adjacent_count / max(1, n-1)` (demo diagnostic) |

`health.policy_id` defaults to `"pea-health-demo-v1"`. `health.report_digest = SHA-256(CBOR_canonical({policy_id, passed, sample_count, unique_count, saturation_count, repeated_adjacent_count, reasons}))`; the evidence record stores `{passed, policy_id, report_digest}` and the gate receives the full `HealthReport` to recompute the digest. Integers are signed instead of floats so the signed representation is exact and deterministic.

Current reason codes: `batch_too_small`, `empty_batch`, `low_byte_diversity_demo_check`, `high_extreme_byte_fraction_demo_check`, `high_adjacent_repeat_fraction_demo_check`.

Thresholds are **demo-only**: `sample_count >= 128`, `unique_fraction >= 0.20`, `saturation_fraction <= 0.05`, `repeated_adjacent_fraction <= 0.10`. They are not derived from photonic calibration data, not RCT/APT, and must not be presented as validated.

## 3. EvidenceRecord v0.2 (implemented)

`docs/protocol/EVIDENCE_PROTOCOL_V0_2.md` §3 is the authoritative field list, constraints, encoding and frozen test vector; `docs/plan/BEST_RESEARCH_PLAN.md` §3.2 is the design origin. Implemented fields: `schema_version`, `evidence_id`, `source_id`, `acquisition_id`, `configuration_id`, `calibration_id`, `controller_id`, `firmware_digest`, `batch_id`, `job_id`, `sample_count`, `payload_digest`, `raw_digest`, `health{passed, policy_id, report_digest}`, `counter`, `timestamp`, `policy_version`, `key_id`. Encoding is deterministic CBOR (RFC 8949 §4.2). The legacy MVP `Evidence` dataclass (`source_label`, `batch_id`, `job_id`, `counter`, `payload_sha256`, `policy_version`, `health_passed`, HMAC tag) is retained only as the historical baseline.

## 4. Dataset and manifest conventions

- Raw, processed and derived data live in separate directories; raw data is never overwritten.
- Every dataset has a manifest with SHA-256 checksums, size, creation command, commit hash and data-version label.
- Execution labels: `PHYSICAL`, `SIMULATED` (instrument/hardware fault emulation), `SYNTHETIC` (software-generated data/fault), `SOFTWARE_TEST`, `RTL_TEST`.
- Session (`session_id`) is the independent replication unit and must be preserved in every derived table.
