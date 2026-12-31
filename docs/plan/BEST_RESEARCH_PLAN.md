# Best Research Plan (v2, adopted)

**Project:** Hardware-Assisted Runtime Assurance and Provenance for Photonic Physical Entropy in Quantum-Computing Workflows
**Supersedes:** planning sections of the v1 roadmap for execution purposes; the original proposal and roadmap remain the archival scholarly record in `docs/proposal/` and `docs/roadmap/`.
**Status:** Plan of record, adopted 31 December 2026. All targets below are hypotheses to be tested, not results.
**Companion documents:** review and verification evidence in `docs/review/PROPOSAL_AND_PLAN_REVIEW.md`; threat table in `docs/threat_model/THREAT_MODEL.md`; experiment matrix in `experiments/protocols/EXPERIMENT_MATRIX.md`; analysis plan in `experiments/protocols/STATISTICAL_ANALYSIS_PLAN.md`.

**Implementation status note (31 December 2026, package 0.6.0):** software-only increments exist for part of WP3-WP5 (health policy v0.3 with a demonstration envelope, RCT/APT-style checks and a synthetic fault generator; evidence protocol v0.3; gate, ledger, audit and consumers; software key-lifecycle registry with rotation/revocation/runtime removal; a hash-chained audit log verified at gate startup/recovery; software-signed local audit/ledger checkpoints (`pea-audit-checkpoint/0.1`) with operator key loading and `run_audit_checkpoint.py`, verified at gate startup/recovery when configured; repeatable 35-scenario adversarial harness with generated report `experiments/reports/ADVERSARIAL_TEST_REPORT.md`; software restart/reset/simulated-crash semantics and tests) - see `docs/protocol/EVIDENCE_PROTOCOL_V0_3.md` and `docs/status/IMPLEMENTATION_STATUS.md`. Everything below remains the target plan. Not yet done or not yet substantiated: WP1 full-text read of FONQP 2026 + supplement and non-public HSM-QCC material, patent search, host-lab access, written access/data/IP terms and a cleared novelty memo (the literature matrix has 22 metadata-verified entries, L01–L22, D-020; clause-level reading notes exist for NIST SP 800-90B + errata and ETSI TR 104 171, D-021; section-level related-work notes exist for QEnclave and the QTEE review, with the HSM-QCC public page read in full, D-022; section/clause-level notes exist for audit-log prior art (Schneier & Kelsey read in full from the author-hosted PDF, Crosby & Wallach at section level, RFC 6962 at selected sections) and standard primitives (RFC 8032, RFC 8949 selected clauses), D-023; the novelty/prior-art memo is draft v0.3 only and does not close G1; matrix entries L01–L02 and L08–L17 remain metadata/abstract-level); WP2 baseline sessions; calibration of envelope/RCT/APT thresholds on development sessions and the frozen pre-registration; protected key custody (secure element/HSM or lab key procedure), externally protected audit anchoring (checkpoint key off the host, external timestamping/transparency log) and multi-writer/recovery rules beyond the local software registry, unkeyed audit chain and local software-signed checkpoint; hardware-backed rollback/power-loss durability and TOCTOU buffer ownership (WP6/G4); WP6 RTL/formal proofs; WP7 physical fault-matrix evaluation and held-out data; WP8 manuscript/figures. Start-list items 5 and 7 exist as unfrozen working drafts: the bounded claim register and G3 review pack `docs/review/GATE_G3_EVIDENCE_PACK.md` and the pre-registration draft `docs/plan/PREREGISTRATION_DRAFT.md` (D-019; not frozen, timestamped or registered; track selection and numeric thresholds left to freeze after G1/G2). Gate G3 software evidence is assembled for review in that pack; no gate is claimed closed and no physical data, hardware result or formal proof exists yet.

---

## 1. One-page summary

### 1.1 Thesis

