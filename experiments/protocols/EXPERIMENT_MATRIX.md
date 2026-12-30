# Experiment Matrix (E0–E12)

Status: protocol v0.2 draft. Every injected condition gets a pre-assigned label and expected detector before execution. Physical perturbations require written laboratory approval and safety limits. Simulated and synthetic faults are reported separately from physical measurements.

| ID | Scenario | Execution label(s) | Expected control / detector | Primary readout | Software prototype coverage (protocol v0.2, updated 31 Dec 2026) |
|---|---|---|---|---|---|
| E0 | Normal operation / valid batch | PHYSICAL or SYNTHETIC (labelled) | None; accept and release | Acceptance rate, latency, throughput | Synthetic accept path tested (unit + demo) |
| E1 | Startup and reset sequence | SOFTWARE_TEST / RTL_TEST / PHYSICAL | No release before self-test and state recovery (I6) | Release attempts before SELF_CHECK completion must be denied | Software: release before `self_check` denied (`self_check_required`); `reset()` returns to `BOOT` and requires `self_check`; tested (no RTL/physical) |
| E2 | Approved optical attenuation / drift | PHYSICAL only with lab approval; else SIMULATED (labelled) | Calibrated telemetry envelope / drift check | Detection rate, false-positive rate | Not implemented (demo health checks only) |
| E3 | ADC clipping / saturation | PHYSICAL if accessible; else SIMULATED | Saturation counters, range checks, batch denial | Detection of clipped/saturated batches | Partial: extreme-byte fraction demo check rejects all-0x00/0xFF payloads |
| E4 | Repeated / stuck samples | SYNTHETIC fault injection; safe physical only with approval | RCT / APT and source-specific diagnostics | Detection and detection delay | Partial: adjacent-repeat and diversity demo checks |
| E5 | Missing / reordered samples, timing irregularity | SYNTHETIC fault injection | Sequence/count/timing validation | Reject malformed batch | Not implemented |
| E6 | Calibration / configuration mismatch | Injected metadata fault | Approved-ID checks in signed evidence | Denial with `config`/`calibration` reason | Software: `configuration_not_approved`, `calibration_not_approved`, health-policy and policy-version mismatches denied; tested |
| E7 | Replay of previously valid batch (same session and across restart) | Adversarial test (software) | Persistent counter/ledger + consumed-batch state | Replay rejection count/rate; restart model behaviour | Software: persistent JSON ledger; replay denied on same gate, after gate restart, and after reset + self-check (tests); no rollback-resistant/hardware storage yet |
| E8 | Post-signature batch modification | Adversarial test (software) | Digest mismatch | Rejection with `payload_digest_mismatch` | Implemented and tested in gate and consumers; demo isolates it with a fresh unconsumed batch |
| E9 | Cross-job batch substitution | Adversarial test (software) | Signed `job_id` binding and consumer-side check | Rejection with `job_id_mismatch` | Implemented and tested in gate and consumers (incl. `expected_job_id` mismatch) |
| E10 | Host says PASS / controller says FAIL | System integration test | Independent fail-closed controller decision | Gate blocks release despite host status | Software only: host-supplied health report is recomputed and checked against signed digest; signed PASS flag alone is insufficient. No separate host/gate hardware split yet |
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
