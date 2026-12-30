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

## 2. HealthReport (MVP fields, to be extended)

| Field | Type | Meaning |
|---|---|---|
| `passed` | bool | True iff no mandatory check failed |
| `sample_count` | int | bytes in batch |
| `unique_fraction` | float | distinct byte values / 256 (demo diagnostic) |
| `saturation_fraction` | float | fraction of bytes in {0x00, 0xFF} (demo diagnostic) |
| `repeated_adjacent_fraction` | float | adjacent equal bytes / (n-1) (demo diagnostic) |
| `reasons` | tuple[str, ...] | failed check codes |
| `policy_id` / `report_digest` | planned | to be signed inside evidence (v0.2) |

MVP thresholds are demo-only: `unique_fraction >= 0.20`, `saturation_fraction <= 0.05`, `repeated_adjacent_fraction <= 0.10`, `sample_count >= 128`. They are not derived from photonic calibration data and must not be presented as validated.

## 3. Target EvidenceRecord v0.2

See `docs/plan/BEST_RESEARCH_PLAN.md` §3.2 for the full schema. Canonical encoding must be deterministic (CBOR RFC 8949 §4.2 or JCS RFC 8785). The MVP `Evidence` dataclass contains only: `source_label`, `batch_id`, `job_id`, `counter`, `payload_sha256`, `policy_version`, `health_passed`.

## 4. Dataset and manifest conventions

- Raw, processed and derived data live in separate directories; raw data is never overwritten.
- Every dataset has a manifest with SHA-256 checksums, size, creation command, commit hash and data-version label.
- Execution labels: `PHYSICAL`, `SIMULATED` (instrument/hardware fault emulation), `SYNTHETIC` (software-generated data/fault), `SOFTWARE_TEST`, `RTL_TEST`.
- Session (`session_id`) is the independent replication unit and must be preserved in every derived table.