For a characterised femtosecond-laser photonic physical entropy source, a **source-specific health envelope**, combined with a **canonical evidence record bound to the exact delivered bytes, source/configuration state, freshness token and consumer job**, and enforced by a **fail-closed release controller at the data boundary**, will block defined classes of invalid entropy delivery to a quantum-computing workflow — with its security properties formally checked and its detection, false-alarm, latency and resource costs measured.

### 1.2 What is genuinely new (conditional on overlap clearance)

| ID | Claim | Why it is not generic prior art | Falsified if… |
|---|---|---|---|
| **C1** | A telemetry-derived operational envelope and health policy for the FONQP femtosecond-laser source, with calibrated thresholds, held-out evaluation and reported detection/false-alarm intervals. | Requires source-specific measurements and calibration not available in standards or other papers. | Telemetry cannot separate chosen fault classes from normal drift at a useful false-alarm rate, or lab access is never obtained. |
| **C2** | An evidence protocol and release-boundary construction whose safety invariants — including *released bytes = verified bytes* under an explicit adversarial buffer model — are machine-checked. | The formal TOCTOU-free boundary property plus concrete protocol, not the generic idea of attestation. | Invariants cannot be verified for the implemented boundary, or the boundary is shown bypassable in the tested architecture. |
| **C3** | End-to-end measured comparison (baseline vs software-only vs hardware-assisted) under one fault matrix, with ablations and cost metrics. | Source-linked, reproducible evaluation of the complete chain, not a component demonstration. | No measurable difference between configurations, or evaluation cannot be run reproducibly. |

### 1.3 What this project does not claim

No new photonic entropy-generation mechanism, no quantum certification, no new extractor, no generic QTEE/HSM, no universal side-channel or physical-attack resistance, no claim that statistical tests prove entropy, no claim that an FPGA is automatically a root of trust, and no claim of novelty until the prior-art and host-lab overlap check is documented. The Borel Selector and the existing source/conditioner are preserved as a fixed baseline.

### 1.4 Scope

- **In scope:** synthetic software MVP (done), source characterisation and health policy, evidence protocol and persistent freshness state, software release controller, Qiskit simulator consumer integration, optional FPGA/SoC release gate with formal invariants, controlled fault-injection evaluation.
- **Out of scope initially:** modifying the laser/detector/conditioner, production key management and PKI, physical tamper resistance, side-channel attacks, post-quantum signatures (separate extension), real quantum-processor integration.

---

## 2. Research questions, hypotheses and decision criteria

Each hypothesis is stated so that data can refute it. Primary endpoints are marked ★. All thresholds and decision rules are fixed before held-out evaluation.

| RQ | Hypothesis | Test / primary endpoint | Refuted (or revised) if… |
|---|---|---|---|
| **RQ1** Which physical/acquisition observables are repeatable and predictive of selected faults? | **H1:** A telemetry set from the approved source separates nominal sessions from at least the faults where telemetry is physically affected (drift, clipping, timing/clock, config mismatch). | ★ Per-fault detection rate and false-positive rate on held-out sessions with 95% CIs; telemetry availability inventory. | A fault class produces no measurable telemetry change, or nominal session variance overlaps faults (then narrow the claim, do not tune on test data). |
| **RQ2** Can a calibrated health policy detect deviations while controlling false rejection? | **H2:** The calibrated envelope + source-appropriate health tests (incl. RCT/APT where assumptions fit) detect the chosen fault classes on held-out sessions while keeping normal-session rejection below the pre-registered limit. | ★ Detection rate per fault class; false-positive rate on held-out normal sessions; calibration/held-out gap. | Thresholds cannot be transferred from development to held-out sessions, or false alarms exceed the operational limit. |
| **RQ3** Can evidence bind exact bytes to source/config/job/freshness and reject replay/substitution? | **H3:** Under the stated key-protection assumption, digest/signature/freshness/job binding rejects 100% of tested modification, replay (including restart model), and cross-job reuse attempts. | ★ Reject counts and rates across repeated trials; negative-path test coverage; formal protocol argument. | Any tested attack is accepted, or protection depends on an unstated assumption. |
| **RQ4** Can a release controller enforce the policy at the data boundary, including reset/timeout/recovery? | **H4:** The implemented controller (software, then FPGA/SoC where available) satisfies invariants I1–I8 for tested conditions and formal properties for the control logic. | ★ Machine-checked properties; fault-injection outcomes; bypass/TOCTOU tests; recovery tests. | Any invariant is violated, an alternate data path bypasses the gate, or released bytes differ from verified bytes. |
| **RQ5** What are the security and cost trade-offs? | **H5:** Hardware enforcement changes the residual attack surface relative to software-only control and incurs measurable latency/throughput/resource/power costs. | ★ Release latency p50/p95/p99, throughput, FPGA LUT/FF/BRAM/DSP/Fmax, incremental power, recovery time; ablations. | No measurable security benefit over software-only for the tested attacker, or costs make the design impractical (both are reportable findings). |
| **RQ6** Does the assurance layer prevent invalid random input from being consumed by the workflow? | **H6:** A Qiskit simulator consumer using the verified interface accepts only accepted batches and refuses invalid/stale/replayed/cross-job batches. | ★ Consumer-side rejection and end-to-end audit trail completeness. | Invalid batches reach the consumer, or rejection cannot be demonstrated independently of the controller. |

