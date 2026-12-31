# Pre-registration Draft — Photonic Entropy Assurance Evaluation

| Field | Value |
|---|---|
| Document | `docs/plan/PREREGISTRATION_DRAFT.md` |
| Version | **0.1 (DRAFT, UNFROZEN — not timestamped, not registered, no DOI)** |
| Date | 31 December 2026 |
| Author | Jasmine Sultana (Jasy002) |
| Repository | `https://github.com/Jasy002/photonic-entropy-assurance` |
| Basis | `docs/plan/BEST_RESEARCH_PLAN.md` (adopted plan v2); statistical annex `experiments/protocols/STATISTICAL_ANALYSIS_PLAN.md`; fault matrix `experiments/protocols/EXPERIMENT_MATRIX.md`; protocol `docs/protocol/EVIDENCE_PROTOCOL_V0_3.md`; threat model `docs/threat_model/THREAT_MODEL.md` |
| Package at drafting | `0.6.0` (wire protocol v0.3) |
| Registration target | OSF Registries or Zenodo (choose at freeze); link the DOI here and in `README.md` |

> **Status and integrity statement.** This is a planning draft. It registers no results and closes no gate. No
> physical, host-laboratory or hardware data have been collected; all current evidence is **software-only on
> synthetic data** (`experiments/reports/ADVERSARIAL_TEST_REPORT.md`), was generated **before** any freeze, and is
> exploratory software test evidence, not confirmatory held-out evaluation. Fields marked **[AT FREEZE]** must be
> completed in the timestamped version before held-out data are collected. After freeze, changes require a dated
> amendment in section 14 with justification; thresholds and endpoints are never changed on the basis of held-out
> results.

---

## 1. Registration rule and track selection

1. This document is frozen (version 1.0, timestamped on OSF/Zenodo, DOI recorded) **before** any held-out data
   are collected or analysed. Development/calibration sessions may precede the freeze but are not part of the
   confirmatory evaluation.
2. Two evidence tracks are specified below. **Exactly one track is selected and recorded in the frozen copy**
   (section 15), together with a decision-log entry:
   - **Track P — Physical source track.** Requires Gate G1 (prior-art/patent/host-lab overlap clearance with a
     specific claim) and Gate G2 (documented telemetry route, written access/data/IP terms, baseline sessions).
   - **Track S — Software-only synthetic fallback track.** Applies if Gate G2 is not met by the end of Month 3
     (plan §7.1 fallback): the study proceeds as a labelled software/framework study; claim **C1** is reported as
     framework only and no empirical source claims are made.
   The unselected track's sections are marked *not applicable (Track X selected)* at freeze and are not analysed.
3. The confirmatory evaluation uses a **fresh randomisation seed not used in any prior exploratory run**. The
   exploratory packaged report of package 0.6.0 (seed `20261231`, 35 scenarios x 100 repetitions) predates the
   freeze and is not confirmatory evidence under this registration.
4. Data labels follow the protocol: **physical**, **simulated** and **synthetic** results are reported separately
   and never pooled.

---

## 2. Research questions, hypotheses and falsification conditions

Primary endpoints are marked ★. The wording of H1–H6 follows plan v2 §2.

