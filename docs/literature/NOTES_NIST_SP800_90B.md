# Clause-level reading note: NIST SP 800-90B (2018) and its errata

**Status:** WP1 reading note (supporting D-021, 1 January 2027; source retrieved 31 December 2026). This is a working summary of selected clauses of a public standard, not a conformance audit, not an entropy assessment of any source, and not legal advice. It records what the document says and how it maps to the repository's software-only demonstration; it changes no code, protocol or evidence claim.

## 1. Document identity and read scope

| Item | Detail |
|---|---|
| Title | Recommendation for the Entropy Sources Used for Random Bit Generation |
| Identifier | NIST Special Publication 800-90B |
| Publication date | January 2018 |
| DOI | `https://doi.org/10.6028/NIST.SP.800-90B` |
| Primary PDF | `https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-90B.pdf` (1,043,696 bytes; SHA-256 `9b0dd77131ade3617a91cd8457fa09e0dc354c273bb2220a6afeaca16e5defe7`) |
| Errata | `https://csrc.nist.gov/files/pubs/sp/800/90/b/final/docs/sp800-90b_errata_potential_updates.pdf` (107,606 bytes; SHA-256 `af99ae20161aeed6e8eab88badf650e08c9f5ac455b71cf1095c289c104a5128`), last updated 29 May 2025 |
| Retrieved | 2026-12-31 |
| Read for this note | Errata in full; main document table of contents, §2 (selected), §3.1–§3.2, §4 in full, §5 introduction, §6 introduction and §6.1–§6.2 |
| Not read line-by-line | Individual tests in §5.2–§5.3, the ten estimator procedures in §6.3, §6.4, appendices |

The document is listed as L03 in `docs/literature/LITERATURE_MATRIX.csv`. The errata is a separate NIST CSRC file; it is not a replacement PDF. Clause numbers below refer to the January 2018 document.

## 2. What the document covers — and what it does not

- It is a NIST Recommendation for **entropy sources used in random bit generation** (§1). It defines min-entropy, an entropy-source model (noise source, optional conditioning component, health tests) and conceptual interfaces (§2), a validation process (§3), health-test requirements (§4), IID-assumption testing (§5) and entropy estimators (§6).
- Entropy assessment is **min-entropy per sample** of the noise source, with separate handling of non-binary outputs and bitstrings (§3.1.3, §6). The IID track uses the most-common-value estimate; the non-IID track takes the minimum over a battery of ten estimators (§6.1–§6.2). The document itself notes that estimators work well when entropy per sample is greater than 0.1 bits and that dependent data can cause overestimation (§6, §6.2).
- Entropy source **validation** is testing by an NVLAP-accredited laboratory followed by CAVP/CMVP review (§3). Nothing in the repository has been submitted for or received such validation.
- It is **not** a test suite for statistical randomness (that is NIST SP 800-22, a different document), and it does not establish that a physical source is "quantum" or that its outputs are unpredictable given arbitrary side information. In fact, §4.1 warns that tests of unbiased, independent bits such as the SP 800-22 suite will almost always fail on raw noise-source data and are generally not useful for monitoring the raw noise source.
- Health testing is part of an entropy source validation, not a standalone guarantee. §4.2 notes that continuous tests can signal an error only after significant evidence has accumulated, so poor outputs may already have been emitted before the alarm.

## 3. Validation model and data requirements (selected clauses)