**Pre-registration:** freeze the final RQs, hypotheses, fault labels, primary endpoints, thresholds procedure and analysis code in a timestamped OSF/Zenodo record before held-out data collection.

---

## 3. Architecture, protocol and trust model

### 3.1 Entities and trust boundaries

Source `S` (photonic physical entropy source) → Acquisition `A` (detector, analogue front end, ADC, clock, capture) → Monitor `M` (telemetry + health evaluation) → Evidence authority `E` (signing key / secure element) → Controller `C` (release gate) → Consumer `Q` (quantum workflow). Host `H` orchestrates and stores but is **not trusted** to make the final release decision.

| Variant | Signing / verification | Gate | Claim strength | When to choose |
|---|---|---|---|---|
| **A** | Host signs; FPGA only gates a status flag | FPGA/SoC | Weak against malicious host (host can lie) | Only if no secure element; claims restricted to non-host attacker. |
| **B (preferred)** | Secure element / protected controller holds key and signs evidence; verification result + digest status passed to gate | FPGA/SoC gates buffer access | Stronger: host cannot forge evidence; gate enforces status/digest/job | Default target when a secure element or protected SoC key store is available. |
| **C** | FPGA verifies signature and manages counters/nonces itself | FPGA at data boundary | Strongest data-path integration; most complex and resource intensive | Doctoral extension or if crypto IP and board support exist. |

The release gate must satisfy I8 (*released bytes = verified bytes*): use an immutable buffer with ownership transfer, or verify the digest at the release boundary over the exact bytes being released. If host DMA can modify the buffer after verification, the design fails the property.

### 3.2 Evidence record (target schema v0.2)

Replaces the 7-field MVP record. Encoding: deterministic CBOR (RFC 8949 §4.2) or JCS (RFC 8785); choose one, version it, and freeze test vectors in the repository.

```text
EvidenceRecord = {
  schema_version:   "pea-evidence/0.2",
  evidence_id:      bytes,
  source_id:        text,          # approved source identifier
  acquisition_id:   text,          # acquisition configuration instance
  configuration_id: text,          # approved config manifest hash/id
  calibration_id:   text,          # calibration record id + age at acquisition
  controller_id:    text,
  firmware_digest:  bytes,         # measured firmware/bitstream identity
  batch_id:         text,
  job_id:           text,          # consumer job binding
  sample_count:     uint,
  payload_digest:   bytes,         # SHA-256 or SHA-3 over exact released bytes
  raw_digest:       bytes / null,  # optional, when raw samples may be retained
  health: {                        # summary bound by the signature
    passed: bool,
    policy_id: text,
    report_digest: bytes,          # digest over canonical full HealthReport
  },
  counter:          uint,          # persistent monotonic counter / nonce
  timestamp:        optional,      # supplementary only; clock-trust stated
  policy_version:   text,
  key_id:           text,          # supports rotation/revocation
}
```

