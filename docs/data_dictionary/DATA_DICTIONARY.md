# Data Dictionary (draft v0.3)

Status: schema draft matching the protocol v0.3 / health policy v0.3 software prototype. Fields marked **TBC**
depend on what the host laboratory can actually instrument and approve; do not invent sensor variables. All
values produced by this repository are **synthetic or simulated**, never laboratory measurements.

## 1. Telemetry vector `z_j` (per batch)

Implemented as `pea.telemetry.TelemetryVector` (`schema_version = "pea-telemetry/0.1"`). The digest signed inside
the health report is `telemetry_digest = SHA-256(CBOR_canonical(map of the 13 fields below))`.

| Implemented field | Type | Unit / range | Source | Availability |
|---|---|---|---|---|
| `session_id` | string | — | acquisition log | synthetic / TBC |
| `batch_id` | string | — | acquisition adapter | synthetic yes; cross-checked against the batch |
| `sample_count` | uint | samples | acquisition | synthetic yes; cross-checked against `len(payload)` |
| `optical_power_dbm` | float or null | dBm | photodiode tap | synthetic; real channel TBC |
| `temperature_c` | float or null | °C | lab instrument | synthetic; real channel TBC |
| `detector_bias_v` | float or null | V | detector supply monitor | synthetic; real channel TBC |
| `adc_clipping_count` | uint or null | count | ADC/capture logic | synthetic; real channel TBC |
| `clock_status` | enum | `OK` / `LOST` / `UNKNOWN` | clock monitor | synthetic; real channel TBC |
| `pulse_status` | enum | `OK` / `DEGRADED` / `UNKNOWN` | laser sync monitor | synthetic; real channel TBC |
| `configuration_id` | string | — | approved config manifest | synthetic; real manifests TBC |
| `calibration_id` | string | — | calibration record | synthetic; real records TBC |
| `calibration_age_s` | uint or null | s | controller/evidence | synthetic; real TBC |
| `schema_version` | string | `pea-telemetry/0.1` | code constant | implemented |

Fields from the plan's wider telemetry inventory that are **not** in the implemented vector yet (TBC with the
host laboratory): `job_id` (bound separately in the evidence record), `sample_rate_hz`, local monotonic and UTC
timestamps, `firmware_digest` (carried in `EvidenceContext`/evidence record, supplied by the caller and not
measured here), and any source-specific optical observable. Missing mandatory measurements are `None` and make
the envelope evaluation fail (`*_missing`), never imputed. A telemetry digest binds the object; it does not prove
sensor provenance.

## 2. Health policy v0.3 — `HealthAssessment` (implemented; demonstration parameters)

Authoritative description: `docs/protocol/EVIDENCE_PROTOCOL_V0_3.md` §2. `assess_health(payload, telemetry, ...)`
returns a frozen `HealthAssessment`; `health.policy_id = "pea-health-envelope-v0.3"`. Digest:

```text
health.report_digest = SHA-256("pea-health-report-v0.3\x00" || CBOR_canonical({
  policy_id, passed, batch_passed, sample_count, unique_count, saturation_count,
  repeated_adjacent_count, rct_cutoff, rct_max_run, rct_passed, apt_window, apt_cutoff,
  apt_max_count, apt_passed, envelope_passed, telemetry_digest, calibration_age_s,
  clock_status, pulse_status, reasons
}))
```

| Field | Type | Signed? | Meaning |
|---|---|---|---|
| `policy_id` | text | yes | health policy identifier |
| `passed`, `batch_passed`, `rct_passed`, `apt_passed`, `envelope_passed` | bool | yes | outcomes per stage; `passed == (reasons == ())` |
| `sample_count`, `unique_count`, `saturation_count`, `repeated_adjacent_count` | uint | yes | batch statistics (demo checks + diversity diagnostics) |
| `rct_cutoff`, `rct_max_run` | uint | yes | repetition-count-test cutoff (4) and longest identical-byte run observed |
| `apt_window`, `apt_cutoff`, `apt_max_count` | uint | yes | window (1024), cutoff (18) and maximum first-byte count in any full window |
| `telemetry_digest` | bytes(32) | yes | SHA-256 of canonical CBOR of the telemetry map |
| `calibration_age_s` | uint or null | yes | copied from telemetry for the signed summary |
| `clock_status`, `pulse_status` | enum text | yes | copied from telemetry for the signed summary |
| `reasons` | ordered list of text | yes | all failed check codes |