| Clause | What the text requires or recommends | Relevance here |
|---|---|---|
| §3.1.1 Data collection | A sequential dataset of at least **1,000,000 raw samples** directly from the noise source; a **restart matrix of 1,000 restarts × 1,000 consecutive raw samples**; if a conditioning component not listed in §3.1.5.1.1 is used, at least **1,000,000 conditioned outputs**. | No such physical datasets exist in this repository. The synthetic fault generator is not a validation dataset. |
| §3.1.2 IID vs non-IID track | IID track only when the submitter makes an IID claim with rationale **and** the §5 statistical tests find no evidence against IID on the sequential dataset and the restart row/column datasets (and conditioned dataset if applicable). Otherwise the non-IID track applies. | The repository makes no IID or non-IID claim for the FONQP source; no §5 tests have been run on physical data. |
| §3.1.3 Initial entropy estimate | Initial estimate `H_I` is the minimum of the dataset estimate and the submitter's justified estimate (and, for non-binary data, an additional per-bit estimate scaled to the sample size). | The estimated per-sample/per-bit entropy of the FONQP source is host-lab input, not a repository result. |
| §3.1.4 Restart tests | Restart the source 1,000 times and collect 1,000 samples after each; test that outputs are drawn from the same distribution, do not depend on position in the restart sequence, and are not better predicted using other restart sequences. | The software restart tests in this repository concern gate/ledger/audit recovery semantics, **not** noise-source restart entropy tests. |
| §3.1.5 Conditioning (overview) | Conditioning is deterministic, so output entropy is at most input entropy and may be lower; internal width and the conditioning function's properties matter; vetted conditioning functions are treated differently from non-vetted ones. | The repository implements no conditioner or extractor and makes no assertion about the FONQP source's existing conditioning (Borel Selector or otherwise). |
| §3.2.1–§3.2.2 Source and noise-source requirements | Document the full design, operation, security boundary, operating conditions, output space, restart process, noise-source behaviour and a technical argument for its entropy rate; the noise source must be stationary, and its state protected from adversarial knowledge or influence as far as possible. | These are host-lab/FONQP documentation tasks, not satisfied by software notes. |
| §3.2.3 Conditioning requirements | Document the conditioning component, input/output sizes, internal width, key handling and evidence that it does not unduly reduce entropy; test vetted implementations before use. | Out of scope for the current software increment. |
| §3.2.4 Data-collection requirements | Raw data collected under normal operating conditions, with hardware/software versions, a documented reproducible method, and lab/witness/attestation control of collection; collection must not alter the source's behaviour. | Future Track P work, subject to written access, data and ethics terms. |
| §6.1–§6.2 Entropy estimation | IID: most-common-value estimate. Non-IID: minimum of the ten listed estimators (MCV, collision, Markov, compression, t-tuple, LRS, MultiMCW, lag, MultiMMC, LZ78Y). | The repository implements none of these estimators and reports no entropy value. The health policy's assumed 8 bits/byte is a synthetic demonstration parameter, not an estimate. |

## 4. Health tests (clause 4)

### 4.1 Placement, purpose and required tests (§4.1–§4.3)

- Health tests are a required part of an entropy source and are **technology-specific**. They are intended to detect deviations from intended noise-source behaviour, noise-source failures and hardware failures (§4, §4.1).
- Continuous tests are applied to the outputs of the **noise source before conditioning**; they run on all digitized samples and are resource-constrained, so typically detect only gross failures (§4.2). Tests may also be applied to conditioned outputs, but that is not a substitute for testing before conditioning (§4.2, §4.3 item 6).
- **Start-up tests** run after power-up or reboot and before first use; samples drawn during start-up tests are not available for normal operation until the tests complete (§4.2). **Continuous tests** run while the source is operating. **On-demand tests** must be supported and must include at least the testing done by the start-up tests (§4.2, §4.3 item 5).
- Under §4.3, continuous tests must include either the approved tests (§4.4) or developer-defined alternatives accepted under §4.5; additional developer tests are allowed. A failure must notify the consuming application, and a **persistent failure** must stop entropy-source output (with a defined reset/return path if supported).
- The recommended false-positive probability for the approved continuous tests is between **2^-20 and 2^-40**; the submitter must specify and document a suitable value and the cutoffs (§4.3 item 3, §4.4).
- Start-up tests must run the continuous health tests over **at least 1,024 consecutive samples** (§4.3 item 4).
- If the developer substitutes §4.5 tests, the submission must provide evidence (proof or statistical simulation) that the substituted tests detect the relevant failure conditions with at least the required probability (§4.3 item 1, §4.5).

### 4.2 Approved continuous tests (§4.4)