**Signature:** Ed25519 over `"pea-evidence-v0.2" || SHA-256(canonical(EvidenceRecord))` for the classical prototype (HMAC-SHA-256 is retained only in the MVP demo and is not a digital signature). A standardised post-quantum signature is a separate, measured extension.

**Freshness:** persistent monotonic counter in secure non-volatile storage, or a durable authenticated ledger. Nonce-only schemes are insufficient without guaranteed uniqueness and consumption persistence. On loss/corruption of counter state the system fails closed until an authorised recovery procedure completes. Timestamps supplement, never replace, counters unless clock trust is justified.

**Release predicate:** `Release = HealthPass ∧ EnvelopePass ∧ CalibrationValid ∧ ConfigApproved ∧ Fresh ∧ SignatureValid ∧ DigestMatch ∧ JobMatch ∧ ControllerReady`. Missing, unknown, stale or malformed mandatory input ⇒ DENY.

### 3.3 Controller state machine

`BOOT → SELF_CHECK → WAIT_REQUEST → CAPTURE/BIND → CHECK_HEALTH → VERIFY_EVIDENCE → CHECK_FRESHNESS_AND_JOB → RELEASE | DENY → LOG/RECOVER`

Any timeout, failed check, unknown state or integrity error transitions to DENY/FAULT; FAULT is sticky until an authorised clear that re-runs self-checks. Recovery and reset semantics are part of the evaluated behaviour, not an afterthought.

### 3.4 Formal properties

| ID | Property | Verification target | Method |
|---|---|---|---|
| I1 | `release → health_passed ∧ envelope_passed` | Gate FSM | SymbiYosys / SMT |
| I2 | `release → evidence_signature_valid` (or trusted-verifier acknowledgement, stated as assumption) | Gate FSM + verifier interface contract | SymbiYosys; assumption documented |
| I3 | `release → digest_matches` | Gate FSM | SymbiYosys |
| I4 | `release → job_id == requested_job_id` | Gate FSM | SymbiYosys |
| I5 | A consumed counter/nonce is never accepted again | Freshness block + persistence model | Bounded check + protocol argument |
| I6 | After reset, no release before self-test and state recovery complete | Reset/startup FSM | SymbiYosys |
| I7 | Fault state blocks output until authorised recovery | Fault latch | SymbiYosys |
| I8 | Released bytes = bytes covered by verified digest | Buffer-ownership/DMA model | Formal model of buffer protocol; targeted DMA attack tests |

Report separately what is **proved** (control logic under stated assumptions), **assumed** (cryptographic primitive correctness, key secrecy, bus integrity), and **tested only** (system integration). If formal tools are unavailable, label the verification as simulation-based.

---

## 4. Source characterisation and health methodology

1. **Source inventory:** laser mode/pulse characteristics, optical path, detector and operating point, analogue front end, ADC resolution/sampling, clock, digitisation, raw format, extraction/conditioning, firmware versions; distinguish measured vs inferred quantities.
2. **Baseline collection:** repeated independent sessions across normal operating periods and approved operating points; preserve raw samples and metadata; the independent session/acquisition run is the unit of replication, not the individual sample.
3. **Entropy assessment:** follow the NIST SP 800-90B pathway only where assumptions fit (IID vs non-IID, alphabet, predictors, restart behaviour); distinguish per-sample from per-output-bit entropy; check the current errata; do not import extractor theorems to the Borel Selector without proof.
4. **Health tests:** startup tests after power-up/reset, continuous tests during operation; RCT and APT cutoffs/windows derived from the entropy assessment and standard procedure, never copied as arbitrary constants; add source-specific checks only when justified by the physical/acquisition model.
5. **Operational envelope:** interpretable limits first (ranges, missing-data rules, saturation thresholds, clock tolerance, calibration age); multivariate drift detection only if compared on held-out sessions; no black-box ML as sole release authority.
6. **Calibration and drift:** versioned calibration records, recalibration triggers, and hard blocking until a new calibration profile is approved. Missing telemetry is FAIL/UNKNOWN, not imputed.