| RQ | Hypothesis | Test / primary endpoint | Falsified or revised if… | Track P | Track S |
|---|---|---|---|---|---|
| RQ1 | **H1:** A telemetry set from the approved source separates nominal sessions from at least the faults where telemetry is physically affected (drift, clipping, timing/clock, config mismatch). | ★ Per-fault detection rate and false-positive rate on held-out sessions with 95% CIs; telemetry availability inventory. | A fault class produces no measurable telemetry change, or nominal-session variance overlaps faults (then narrow the claim; do not tune on held-out data). | Testable | **Not tested** (C1 framework only) |
| RQ2 | **H2:** The calibrated envelope plus source-appropriate health tests (including RCT/APT where assumptions fit) detect the chosen fault classes on held-out sessions while normal-session rejection stays below the pre-registered limit. | ★ Detection rate per fault class; false-positive rate on held-out normal sessions; calibration-to-held-out gap. | Thresholds do not transfer from development to held-out sessions, or false alarms exceed `[FPR limit — AT FREEZE]`. | Testable | **Not tested**; demonstration checks only, no source claim |
| RQ3 | **H3:** Under the stated key-protection assumption, digest/signature/freshness/job binding rejects 100% of tested modification, replay (including the restart model) and cross-job reuse attempts. | ★ Reject counts and rates across pre-specified trials; negative-path test coverage; formal protocol argument. | Any tested attack in the frozen scenario set is accepted (see decision rules, section 6), or protection depends on an unstated assumption. | Testable (software portion; shared with Track S) | **Testable** (software-only scope) |
| RQ4 | **H4:** The implemented controller (software, then FPGA/SoC where available) satisfies invariants I1–I8 for tested conditions and formal properties for the control logic. | ★ Machine-checked properties; fault-injection outcomes; bypass/TOCTOU tests; recovery tests. | Any tested invariant is violated under the stated model, an alternate data path bypasses the gate, or released bytes differ from verified bytes. | Hardware/RTL portion contingent on board/toolchain; software portion testable | **Software portion only**; no RTL/formal/hardware claim |
| RQ5 | **H5:** Hardware enforcement changes the residual attack surface relative to software-only control and incurs measurable latency, throughput, resource and power costs. | ★ Release latency p50/p95/p99, throughput, FPGA LUT/FF/BRAM/DSP/Fmax, incremental power, recovery time; ablations. | No measurable security benefit over software-only for the tested attacker, or costs make the design impractical (both reportable findings). | Contingent on hardware | **Not testable** |
| RQ6 | **H6:** A Qiskit simulator consumer using the verified interface accepts only accepted batches and refuses invalid, stale, replayed or cross-job batches. | ★ Consumer-side rejection counts and end-to-end audit-trail completeness. | Invalid batches reach the consumer, or rejection cannot be demonstrated independently of the controller. | Testable (software consumer is a seeded simulator, not quantum hardware) | **Testable** (software-only; simulator) |

---

## 3. Scope, claims and configuration arms

### 3.1 Claims under test (from plan v2 §1.2)

| ID | Claim (conditional) | Track P | Track S |
|---|---|---|---|
| C1 | Telemetry-derived operational envelope and health policy for the FONQP femtosecond-laser source, with calibrated thresholds, held-out evaluation and reported detection/false-alarm intervals. | Under test | **Framework only** — no empirical source claim |
| C2 | Evidence protocol and release-boundary construction whose safety invariants — including *released bytes = verified bytes* under an explicit adversarial buffer model — are machine-checked. | Under test (software + RTL where available) | **Software protocol portion only**; invariant checks are tests, not proofs; no buffer-boundary claim |
| C3 | End-to-end measured comparison (baseline vs software-only vs hardware-assisted) under one fault matrix, with ablations and cost metrics. | Under test | **Software-only A/B comparison in the synthetic/simulated lab only**; no hardware arm |

Non-claims (plan v2 §1.3, threat model §5) apply in both tracks: no new photonic entropy-generation mechanism, no
quantum certification, no extractor, no generic QTEE/HSM, no universal side-channel or physical-attack
resistance, no claim that statistical tests prove entropy, no claim that an FPGA is automatically a root of
trust, and **no novelty claim until G1 clearance is documented**.

### 3.2 Configurations (plan v2 §5.1)

| Arm | Definition | Track P | Track S |
|---|---|---|---|
| **A — Baseline** | Existing source and processing path without the assurance layer (no health policy gate, no evidence verification, no freshness/job binding). | Yes | Yes — unassured synthetic pipeline delivering to the consumer |
| **B — Software assurance** | Source-appropriate monitor, signed evidence, persistent freshness/job binding, software release policy (the protocol v0.3 stack at the time of freeze; exact commit recorded in the frozen copy). | Yes | Yes |
| **C — Hardware-assisted** | Same policy with the release decision enforced by FPGA/SoC at the data boundary. | Only if hardware and toolchain exist (else arm omitted with rationale) | **Not available** |

Source and conditioner are kept unchanged across arms so any measured difference is attributable to the
assurance layer. **[AT FREEZE: record the exact stack commit/tag, policy id and health-policy id used for arm B;
record hardware/RTL version, if any, for arm C.]**

---

## 4. Conditions: fault matrix and execution labels

Labels: **PHYSICAL** = laboratory perturbation under written approval and safety limits; **SIMULATED** =
deterministic synthetic/simulated telemetry or injected metadata; **SOFTWARE_TEST** = adversarial unit/integration
test of the protocol stack. Physical, simulated and synthetic results are reported separately.