The evidence record stores only `health{passed, policy_id, report_digest}`; the gate receives the full
`HealthAssessment` (independently of the evidence) and recomputes the digest. Only restricted CBOR types appear
in the body (no floats).

**Reason codes.**

- Batch demo checks (`src/pea/health.py`): `batch_too_small` (`n < 128`), `empty_batch`, `low_byte_diversity_demo_check`,
  `high_extreme_byte_fraction_demo_check`, `high_adjacent_repeat_fraction_demo_check`.
- RCT: `rct_insufficient_samples` (`n < cutoff`), `rct_failed` (`max_run >= cutoff`).
- APT: `apt_insufficient_samples` (`n < window`), `apt_failed` (`max_count >= cutoff`).
- Envelope (`src/pea/envelope.py`): `optical_power_dbm_missing`, `optical_power_dbm_out_of_range`,
  `temperature_c_missing`, `temperature_c_out_of_range`, `detector_bias_v_missing`,
  `detector_bias_v_out_of_range`, `adc_clipping_missing`, `adc_clipping_exceeded`, `calibration_age_missing`,
  `calibration_age_exceeded`, `clock_not_ok`, `pulse_not_ok`, `configuration_not_approved`,
  `calibration_not_approved`, `telemetry_batch_id_mismatch`, `telemetry_sample_count_mismatch`,
  `telemetry_configuration_mismatch`, `telemetry_calibration_mismatch`.

**Demonstration parameters (not validated, not derived from the source):** batch thresholds `n >= 128`, unique
fraction `>= 0.20`, extreme-byte fraction `<= 0.05`, adjacent repeats `<= 0.10`; RCT/APT cutoffs computed under an
assumed 8 bits/byte with `alpha = 2^-20` (`rct_cutoff = 1 + ceil(-log2(alpha)/H) = 4`, `apt_cutoff = smallest C
with P(Binomial(1024, 2^-H) >= C) <= alpha = 18`); synthetic envelope optical power −12…−2 dBm, temperature
18…30 °C, detector bias 2.8…3.4 V, clipping count `<= 0`, calibration age `<= 7 days`, approved configs/calibrations
`synthetic-config-001` / `synthetic-calibration-001`. The APT statistic scans every sliding window, which is not
the exact NIST SP 800-90B APT; no SP 800-90B compliance or entropy claim is made.

**Synthetic/simulated fault cases (`src/pea/faults.py`):** E0 normal (SYNTHETIC); E2 attenuation / thermal drift
(SIMULATED), missing optical power (SYNTHETIC); E3 ADC clipping (SIMULATED); E4 stuck run / repeated pattern
(SYNTHETIC); E5 missing samples (SYNTHETIC), clock lost / pulse degraded (SIMULATED); E6 stale calibration /
unapproved calibration / unapproved configuration (SYNTHETIC). Reordering without a count change is not covered.

## 3. EvidenceRecord v0.3 (implemented)

`docs/protocol/EVIDENCE_PROTOCOL_V0_3.md` §3–§4 is the authoritative field list, constraints, encoding and frozen
test vector; `docs/plan/BEST_RESEARCH_PLAN.md` §3.2 is the design origin. Implemented fields: `schema_version`
(`"pea-evidence/0.3"`), `evidence_id`, `source_id`, `acquisition_id`, `configuration_id`, `calibration_id`,
`controller_id`, `firmware_digest`, `batch_id`, `job_id`, `sample_count`, `payload_digest`, `raw_digest`,
`health{passed, policy_id, report_digest}`, `counter`, `timestamp`, `policy_version`, `key_id`. Encoding is
deterministic CBOR (RFC 8949 §4.2) with domains `pea-evidence-id-v0.3\x00`, `pea-evidence-v0.3\x00` and
`pea-key-id-v0.3\x00`. The legacy MVP `Evidence` dataclass (`source_label`, `batch_id`, `job_id`, `counter`,
`payload_sha256`, `policy_version`, `health_passed`, HMAC tag) is retained only as the historical baseline; the
v0.2 evidence format and vector are historical and are superseded.

## 4. Dataset and manifest conventions

- Raw, processed and derived data live in separate directories; raw data is never overwritten.
- Every dataset has a manifest with SHA-256 checksums, size, creation command, commit hash and data-version label.
- Execution labels: `PHYSICAL`, `SIMULATED` (instrument/hardware fault emulation), `SYNTHETIC` (software-generated data/fault), `SOFTWARE_TEST`, `RTL_TEST`.
- Session (`session_id`) is the independent replication unit and must be preserved in every derived table.