### 4.1 Fault classes to characterise (with execution labels)

| ID | Scenario | Execution label | Expected control |
|---|---|---|---|
| E0 | Normal operation / valid batch | Physical or synthetic (labelled) | Accept; baseline latency/throughput |
| E1 | Startup / reset sequence | Software/RTL test | No release before self-check completes |
| E2 | Approved optical attenuation / drift | Physical only with lab approval; else simulated | Envelope / drift check |
| E3 | ADC clipping / saturation | Physical if accessible; else simulated | Saturation and range checks |
| E4 | Repeated / stuck samples | Synthetic fault injection (safe physical only with approval) | RCT/APT and source-specific checks |
| E5 | Missing / reordered samples, timing irregularity | Synthetic fault injection | Sequence/count/timing checks |
| E6 | Calibration / configuration mismatch | Injected metadata fault | Approved-ID checks |
| E7 | Replay of previously valid batch (same session and across restart) | Adversarial test | Counter/ledger + batch state |
| E8 | Post-signature batch modification | Adversarial test | Digest mismatch |
| E9 | Cross-job batch substitution | Adversarial test | Job binding |
| E10 | Host says PASS / controller says FAIL | System integration test | Independent fail-closed gate |
| E11 | Reset / power loss during transaction | Fault injection | Safe state and recovery |
| E12 | Invalid signature or unavailable key | Adversarial test | Fail-closed denial |

Physical, simulated and synthetic results are always reported separately. Never infer physical attack resistance from software-injected faults.

---

## 5. Experimental design and analysis

### 5.1 Configurations

- **A — Baseline:** existing source and processing path, no assurance layer.
- **B — Software assurance:** source-appropriate monitor, signed evidence, persistent freshness/job binding, software release policy.
- **C — Hardware-assisted:** same policy with the release decision enforced by FPGA/SoC at the data boundary.

Keep source and conditioner unchanged in all configurations so the measured effect is attributable to the assurance layer.

### 5.2 Metrics (primary ★)

- ★ Per-class detection rate (recall) and false-positive rate on held-out normal sessions; precision where applicable.
- ★ Replay/substitution/cross-job rejection counts and rates; consumer-side invalid-batch acceptance (target zero).
- ★ Release latency p50/p95/p99 under stated load; accepted throughput (bytes/s, batches/s).
- ★ FPGA utilisation (LUT/FF/BRAM/DSP), Fmax/timing slack, incremental power (if hardware available).
- Detection latency; recovery time; CPU/memory load; audit-log size; calibration/held-out performance gap.
- Always report denominator, sample size and uncertainty; zero observed failures does not mean zero error probability.

### 5.3 Statistical protocol (summary; full draft in `experiments/protocols/STATISTICAL_ANALYSIS_PLAN.md`)

- Pre-register hypotheses, fault labels, primary endpoints, exclusion rules and thresholds *before* final evaluation.
- Separate calibration/development sessions from held-out sessions; never tune thresholds on held-out data.
- Unit of replication: independent session/acquisition run; report per-batch counts as well.
- Confidence intervals: Clopper–Pearson (exact binomial) per fault class; bootstrap over sessions for latency/throughput quantiles.
- Illustrative sizing: bounding an FPR of 1% with ±0.5 percentage-point half-width at 95% confidence requires ≈1,520 valid batches; with zero failures, *n* = 300 gives a 95% upper bound of ≈1% (rule of three). Adjust to the operational false-alarm budget.
- Randomise fault-injection order where safe; log operator/session metadata; pre-specify handling of failed runs.
- One-at-a-time ablations: remove telemetry envelope, RCT/APT, calibration versioning, batch digest, signature, freshness counter, job binding, hardware gate, immutable buffer. Report which mechanism is necessary for which property.

---

## 6. Implementation work packages and milestones