| ID | Scenario | Track P execution label | Track S execution label | Expected control / detector | Primary endpoint |
|---|---|---|---|---|---|
| E0 | Normal operation / valid batch | PHYSICAL | SYNTHETIC | Accept; baseline latency/throughput | FPR (valid rejection), acceptance, latency |
| E1 | Startup / reset sequence | SOFTWARE_TEST / RTL_TEST | SOFTWARE_TEST | No release before self-test and state recovery (I6) | Rejection counts; invariants |
| E2 | Approved optical attenuation / drift | PHYSICAL (with lab approval) | SIMULATED | Envelope / drift check | Detection rate; FPR |
| E3 | ADC clipping / saturation | PHYSICAL if accessible, else SIMULATED | SIMULATED | Saturation and range checks | Detection rate; FPR |
| E4 | Repeated / stuck samples | SIMULATED (physical only with approval) | SIMULATED / SYNTHETIC | RCT/APT-style and source-specific checks | Detection rate; FPR |
| E5 | Missing / reordered samples, timing irregularity | SIMULATED | SIMULATED | Sequence / count / timing checks | Detection rate; FPR |
| E6 | Calibration / configuration mismatch | SIMULATED (injected metadata fault) | SIMULATED | Approved-ID checks | Detection rate; FPR |
| E7 | Replay of previously valid batch (same session and across restart) | SOFTWARE_TEST | SOFTWARE_TEST | Counter/ledger + batch state | Rejection rate |
| E8 | Post-signature batch modification | SOFTWARE_TEST | SOFTWARE_TEST | Digest mismatch / signature verification | Rejection rate |
| E9 | Cross-job batch substitution | SOFTWARE_TEST | SOFTWARE_TEST | Job binding | Rejection rate |
| E10 | Host says PASS / controller says FAIL | System integration test | SOFTWARE_TEST (synthetic/simulated) | Independent fail-closed gate | Rejection rate; invariant |
| E11 | Reset / power loss during transaction; audit/ledger rollback | Fault injection (and hardware test if available) | SOFTWARE_TEST (simulated crash boundaries, rollback relative to a signed checkpoint) | Safe state and recovery | Refusal/invariant counts |
| E12 | Invalid signature or unavailable key | SOFTWARE_TEST | SOFTWARE_TEST | Fail-closed denial | Rejection rate |

**[AT FREEZE — Track P only: record fault-injection points, magnitudes, durations, safety limits, laboratory
approval reference and the injection-order randomisation seed. Track S: record the scenario list, variant
cycling rule, per-scenario repetition count and the fresh seed.]** Reordering/timing anomalies that do not change
sample counts are explicitly listed as not covered unless a source-specific check is added before freeze.

---

## 5. Unit of analysis and design

- **Unit of replication:** the independent acquisition session / run (`session_id`), never an individual byte or
  batch. Batches within a session are correlated and reported as counts within session. For software adversarial
  tests the unit is one seeded trial within a scenario, with the scenario as stratum.
- **Development vs held-out:** calibration/threshold selection uses development sessions only; held-out sessions
  are disjoint (ideally different days/operating periods) and are analysed once after freeze.
- **Randomisation:** fault-injection order is randomised where safe and meaningful; the seed is recorded in the
  run manifest and in the frozen copy. **[AT FREEZE: seed(s) — must not reuse exploratory seeds.]**
- **Blinding/labelling:** every run manifest records commit, configuration arm, policy/health-policy ids,
  dataset/session ids, operator and execution label (PHYSICAL / SIMULATED / SYNTHETIC).
- **Batches per session:** **[AT FREEZE: target number of sessions and batches per session for Track P; target
  repetitions per scenario for software scenarios].**

---

## 6. Endpoints and decision rules

### 6.1 Primary (★) and secondary endpoints (from the statistical annex)

| Priority | Endpoint | Definition | Stratified by |
|---|---|---|---|
| ★ Primary | Per-class detection rate (recall) | TP / (TP + FN) for each fault class E2–E6 where physically/synthetically applicable | Fault class, configuration (B, C) |
| ★ Primary | False-positive rate (FPR) | Valid batches rejected / valid batches tested (E0) | Configuration, session |
| ★ Primary | Adversarial rejection rate | Rejected attempts / total attempts for E7–E9, E11, E12 software scenarios | Attack scenario, restart boundary |
| ★ Primary | Consumer invalid-acceptance | Invalid batches reaching the consumer / invalid batches presented (target 0) | — |
| ★ Primary | Release latency | Batch-ready to release/deny decision; p50, p95, p99 | Configuration, batch size, load |
| ★ Primary | Throughput | Accepted bytes/s and batches/s at the stated batch size and hardware | Configuration |
| Secondary | Detection latency | Fault onset/availability to decision | Fault class |
| Secondary | Recovery time | Fault/reset to safe resumed operation | Fault class, reset point |
| Secondary | Resource cost | CPU, memory, FPGA LUT/FF/BRAM/DSP, Fmax, incremental power (only if measured on target board/toolchain) | Configuration |
| Secondary | Audit size and traceability | Bytes per decision; fraction of batches with a complete evidence chain | Configuration |

