# Experiment Matrix (E0–E12)

Status: protocol v0.3 draft. Every injected condition gets a pre-assigned label and expected detector before execution. Physical perturbations require written laboratory approval and safety limits. Simulated and synthetic faults are reported separately from physical measurements.

| ID | Scenario | Execution label(s) | Expected control / detector | Primary readout | Software prototype coverage (protocol v0.3, updated 31 Dec 2026) |
|---|---|---|---|---|---|
| E0 | Normal operation / valid batch | PHYSICAL or SYNTHETIC (labelled) | None; accept and release | Acceptance rate, latency, throughput | Synthetic accept path tested (unit + demo) through health policy v0.3 with in-range synthetic telemetry; `FaultCase` E0/normal is the labelled synthetic baseline |
| E1 | Startup and reset sequence | SOFTWARE_TEST / RTL_TEST / PHYSICAL | No release before self-test and state recovery (I6) | Release attempts before SELF_CHECK completion must be denied | Software: release before `self_check` denied (`self_check_required`); `reset()` returns to `BOOT` and requires `self_check`; tested (no RTL/physical) |
| E2 | Approved optical attenuation / drift | PHYSICAL only with lab approval; else SIMULATED (labelled) | Calibrated telemetry envelope / drift check | Detection rate, false-positive rate | **Scaffold only (software, non-physical):** `faults.py` E2 variants `attenuation` and `thermal_drift` (SIMULATED) trip `optical_power_dbm_out_of_range` / `temperature_c_out_of_range`; `missing_optical_power` (SYNTHETIC) trips `optical_power_dbm_missing`. Envelope limits are demonstration values, not calibrated; no physical drift test and no held-out FPR/detection estimate |
| E3 | ADC clipping / saturation | PHYSICAL if accessible; else SIMULATED | Saturation counters, range checks, batch denial | Detection of clipped/saturated batches | **Scaffold only (software, non-physical):** E3 `adc_clipping` (SIMULATED) trips `adc_clipping_exceeded`; its extreme payload also trips extreme-byte demo and APT checks. Real ADC clipping counter not instrumented |
| E4 | Repeated / stuck samples | SYNTHETIC fault injection; safe physical only with approval | RCT / APT and source-specific diagnostics | Detection and detection delay | **Demonstration checks (software, synthetic):** E4 `stuck_run` trips `rct_failed` (+ `apt_failed`); `repeated_pattern` trips `apt_failed`. Cutoffs are derived under an assumed 8 bits/byte (RCT 4, APT 18, alpha 2^-20); APT scans sliding windows; not SP 800-90B validation; detection delay not yet characterised statistically |
| E5 | Missing / reordered samples, timing irregularity | SYNTHETIC fault injection | Sequence/count/timing validation | Reject malformed batch | **Partial (software):** `missing_samples` (SYNTHETIC) trips `telemetry_sample_count_mismatch`; `clock_lost` / `pulse_degraded` (SIMULATED) trip `clock_not_ok` / `pulse_not_ok`. **Sample reordering without a count change and timing jitter are not covered** (need lab sequence/timing instrumentation) |
| E6 | Calibration / configuration mismatch | Injected metadata fault | Approved-ID checks in signed evidence and telemetry envelope | Denial with `config`/`calibration` reason | Software v0.3: `configuration_not_approved`, `calibration_not_approved`, health-policy and policy-version mismatches denied (tested); synthetic E6 variants add envelope `calibration_age_exceeded`, `calibration_not_approved`, `configuration_not_approved`. Real manifests/calibration records await lab access |
| E7 | Replay of previously valid batch (same session and across restart) | Adversarial test (software) | Persistent counter/ledger + consumed-batch state | Replay rejection count/rate; restart model behaviour | Software: persistent JSON ledger; replay denied on same gate, after gate restart, and after reset + self-check (tests); no rollback-resistant/hardware storage yet |
| E8 | Post-signature batch modification | Adversarial test (software) | Digest mismatch | Rejection with `payload_digest_mismatch` | Implemented and tested in gate and consumers; demo isolates it with a fresh unconsumed batch |
| E9 | Cross-job batch substitution | Adversarial test (software) | Signed `job_id` binding and consumer-side check | Rejection with `job_id_mismatch` | Implemented and tested in gate and consumers (incl. `expected_job_id` mismatch) |
| E10 | Host says PASS / controller says FAIL | System integration test | Independent fail-closed controller decision | Gate blocks release despite host status | Software only: host-supplied `HealthAssessment` (v0.3) is recomputed and checked against the signed health digest, policy id and evidence PASS flag; a signed PASS flag alone is insufficient. No separate host/gate hardware split yet |
| E11 | Reset during transaction | Fault injection (software model / RTL / board) | Sticky fault state, safe recovery (I6, I7) | No release until authorised recovery | Partial (software): injected ledger commit failure → sticky `FAULT`; wrong/missing recovery token and corrupt ledger block recovery; valid token + reloaded ledger restores service. Reset timing across every state and RTL/board pending |
| E12 | Invalid signature or unavailable key | Adversarial test | Signature verification failure or missing-key error blocks release | Denial; no crash on malformed input | Software: bad/malformed signatures and untrusted keys rejected without crashing; corrupt/missing ledger faults gate. Runtime key-removal and rotation paths not yet modelled |

## Per-experiment record (required fields)

For each run: `run_id`, date/time/timezone and clock source, git commit, config hash, dataset/session ID, source status (physical / synthetic / simulated), fault class and injection point, batch size, policy version, key mode (test key / lab key reference — never the key itself), outcome and reason code, latency/throughput counters, deviations/notes. Template: `experiments/run_manifests/RUN_MANIFEST_TEMPLATE.md`.

## Ablation list

Remove one mechanism at a time and report which property breaks:

1. Telemetry / operational envelope
2. RCT / APT and source-specific health checks
3. Calibration/config versioning
4. Batch digest verification
5. Evidence signature
6. Persistent freshness counter / ledger
7. Job binding
8. Hardware gate (compare software-only B vs C)
9. Immutable buffer / release-boundary verification (TOCTOU protection)

## Minimum trial counts (working defaults until the analysis plan is finalised)

- Adversarial protocol tests (E7–E9, E12): ≥100 repetitions per attack scenario across fresh controller states and restart boundaries; target 100% rejection with exact 95% lower bound reported.
- Normal-operation sessions (E0): enough independent sessions and valid batches to meet the false-alarm budget in `STATISTICAL_ANALYSIS_PLAN.md`.
- Fault classes (E2–E6): ≥30 independent fault instances per class where feasible, reported with exact CIs; pilot data may adjust counts before the held-out phase (pre-registered).