| WP | Work | Concrete deliverables | Exit criterion |
|---|---|---|---|
| **WP0** Repository & pre-registration | Repo hygiene, CI, decision log, preregistration draft | This repo, CI green, OSF/Zenodo draft | Tests pass; plan frozen as v2 |
| **WP1** Prior-art & access lock | Read FONQP 2026 paper + supplement; NIST 800-90B + errata; ETSI TR 104 171 clause-level; QEnclave/QTEE/HSM-QCC; patent search; host discussion | Literature matrix (≥15–25 entries), novelty memo, written access/data/IP terms | Gate G1: specific non-duplicative claim survives; access terms documented |
| **WP2** Source characterisation | Telemetry inventory, data dictionary, baseline sessions, calibration protocol | Source model document, baseline dataset manifest, calibration schema | Gate G2: telemetry route and baseline data exist (or explicit synthetic-only scope approved) |
| **WP3** Health policy | Envelope + RCT/APT + source checks on dev sessions; held-out validation | `health` module v0.2, calibration report, held-out FPR/detection report | Thresholds derived, transfer to held-out demonstrated on dev-side protocol |
| **WP4** Evidence protocol | Schema v0.2, canonical encoding + test vectors, Ed25519, persistent freshness ledger, policy version/key lifecycle | `provenance` v0.2, protocol spec, adversarial test report | Gate G3: all tested replay/substitution/cross-job attacks denied; restart semantics defined |
| **WP5** Release controller & consumer | Software state machine (BOOT…RECOVER), Qiskit simulator consumer using verified interface, audit log | Controller v0.2, consumer demo, end-to-end tests | Only accepted batches reach consumer; invalid batches refused and logged |
| **WP6** Hardware gate & formal properties | RTL modules, state machine, buffer ownership, assertions, SymbiYosys checks, synthesis/timing report (only if board exists) | RTL, formal/sim evidence, board measurement report | Gate G4: invariants I1–I8 checked for stated scope; no alternate path in tested architecture |
| **WP7** Evaluation | Fault matrix E0–E12, ablations, repeated sessions, held-out evaluation | Evaluation dataset manifest, results, plots, CIs | Gate G5: dataset and analysis plan frozen before final analysis |
| **WP8** Dissemination | Manuscript, thesis chapter, reproducibility package, industry note | Submission-ready paper, Zenodo release, thesis chapter | Gate G6: claim/evidence audit passes; all claims traceable to artefacts |

Do not start FPGA RTL before the software policy and data model are validated in software. The smallest security-critical release function that genuinely benefits from hardware enforcement should be ported first.

---

## 7. Gated timeline

### 7.1 Twelve-month track (M.Tech project / first paper)

