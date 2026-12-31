# Statistical Analysis Plan (pre-registration draft)

Status: draft to be frozen and timestamped (OSF or Zenodo) **before** held-out data collection. Once frozen, changes are logged as dated amendments with justification.

Companion: `docs/plan/PREREGISTRATION_DRAFT.md` (v0.1, unfrozen) is the registration-ready parent document — track selection (P physical / S software-only synthetic fallback), hypotheses H1–H6, endpoints, decision rules, freeze block and checklist — and references this file as its statistical annex. Neither document is frozen, timestamped or registered yet.

## 1. Objectives and endpoints

| Priority | Endpoint | Definition | Stratified by |
|---|---|---|---|
| Primary | Per-class detection rate (recall) | TP / (TP + FN) for each fault class E2–E6 (where physically/synthetically applicable) | Fault class, configuration (B, C) |
| Primary | False-positive rate (FPR) | Valid batches rejected / valid batches tested (E0) | Configuration, session |
| Primary | Adversarial rejection rate | Rejected attempts / total attempts for E7–E9, E12 | Attack scenario, restart boundary |
| Primary | Consumer invalid-acceptance | Invalid batches reaching the Qiskit consumer / invalid batches presented (target 0) | — |
| Primary | Release latency | Time from batch-ready to release/deny decision; report p50, p95, p99 | Configuration, batch size, load |
| Primary | Throughput | Accepted bytes/s and batches/s under stated batch size and hardware | Configuration |
| Secondary | Detection latency | Fault onset/availability to decision | Fault class |
| Secondary | Recovery time | Fault/reset to safe resumed operation | Fault class, reset point |
| Secondary | Resource cost | CPU, memory, FPGA LUT/FF/BRAM/DSP, Fmax, incremental power (only if measured on target board/toolchain) | Configuration |
| Secondary | Audit log size and traceability coverage | Bytes per decision; fraction of batches with complete evidence chain | Configuration |

## 2. Unit of analysis and design

- Unit of replication: **independent acquisition session / run** (`session_id`), not the individual byte or batch. Batches within a session are correlated and reported as counts within session.
- Development data (calibration/threshold selection) and held-out evaluation data come from disjoint sessions, ideally different days/operating periods.
- Fault instances within a class are independent injections; where safe and meaningful, injection order is randomised with a recorded seed.
- Physical, simulated and synthetic experiments are analysed and reported separately; no pooling of physical and simulated results.

## 3. Sample size and precision (illustrative anchors)

- **False-positive rate:** to estimate an FPR near 1% with a 95% Clopper–Pearson half-width of about ±0.5 percentage points requires ≈1,520 valid batches. If the acceptable bound is ±1 percentage point, ≈380 valid batches suffice. With zero observed failures, *n* = 300 valid batches yields a 95% one-sided upper bound of ≈1% (rule of three: 3/n). Choose the target before data collection based on the operational false-alarm budget.
- **Detection rate:** with 30 fault instances, observing 30/30 gives a 95% Clopper–Pearson lower bound of ≈88.4%; with 50/50 it is ≈92.9%. If a higher lower bound is required, increase the number of independent fault instances (or sessions) in advance.
- **Latency/throughput:** report quantiles with bootstrap 95% CIs resampling at session level (≥2,000 resamples) and state the measurement harness, clock source, warm-up and load.

These are planning anchors, not commitments to a particular observed value.

## 4. Analysis methods

- Proportions: exact binomial (Clopper–Pearson) 95% CIs per class and configuration; report numerator/denominator explicitly. Zero observed failures ⇒ report upper bound, never "zero error probability".
- Comparisons between configurations (A vs B vs C) for latency/throughput: paired by session/batch where possible; report effect sizes with bootstrap CIs rather than only p-values. If hypothesis tests are used, pre-specify them and state multiplicity handling (e.g., Holm correction within a family of primary comparisons).
- FPR/detection trade-off for any score-based check: report ROC/PR curves and pre-selected operating points; deterministic safety interlocks remain for critical conditions.
- Threshold calibration: thresholds learned only on development sessions; held-out sessions used once for the final evaluation.
- Missing data/telemetry: missing mandatory sensor data is treated as FAIL/UNKNOWN for release; for offline analysis report missingness per session and never impute silently.
- Exclusions: pre-specify rules (e.g., invalid run manifests, operator error during injection, equipment failure unrelated to the experiment); report all exclusions and deviations.

## 5. Ablations

Perform the one-at-a-time ablations listed in `EXPERIMENT_MATRIX.md` on a fixed evaluation subset; report the property loss and the metric change per ablation. Ablations are exploratory unless listed as primary.

## 6. Pre-registration checklist

- [ ] RQs, hypotheses H1–H6 and falsification conditions frozen
- [ ] Fault classes, injection points, labels and safety limits frozen
- [ ] Primary/secondary endpoints and threshold-selection procedure frozen
- [ ] Sample sizes justified and recorded
- [ ] Planned comparisons, CIs and multiplicity handling frozen
- [ ] Exclusion rules frozen
- [ ] Analysis code committed with a version tag
- [ ] Timestamped record created (OSF/Zenodo) and linked in README