### 6.2 Pre-specified decision rules

- **H1/H2 (Track P):** supported only if the held-out lower confidence bound for detection of each declared
  physical fault class exceeds `[detection target — AT FREEZE]` and the held-out FPR upper confidence bound is at
  or below `[FPR limit — AT FREEZE]`. Failure for any class is reported as a negative result for that class; the
  claim is narrowed only with a recorded amendment and new held-out data. In Track S these hypotheses are marked
  *not tested*.
- **H3:** refuted for the frozen software scenario set if **any** trial in any frozen modification, replay,
  substitution, cross-job or key/signature scenario is accepted or raises an uncaught exception; supported only
  if zero attacks are accepted across all frozen trials with the stated invariant (untouched valid bundle still
  accepted; no freshness state consumed on denial where specified) and the overall 95% one-sided Clopper–Pearson
  lower bound meets `[minimum LB — AT FREEZE]` (planning anchor: 0.999 at 3,500 zero-failure trials; 0.99 at 300).
- **H4:** refuted for the stated software scope if any tested invariant I1–I8 fails, a tokenless or pre-self-check
  release succeeds, or a configured rollback/recovery check is bypassed in the frozen tests. No formal-proof or
  RTL claim is made unless machine-checked artefacts exist and are reported separately as *proved / assumed /
  tested* (plan §3.4).
- **H5:** not testable in Track S; in Track P reported descriptively with intervals and no binary
  "security improved" claim beyond the tested attacker model.
- **H6:** refuted if any invalid, stale, replayed or cross-job bundle is accepted by the consumer in the frozen
  end-to-end trials, or if an end-to-end audit trail is incomplete under the stated software crash model.

---

## 7. Threshold selection and calibration procedure

1. Health-policy thresholds (envelope limits and RCT/APT parameters) are derived only on development sessions
   using the pre-specified procedure in the statistical annex and documented physical/acquisition rationale;
   RCT/APT cutoffs follow the NIST SP 800-90B procedure where its assumptions fit and are recorded with the
   assumption check. **[AT FREEZE — Track P: record the calibration rule (e.g., coverage quantile and one-sided
   tolerance), minimum development sessions and the policy version identifiers.]**
2. Any change to thresholds, policy ids or scenario definitions after freeze requires a dated amendment and a
   new, untouched held-out evaluation; thresholds are never tuned on held-out data.
3. Track S keeps the demonstration parameter values of health policy v0.3 (`docs/protocol/EVIDENCE_PROTOCOL_V0_3.md`
   §2) and makes **no** calibrated-detection or entropy claim. Software adversarial tests do not depend on
   calibration.
4. Missing telemetry or mandatory input is FAIL/UNKNOWN for release; it is never imputed.

---

## 8. Sample size and precision (planning anchors)

These are planning anchors from the statistical annex, not commitments to observed values. Final sample sizes
are recorded at freeze before data collection.