| Month | Primary work | Output | Gate / decision rule | Fallback if condition fails |
|---|---|---|---|---|
| **1** | WP0, WP1: deep-read core papers, build literature matrix, contact FONQP, draft pre-registration | Prior-art map, questions log, preregistration draft | **G1 (end M2):** non-duplicative claim + access terms | If overlap confirmed: re-scope to a distinct evaluation question or stop duplicate component |
| **2** | WP1/WP2: source access, telemetry inventory, data dictionary, baseline collection starts | Source/acquisition diagram, telemetry schema, access/data agreement | Access confirmed by end M2 | Switch to **software-only synthetic track**: keep C2/C3, label C1 as framework only, retitle claims |
| **3** | WP2/WP3: baseline sessions, synthetic fault generator, health policy v0.1 | Baseline dataset manifest, health MVP, calibration protocol | **G2 (end M3):** telemetry route and baseline data exist | Synthetic-only track; no empirical source claims |
| **4** | WP3/WP4: calibrate thresholds on dev sessions; evidence schema v0.2; canonical encoding + vectors | Calibration report, schema spec, test vectors | G2 close-out: held-out protocol defined before seeing held-out data | Narrow RQ2 claim if telemetry weak |
| **5** | WP4/WP5: Ed25519, persistent freshness ledger, controller state machine, adversarial tests | Protocol v0.2, controller v0.2, adversarial report | **G3 (end M5):** all tested attacks denied | If replay durability fails: fail-closed design + document residual risk |
| **6** | WP5: Qiskit simulator consumer + audit logging; end-to-end software demo | End-to-end software demo A vs B; 6-month review | Software prototype complete | Keep in software-only scope; no hardware claims |
| **7** | WP6 start: RTL release gate, formal harness; board selection/bring-up if hardware exists | RTL + formal/sim report; hardware feasibility statement | **G4 (end M8):** invariants checked for stated scope | No FPGA: RTL simulation + formal on control logic only; explicitly remove measured hardware claims |
| **8** | WP6/WP7: fault matrix E0–E12 on software + hardware where available; controlled physical measurements if approved | Experiment logs, first evaluation plots | All physical perturbations require lab approval and safety limits | Simulated/synthetic faults labelled separately |
| **9** | WP7: held-out sessions, ablations, repeatability and performance runs | Frozen evaluation dataset manifest, analysis plan | **G5 (end M9):** dataset + analysis plan frozen | Reduce fault classes only with documented rationale |
| **10** | WP7/WP8: statistical analysis, CIs, failure cases, limitations, figures | Results chapter, figure set | No threshold changes after freeze | Report negative findings honestly |
| **11** | WP8: manuscript, supplementary, reproducibility package, internal claim/evidence audit | Submission-ready draft | **G6 (end M11):** claim/evidence audit | Cut unsupported claims rather than delay |
| **12** | WP8: venue selection, co-author/IP approval, submission, archived artefacts | Submission receipt, Zenodo DOI | — | — |

### 7.2 Doctoral extension (months 13–24, optional and funding-dependent)

- Additional independent physical sessions across environmental/operating drift and recalibration cycles (strengthens C1).
- Full FPGA/SoC variant-C implementation and resource/power characterisation; side-channel and physical-access threat analysis within stated limits.
- Post-quantum signature variant with measured key/signature sizes, verification time and interface overhead.
- Extended multi-source generalisation study (does the calibrated assurance methodology transfer to a second photonic source?).
- Dissertation chapters and journal extension.

### 7.3 Fixed 14-day start list

1. Deep-read the FONQP 2026 paper and supplementary material; write a two-page technical note on estimator, assumptions, Borel Selector and telemetry.
2. Read NIST SP 800-90B relevant sections and the current errata; record RCT/APT parameter method.
3. Read ETSI TR 104 171 clause-level and mark provenance/monitoring/trust-path guidance relevant to the gap.
4. Complete the literature matrix (`docs/literature/LITERATURE_MATRIX.csv`) to ≥15 verified entries.
5. Draft the one-page scope/claim register (claims, non-claims, falsification conditions) from this plan.
6. Prepare the FONQP concept note and question list (`docs/plan/HOST_LAB_QUESTIONS.md`); send and log the enquiry.
7. Create the timestamped pre-registration draft (OSF/Zenodo) from the statistical analysis plan.
8. Freeze the Decision Log entries D-001…D-006 in `docs/decision_log/DECISION_LOG.md`.

---

## 8. Risk register (top risks)

| ID | Risk | Trigger / early warning | Mitigation / fallback |
|---|---|---|---|
| R1 | Prior-art/lab overlap removes novelty | Host confirms existing monitoring/provenance work, or patent covers it | Re-scope to evaluation/formal-verification question before investing in RTL; stop duplicate component |
| R2 | No source or raw-data access | No written access terms by end of Month 2 | Software-only synthetic track; clearly labelled framework study; revise titles/claims |
| R3 | Telemetry insufficient for fault detection | Fault classes not separable on dev sessions | Narrow RQ1/RQ2 to observable fault classes; report negative result; do not invent sensor variables |
| R4 | No FPGA/SoC board or toolchain | No hardware confirmed by Month 6 | Software controller + RTL simulation + formal checks on control logic; remove measured hardware claims |
| R5 | Threshold overfitting | Large calibration–held-out performance gap | Pre-registered split, session-level cross-validation, report CIs |
| R6 | Entropy/quantum overclaim | Draft uses "QRNG"/"quantum-certified" without proof | Enforce PPES terminology and claim register in every review |
| R7 | Anti-replay/key/TOCTOU weakness | State lost on restart; key in host; host can alter buffer | Fail-closed semantics, persistent counter, Variant B where possible, explicit residual-risk statement |
| R8 | Data/IP/confidentiality breach | Raw lab data or keys in Git | `.gitignore`, manifests only, written data/IP terms, synthetic/demo-only content; repository public since 31 Dec 2026 without lab data (D-013) |
| R9 | Schedule overrun / single-researcher bandwidth | Gate slip > 3 weeks | Prioritise MVP, C2 + software evaluation first; drop optional extensions |
| R10 | Non-reproducible results | Missing commit/config/dataset identifiers | Run manifests, pinned versions, CI, release snapshots |