| Test | What it does | Cutoff and parameters | Limitation stated in the document |
|---|---|---|---|
| Repetition Count Test (RCT) (§4.4.1) | Detects a noise source that becomes "stuck" on one value. Counts consecutive identical samples; declares an error when a sample repeats `C` or more times consecutively. | `C = 1 + ceil(-log2(alpha) / H)` for assessed min-entropy `H` and selected false-positive probability `alpha`. Worked examples: `alpha = 2^-20, H = 2` gives `C = 11`; with `alpha = 2^-40, H = 8` the cutoff is `C = 6`. | Detects only catastrophic failures. The document's example: a source at 8 bits/sample that degrades to 4 bits/sample may take about a million samples to trigger the test. |
| Adaptive Proportion Test (APT) (§4.4.2) | Detects a large loss of entropy or a value occurring too often. Takes a value `A`, counts how many of the next `W - 1` samples equal `A`, and fails if the count reaches cutoff `C`. After each window the procedure starts again with a new `A`. | Window `W` **shall** be **1,024 for binary** noise sources and **512 for non-binary** sources. `C` is chosen so that `P(B >= C) <= alpha` under the assessed entropy. Example table values at `alpha = 2^-20`: binary `W = 1,024, H = 1` gives `C = 589`; non-binary `W = 512, H = 8` gives `C = 13`. For binary sources the developer may also check the complementary count `W - B >= C`. | Requires the assessed entropy `H`, the correct alphabet classification and a large enough data stream; complementary-count checking is optional. |

### 4.3 Developer-defined alternatives (§4.5)

Developer tests may always be added. They may replace the two approved tests only with evidence that the combination of tests and source guarantees detection of (a) a value repeated far more often than expected and (b) a value occurring too frequently. Concretely, §4.5 requires (as quoted criteria, paraphrased):

- if a single value appears more than `ceil(100 / H)` consecutive times, detection with probability at least 99 %;
- if a value's probability increases to `P* = 2^(-H/2)`, detection with probability at least 50 % within 50,000 consecutive samples.

This repository does **not** claim that its envelope checks satisfy §4.5 or substitute for §4.4 tests.

## 5. Errata (last updated 29 May 2025)

The errata lists two corrections and states that they are proposed corrections, not official changes to the document, and may be incorporated in a future errata update:

| Item | Location | Correction |
|---|---|---|
| 1 | Page 39, line 8, §5.2.4 | Chi-squared critical value at 0.001 corrected from 27.887 to **27.877**. |
| 2 | Page 42, lines 2–3, §6.3.1 | Worked example corrected: `p_u = 0.4 + 2.576 * sqrt(0.012) = 0.6822` (not 0.6895), and minimum-entropy estimate becomes **0.5518** (not 0.5363). |

Neither erratum touches clause 4 (health tests). The repository implements neither §5.2.4 nor §6.3.1. The errata are still material to citation discipline: numeric values from SP 800-90B should be checked against the current errata before use, and any future claim of following SP 800-90B should state which version/errata was used.

## 6. Mapping to this repository (package 0.6.0, health policy v0.3)

The repository's health policy (`src/pea/health_policy.py`, `docs/protocol/EVIDENCE_PROTOCOL_V0_3.md` §2.3) is explicitly a **demonstration for synthetic data**. Its relationship to SP 800-90B is:

| SP 800-90B element | Repository status | Difference to keep explicit |
|---|---|---|
| Entropy assessment (§3.1, §6) | Not performed. | No physical samples, no IID/non-IID determination, no estimator, no `H_I`, no per-sample or per-bit entropy result. |
| RCT (§4.4.1) | Demonstration-style run-length check over delivered batch **bytes**; default cutoff 4, derived with `alpha = 2^-20` and an **assumed** 8 bits/byte; a batch shorter than the cutoff fails closed (`rct_insufficient_samples`). | The cutoff is not derived from an assessed noise-source min-entropy; the check runs on batch payload bytes, not on raw digitised noise-source samples before conditioning. |
| APT (§4.4.2) | Demonstration-style **sliding-window** maximum-count statistic over batch bytes; default window 1,024 bytes, cutoff 18, derived from `alpha = 2^-20` and an **assumed** 8 bits/byte; a batch shorter than the window fails closed (`apt_insufficient_samples`). | Not the NIST procedure: NIST restarts windows after each window, uses `W = 512` for non-binary sources, and requires the cutoff to follow from the assessed entropy. Bytes are not classified as binary/non-binary noise-source samples. |
| Start-up tests (§4.2–§4.3) | Not implemented for any entropy source. The gate's startup/self-check verifies ledger, keys, audit and optional anchors; that is a different function. | Do not describe gate start-up self-checks as SP 800-90B start-up health tests. |
| Continuous tests on all raw samples before conditioning (§4.2–§4.3) | Not implemented. Checks run per synthetic batch; there is no raw-sample stream, no conditioning stage and no source-level continuous monitoring. | No claim of continuous noise-source monitoring. |
| On-demand testing (§4.2–§4.3) | Not implemented for an entropy source. | Gate on-demand/self-check operations are application-level, not entropy-source tests. |
| Developer-defined alternatives (§4.5) | Not claimed. The telemetry envelope, saturation checks, calibration-age and identifier checks are project-specific demonstration checks, not §4.5 substitutes. | No claim of §4.5 acceptance or equivalence. |
| Conditioning (§3.1.5, §3.2.3) | Not implemented; the repository adds no extractor or conditioner. | The FONQP source/conditioner (including the Borel Selector) is outside this software and not modified or assessed here. |
| Validation (§3) | Not sought. | No NVLAP laboratory testing, CAVP/CMVP review, validation certificate or compliance claim. |
| False-alarm/detection calibration | The synthetic adversarial suite tests that injected synthetic fault classes are rejected (35 scenarios, 3,500 trials, report of 31 December 2026). | That is software fault-injection coverage, not empirical false-alarm/detection-rate calibration of health tests on a physical source; `alpha = 2^-20` is a demonstration design parameter. |

### Safe statements

- "The software implements demonstration RCT/APT-style checks and a demonstration telemetry envelope on synthetic data."
- "The default cutoffs assume 8 bits per byte for uniform synthetic bytes and a false-positive target of 2^-20; they are not derived from a physical source entropy assessment."
- "NIST SP 800-90B was read for clause-level context; no SP 800-90B validation or compliance is claimed."

### Statements to avoid

- "SP 800-90B compliant", "SP 800-90B validated", "validated entropy source", "NIST-approved health tests", "entropy of the source is 8 bits/byte", "APT implemented per NIST SP 800-90B" (the window/alphabet/derivation differ).
- Presenting the synthetic adversarial pass rate as evidence of physical entropy, physical fault detection, or health-test false-positive rate.

## 7. Open items before any physical-source claim

1. Obtain the source model documentation required by §3.2: noise-source operation, security boundary, operating conditions, stationarity argument, output alphabet and restart procedure.
2. Decide with the host laboratory whether raw noise-source samples before conditioning are accessible for the §3.1.1 benchmark (sequential and restart datasets) and which track (IID/non-IID) is justified.
3. If a health policy is later claimed to follow SP 800-90B, derive RCT/APT cutoffs from the assessed `H`, classify the source alphabet correctly (binary vs non-binary), implement start-up and on-demand testing, test before conditioning, handle persistent failure by stopping output, and check the current errata.
4. Treat any conditioning component as the host source's existing component; do not claim it or the Borel Selector as this repository's contribution.
5. A validation submission, if ever pursued, is a laboratory/accreditation exercise outside this repository's current scope.

## 8. Sources

- NIST SP 800-90B, January 2018, DOI `10.6028/NIST.SP.800-90B`.
- NIST SP 800-90B Errata, last updated 29 May 2025 (CSRC file `sp800-90b_errata_potential_updates.pdf`), retrieved 2026-12-31.
- Matrix entry L03 and errata note; related entries L15 (NIST SP 800-22 Rev. 1a) and L16 (NIST SP 800-90C).