- **FPR:** to estimate an FPR near 1% with a 95% Clopper–Pearson half-width of about ±0.5 percentage points
  requires ≈1,520 valid batches; for ±1 percentage point, ≈380 valid batches. With zero observed failures,
  *n* = 300 valid batches gives a 95% one-sided upper bound of ≈1% (rule of three, 3/*n*). Choose the target
  from the operational false-alarm budget.
- **Detection rate:** 30/30 fault instances give a 95% Clopper–Pearson lower bound of ≈88.4%; 50/50 gives ≈92.9%.
- **Latency/throughput:** quantiles with bootstrap 95% CIs resampling at session level (≥2,000 resamples),
  stating the measurement harness, clock source, warm-up and load.
- **Software adversarial scenarios:** zero failures in *n* trials give a one-sided 95% lower bound
  `1 − 0.05^(1/n)` (≈0.9705 at n = 100 per scenario; ≈0.9991 at n = 3,500 overall).
  **[AT FREEZE: per-scenario repetitions, scenario count and pass threshold; do not reuse the exploratory seed
  `20261231`.]**

---

## 9. Planned comparisons and multiplicity

- Configurations A/B/C are compared on the same sessions/batches where possible (paired); report effect sizes
  with bootstrap CIs rather than only p-values.
- If hypothesis tests are used, the primary comparison family is pre-specified and multiplicity is controlled
  with Holm correction within that family; exploratory analyses are labelled as such.
- FPR/detection trade-offs for score-based checks are reported as ROC/PR curves with pre-selected operating
  points; deterministic interlocks remain for critical conditions.
- Exploratory results (including all package ≤ 0.6.0 evidence) are reported separately from confirmatory
  held-out results and are not used to select thresholds after freeze.

---

## 10. Analysis methods

- Proportions: exact binomial (Clopper–Pearson) 95% CIs per class and configuration; numerators and denominators
  always stated. Zero observed failures ⇒ report an upper bound; never "zero error probability".
- Latency/throughput/resource metrics: quantiles, bootstrap over sessions, measurement methodology stated.
- Missing data/telemetry: treated as FAIL/UNKNOWN for release; per-session missingness reported; no silent
  imputation.
- Software trials: per-scenario counts, observed reason codes, invariant checks and exact one-sided bounds;
  accepted/raising trials counted as failures of the scenario (blocked only when denied without exception and
  the invariant holds).
- Reporting: all pre-registered endpoints reported regardless of outcome; negative and null findings included;
  deviations from the frozen protocol listed in section 14 and in the manuscript.

---

## 11. Ablations (exploratory unless pre-registered as primary)

On a fixed evaluation subset, one at a time: remove (1) telemetry envelope, (2) RCT/APT-style checks,
(3) calibration-version check, (4) batch/evidence digest binding, (5) signature verification, (6) freshness
counter/ledger, (7) job binding, (8) key-lifecycle denial, (9) hash-chained audit, (10) signed audit/ledger
checkpoint, (11) hardware gate (Track P/C only), (12) immutable buffer ownership (Track P/C only). Report the
property lost and the metric change per ablation.

---

## 12. Exclusions and deviations

- Pre-specified exclusion rules: invalid run manifests (missing commit/config/dataset ids), operator error
  during injection, equipment failure unrelated to the experiment, and runs failing integrity checks before
  analysis. **[AT FREEZE — Track P: add any laboratory-specific rules.]**
- Every excluded run and every deviation from this protocol is reported with its reason; exclusions never
  depend on the outcome.
- Failed/aborted analysis code runs, crashes and environment differences are disclosed; analysis code is
  committed and tagged before held-out results are inspected.

---

## 13. Data, code, ethics and governance

- No fabricated data, no invented performance numbers, no selective omission of failed runs, no simulation
  presented as physical validation.
- Raw laboratory data, private keys, tokens and credentials never enter version control. Store lab data under
  the written host agreement; the public repository holds synthetic/demo content, manifests, hashes and
  synthetic/simulated artefacts only (repository public since 31 December 2026, D-013; visibility is not IP or
  novelty clearance).
- Demo and TEST-ONLY keys in `tests/` are non-production fixtures.
- Safety: all physical perturbations require written laboratory approval and stated safety limits; no
  perturbation is performed without them.
- Roles, authorship, IP and publication terms follow the written host-lab agreement (pending, Gate G1).

---

## 14. Freeze record and amendments log

**Freeze block (to be completed in the timestamped version only):**

| Field | Value |
|---|---|
| Frozen version | **[AT FREEZE]** e.g. 1.0 |
| Track selected | **[AT FREEZE]** P or S, with decision-log entry id |
| Freeze date (UTC) | **[AT FREEZE]** |
| OSF/Zenodo DOI or registration URL | **[AT FREEZE]** |
| Repository commit / tag of analysis code and arms | **[AT FREEZE]** |
| Document SHA-256 recorded in registration | **[AT FREEZE]** |
| Frozen thresholds / sample sizes / seeds | **[AT FREEZE]** (or reference to the frozen table appended to this document) |
| Signed by (author) | **[AT FREEZE]** |

**Amendments after freeze** (append-only; each amendment states what changed, why, when, and its effect on
endpoints; any change after seeing held-out data invalidates that evaluation):

| Amendment | Date (UTC) | Section | Change | Justification | Effect on confirmatory analysis |
|---|---|---|---|---|---|
| — | — | — | none yet (document unfrozen) | — | — |

---

## 15. Pre-registration checklist at freeze

- [ ] Track selected (P or S) and recorded with the supporting Gate G1/G2 decision
- [ ] RQs, hypotheses H1–H6 and falsification conditions frozen
- [ ] Fault classes, injection points, labels and (Track P) safety limits frozen
- [ ] Primary/secondary endpoints and threshold-selection procedure frozen
- [ ] Numeric targets and sample sizes justified and recorded
- [ ] Planned comparisons, CIs and multiplicity handling frozen
- [ ] Exclusion rules frozen
- [ ] Fresh seeds recorded (not used in exploratory runs)
- [ ] Analysis code committed with a version tag; frozen stack/policy/health-policy ids recorded
- [ ] Timestamped record created (OSF/Zenodo), DOI linked in this file and `README.md`
- [ ] No held-out data analysed before freeze