---

## 9. Publication, thesis and artefacts

- **Working title:** *Hardware-Assisted Runtime Assurance and Provenance for Photonic Physical Entropy Delivery to Quantum-Computing Workflows.*
- **Framing:** systems-security paper if C2/C3 (evidence binding, enforcement, formal properties, measured evaluation) are the strongest results; photonics venue only if C1 (source-specific characterisation) becomes a substantial validated contribution.
- **Venue tiers (decide after results):** primary target a systems-security or dependable-systems venue with a reproducibility artefact (e.g., IEEE TIFS/TDSC, ACSAC/USENIX Security if evaluation is strong enough); alternative a specialised workshop or open-access journal; pre-print on arXiv/IACR ePrint after IP check. Avoid venue claims before results exist.
- **Contribution statement template:** "We present and evaluate [specific source-linked design] for [identified photonic platform]. The system binds [measured evidence fields] to each batch and enforces [specified release properties]. Across [N] independent sessions and [defined fault classes], we measure [actual metrics with confidence intervals] and compare [A/B/C]." Fill brackets only with verified facts.
- **Artefacts:** code, RTL, test vectors, configs, manifests, figure-generation scripts, threat model, preregistration; release via Zenodo snapshot with DOI on submission.
- **Expected outputs:** (1) operational profile + health policy, (2) evidence protocol spec + implementation, (3) formally checked release controller properties, (4) fault-injection benchmark, (5) Qiskit consumer demonstrator, (6) manuscript + thesis chapter, (7) reproducibility package.

---

## 10. Ethics, data governance and IP

- No fabricated data, no invented performance numbers, no selective omission of failed runs, no simulation presented as physical validation.
- Agree data access, retention, publication, authorship, confidentiality and IP terms with the host institution before collecting laboratory data; store raw lab data outside Git and record only manifests/checksums where restricted.
- Signing keys, tokens and private lab data never enter version control; demo keys in code are explicitly non-production.
- Patent and HSM-QCC/FONQP overlap review precedes any public novelty claim. The repository was made public on 31 December 2026 at the author's direction (D-013) with synthetic/demo content only; no host-lab data, credentials or unpublished third-party material are included, and no novelty claim is made until clearance.

---

## Appendix A — Mapping from v1 documents to this plan

| v1 element | Status in v2 |
|---|---|
| Proposal Sections 1–20, Tables 1–5 | Retained unchanged as scholarly record; planning details refined here |
| Roadmap M0–M11, 12-month calendar, 16-week plan | Replaced for execution by WP0–WP8 and the gated timeline in Section 7 (same spirit, sharper gates, explicit fallbacks) |
| Three configurations A/B/C, E0–E12 fault matrix, metrics | Retained; see `experiments/protocols/EXPERIMENT_MATRIX.md` |
| Invariants I1–I8 | Retained; assigned verification targets and methods (Section 3.4) |
| MVP evidence (7 fields, HMAC, in-memory replay) | Explicitly labelled MVP subset; target schema v0.2 in Section 3.2 |
| Roadmap Appendix D verification audit | Re-performed independently; results in `docs/review/PROPOSAL_AND_PLAN_REVIEW.md` |
