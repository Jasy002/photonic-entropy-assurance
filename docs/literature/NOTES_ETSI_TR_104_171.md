# Clause-level reading note: ETSI TR 104 171 V1.1.1 (2026-03)

**Status:** WP1 reading note (supporting D-021, 1 January 2027; source retrieved 31 December 2026). This is a working summary of selected clauses of a public ETSI Technical Report, not a compliance or legal audit, and not a statement that the repository conforms to anything in it. It records what the document says and what that means for the repository's claim boundaries; it changes no code, protocol or evidence claim.

## 1. Document identity and read scope

| Item | Detail |
|---|---|
| Title | Cyber Security (CYBER); Implementation Guidelines for Quantum Random Number Generators |
| Identifier | ETSI TR 104 171 V1.1.1 (2026-03), reference DTR/CYBER-00163 |
| Type | ETSI Technical Report (TR), produced by Technical Committee Cyber Security (CYBER) |
| Publisher page | `https://www.etsi.org/deliver/etsi_TR/104100_104199/104171/01.01.01_60/tr_104171v010101p.pdf` (1,131,368 bytes; SHA-256 `c69c2b0f0e770631fbc9c17ba76287f1735d38b4156bdd9fdc0a32b1b92d3621`) |
| Retrieved | 2026-12-31 |
| Read for this note | Table of contents, clauses 1–6, Annexes A–E; Annex F (bibliography entries) and Annex G (change history) only as headings |
| Not done | Line-by-line legal/compliance audit; tracing each reference `[i.x]` to its primary source; independent validation of experimental data in Annex C |

The document is listed as L04 in `docs/literature/LITERATURE_MATRIX.csv`. ETSI's copyright notice restricts reproduction; this note is a summary with clause pointers and only short paraphrase, not a substitute for the report.

## 2. What the document is

- It is an ETSI **Technical Report**, not a normative Technical Specification. The Foreword refers to the ETSI drafting rules for the meaning of "should"; the body uses guidance language ("should") and repeatedly says normative interface standards would be defined elsewhere (e.g. §5.3.6).
- The scope (§1) is limited to "discussion of the implementation guidelines and characteristics of Quantum Random Number Generators (QRNGs), with an emphasis on what may require standardization and why", plus informative annexes surveying the state of the art and examples.
- It contains no certification scheme. It discusses possible certification pathways (§5.4.2), and §6 calls for future standardization work. It is therefore useful as **prior guidance and terminology**, not as a compliance checklist that the repository can claim to meet.

## 3. Theory and terminology (clause 4)

| Clause | Content | Implication for this project |
|---|---|---|
| §4.1 The definition of randomness | Defines a QRNG outcome as `delta`-secure using trace distance between the classical-quantum state correlated with a potential eavesdropper's side information and a uniform state. The definition is information-theoretic and composable. | Cryptographic randomness here includes **side information and physical-model assumptions**; statistical uniformity alone is not the same property. The project makes no `delta`-security or quantum certification claim. |
| §4.2.0–§4.2.1 Quantum entropy source | A QRNG has a quantum entropy source (QES) and classical randomness extraction. Conditional min-entropy `H_min(X\|E)` measures unpredictability given side information. A physical model maps parameters to a set of possible states/measurements; the security claim rests on the manufacturer's model assumptions. Examples show that uniform outcomes can still be predictable given side information. | Source-specific physical modelling and conditional min-entropy claims belong to the host source and its documentation, not to this software repository. No side-information or conditional-entropy claim is made. |
| §4.2.2 Randomness extractor | Explains deterministic extractors (limited applicability), seeded min-entropy extractors (with the leftover-hash lemma), and two-source extractors. The output is a shorter sequence close to uniform and independent of side information. The clause distinguishes cryptographic unpredictability from statistical quality needed for simulations. | The project adds no new extractor and does not analyse the FONQP source's existing conditioning (Borel Selector or otherwise). Demonstration RCT/APT values assume uniform synthetic bytes and say nothing about extraction or conditional entropy. |

## 4. Implementation guidance (clause 5)

### 4.1 Quantum entropy sources (§5.1)

| Clause | Guidance (paraphrased) | Relevance to the repository |
|---|---|---|
| §5.1.1 Quantum integrity | The claim that a QRNG's outcomes are `delta`-secure should rest on a physical model of its QES, not on marketing terms such as "quantum-enhanced" without evidence and alignment with the EZT model (§5.1.6). | The repository does not describe its synthetic source as a certified QRNG; any FONQP claims need the host laboratory's physical model. |
| §5.1.2 Online conditional min-entropy estimation | A QRNG should provide an online method to determine the relevant model parameters and conditional min-entropy at runtime, so that sufficiency for the extractor's target can be checked. | **Not implemented.** The repository has no runtime conditional min-entropy estimator. |
| §5.1.3 Statistical monitoring | Even given `delta`-security, statistical testing should remain in place to catch undetected QES or extractor failures. Monitoring is generally at a **minimum sampling rate of 1 Hz** (higher for high-throughput/critical systems). Suggested elements: sampling raw output per the physical model; rolling windows (e.g. 1 s, 10 s, 1 min) with mean/variance, frequency counts, density estimation and unconditional entropy; configurable anomaly thresholds; response steps of flagging in the log, isolating or pausing the stream, alerting and optionally switching to a fail-safe source/cache; timestamped, secure logging for audit. | The repository's v0.3 envelope is a synthetic, per-batch demonstration with no real telemetry, no physical-model thresholds, no 1 Hz sampling and no raw-output monitoring. Monitoring-and-logging as a general idea is already guidance here. |
| §5.1.4 Shielding and side-channel protection | Discusses physical and environmental vulnerabilities of QRNGs: electromagnetic interference, external magnetic fields, radiation, optical injection/blinding, power analysis and power tampering, timing analysis and attacks on post-processing; recommends shielding, magnetic-field monitoring, optical isolation, continuous monitoring and physical security measures. | These are generic risks already documented in public guidance. The repository does not claim resistance to any of them; its threat model covers software/evidence-path threats only. |
| §5.1.5 AI-driven attacks | Discusses machine-learning-assisted side-channel and classical-noise exploitation and possible mitigations (hardware design/shielding, stronger extraction, continuous monitoring). | Context only; no claim about AI resistance. |
| §5.1.6 Entropy Zero Trust (EZT) | Describes a five-layer EZT model for QRNGs in regulated/high-security settings: (1) quantum entropy source with verifiable physics and source-level attestation; (2) continuous health monitoring (e.g. at least 1 Hz) with logging, isolation and fallback; (3) hardware root of trust (TPM/eFuse/HWRoT, secure boot, anti-rollback firmware protection); (4) secure integration path with authenticated/auditable channels, ACLs and hardened drivers; (5) virtualised entropy-pool management with independent logging, error boundaries and memory isolation. | **Not met.** The repository has no hardware root of trust, attestation hardware, secure boot, anti-rollback hardware, secure DMA path or multi-tenant pool. It must not be described as EZT-compliant. |
| §5.1.7 Entropy provenance and usability | Recommends: source-specific cryptographic proof-of-origin (entropy tagged/traceable to an attested quantum source, e.g. TPM-bound signatures or similar hardware root of trust); runtime provenance audit logging metadata such as timestamp, firmware ID and pipeline identifier per output block or session; and an entropy usability interface with secure memory boundaries, transport authentication and usage binding. | Generic provenance/audit logging is already stated guidance. The repository's canonical evidence record, hash-chained audit log and signed local checkpoints are a **software-only construction on synthetic data**, not hardware-attested quantum-source provenance. The specific construction and its evaluation need to be the differentiated contribution, if any. |
| §5.2.1 Tamper resistance | Devices should be tamper-evident and possibly have continuous self-diagnostics, with countermeasures if manipulation is attempted. | Out of scope for the software prototype; no tamper-resistance claim. |

### 4.2 Classification and certification (§5.3–§5.4)

- §5.3 proposes classification dimensions: trust levels TL-0 to TL-3 (from component-level entropy source with no provenance/attestation to a military/critical-infrastructure grade with dual sources, certification, secure boot and sealed identity), throughput classes, power classes, volume, weight, interface specifications (API/message-driven, operational modes such as free-running/one-shot, illustrative op-codes) and scalability. The report says the op-codes are illustrative and that actual standards would be defined in a future Technical Specification.
- §5.4 lists relevant standards and certification pathways: FIPS 140-3, NIST SP 800-90A/B/C, BSI AIS 20/31, ISO/IEC 19790, ISO/IEC 18031, ISO/IEC 24759, ISO/IEC 20543, ETSI GS QKD 014, ITU-T X.1702, IETF RFC 4086 and NIST SP 800-160; third-party penetration testing, independent laboratory testing and compliance labels are mentioned.
- The repository claims **no** trust level, classification, certification or compliance with any of these.

### 4.3 Conclusions (§6)

- The report argues for layered, verifiable and auditable implementations rather than mere claims of quantum sourcing, and warns against overstated claims of "true randomness" without proof of isolation, origin validation and entropy usability.
- It identifies possible future standardization priorities: `delta`-security certification models beyond current statistical testing, mandatory logging and attestation protocols, and integration guidelines for hybrid post-quantum-cryptography + QRNG systems.

## 5. Annexes

| Annex | Content | Implication |
|---|---|---|
| A: state of the art | Photon-based QRNGs (beam splitter/polarisation/path; chip-scale trends), quantum vacuum-fluctuation QRNGs (homodyne detection), entanglement-based/device-independent QRNGs. §A.4 distinguishes physical TRNGs from QRNGs: some devices marketed as "quantum" rely on amplified classical chaos, semiconductor instabilities or thermal noise; a QRNG claim needs a measurable quantum contribution that is isolated from classical noise and attested; buyers should ask for validation evidence. §A.5 discusses hybrid PQC + QRNG architectures, runtime attestation and avoiding deterministic fallback or seed leakage. | Directly relevant to avoiding "quantum RNG" terminology for an unvalidated source. The project uses "physical entropy source"/PPES terminology and makes no QRNG certification claim. §A.5's zero-trust assumptions (CPU/memory/OS potentially compromised) are beyond the current software-only prototype. |
| B: EZT implementation blueprint | A **non-binding** checklist: physics-attested entropy source, secure boot with entropy sealing (TPM/eFuse), health monitoring (1 Hz minimum), authenticated entropy interface, provenance log tied to pool state; an abstract FPGA/SoC example with two-universal hashing, signed entropy packets and a driver exposing a device node. No vendors or specific implementations are prescribed. | Not a specification and not implemented here. Useful later if hardware work is funded; do not cite it as a requirement the software meets. |
| C: filtering to address statistical bias | An example of a QES for stochastic simulations whose raw output failed Diehard tests; repeated 128-bit phrases were tracked and a probabilistic Bloom-filter family was evaluated. The selected partitioned sliding Bloom filter (8,000-bit array, 400-element window) reported recall 0.845, F1 0.916, false-positive rate ≈ 3.8 %, false-negative rate 0 %; Diehard on post-filtered output gave 17 of 19 tests passed and 2 marked WEAK, attributed by the report to small sample size. | Illustrates that **filtering repeated outputs is a statistical post-processing experiment for a simulation-oriented source**, not a cryptographic extractor or an entropy proof. The report itself notes the source was for stochastic simulations; Annex C does not establish min-entropy or unpredictability. The repository does not implement Bloom filtering or any conditioner and should not cite Annex C as validation. |
| D: summary of NIST SP 800-90B | A secondary summary of SP 800-90B: raw sequential and restart datasets, IID/non-IID estimation, health tests (RCT/APT), optional conditioning and laboratory validation; it characterises SP 800-90B as focused on observed/unconditional entropy and not quantifying unpredictability given side information. | This is a **summary of another standard**, with some naming slips (e.g. "Lempel-Ziv78Y", "Multi Permutation Test"), and should not be cited for NIST clause-level requirements. Use the primary NIST text and errata (see `NOTES_NIST_SP800_90B.md`). Its distinction between statistical entropy estimation and side-information unpredictability is consistent with the primary text and with clause 4. |
| E: standardized tests for deviations from uniformity | Describes NIST SP 800-22 tests, notes that passing does not prove randomness, and lists non-standard suites (Diehard, TestU01, PractRand, ENT). Notes that at the time of writing NIST SP 800-90C had no certification path and no certifications, only self-claimed compliance. | The repository does not implement SP 800-22 or any of these suites and makes no statistical-randomness compliance claim. Its tests are unit, integration and adversarial fault-injection tests. |
| F/G | Bibliography and change history. | Not clause-audited. |

## 6. Mapping to the repository and gates

| ETSI TR 104 171 area | Repository status (package 0.6.0) | Claim boundary |
|---|---|---|
| Physical model / `delta`-security claim (§4.1–§4.2) | None; synthetic data only. | Must not be called a certified QRNG; no `delta`-security claim. |
| Online conditional min-entropy estimation (§5.1.2) | Not implemented. | Do not claim runtime entropy estimation. |
| Statistical monitoring and 1 Hz logging (§5.1.3) | Not implemented on physical telemetry; synthetic per-batch envelope only. | "Monitoring" novelty is already covered by generic guidance; the repository contributes no physical monitoring result. |
| EZT layers 1–5 (§5.1.6) | Not met: no hardware root of trust, TPM/eFuse attestation, secure boot, anti-rollback hardware, secure DMA or virtualised pools. | Must not be described as "EZT-compliant" or "zero-trust". |
| Provenance/audit/usability (§5.1.7) | Partial software-only analogue: canonical evidence records, software keys, ledger, hash-chained audit log, signed local checkpoints on synthetic data. | Not hardware-attested provenance; checkpoint and audit limits in the G3 evidence pack apply (local anchor can be altered/rolled back by the same host attacker, no HSM, no external timestamp, no transparency log). |
| Side-channel/physical protections (§5.1.4) | Out of scope; listed in the threat model as excluded. | No physical or side-channel resistance claim. |
| Classification/certification (§5.3–§5.4) | None. | No trust level, throughput classification or compliance/certification claim. |
| Interfaces | Software CLI/API demos only. | Not an implementation of the illustrative QRNG interface op-codes. |

**Implication for WP1/novelty:** ETSI TR 104 171 already sets out, at guidance level, QRNG monitoring, provenance logging, attestation and a five-layer zero-trust model. Therefore none of those can be presented as a novel idea in themselves. The candidate contribution remains the narrow, source-specific and verifiable combination described in `NOVELTY_PRIOR_ART_MEMO_DRAFT.md`: a telemetry-derived operational envelope calibrated for the FONQP source, bound to a canonical evidence and fail-closed release boundary with machine-checked invariants, and evaluated under a pre-registered fault matrix. That contribution is not yet substantiated and Gate G1 remains open.

## 7. Open items and limits

- The report is informative guidance, not a normative conformance baseline; "should" statements do not become requirements by being quoted.
- This note is a clause-level read of the public version; it is not a legal review of ETSI copyright or of any patent/essential-IPR declaration. The report itself states that no essential-IPR investigation was carried out by ETSI.
- References `[i.x]` were not traced; Annex C's experimental numbers were not independently reproduced and are reported here only as the report's claims.
- Statements about NIST SP 800-90B in Annex D/E were checked against the primary NIST text where relevant; the NIST reading note is authoritative for this repository's clause references.
- No code, tests, protocol, schema or evidence claim was changed by this note.

## 8. Sources

- ETSI TR 104 171 V1.1.1 (2026-03), Cyber Security (CYBER); Implementation Guidelines for Quantum Random Number Generators, reference DTR/CYBER-00163, retrieved 2026-12-31.
- Matrix entry L04; related entries L03 (NIST SP 800-90B), L15 (NIST SP 800-22), L16 (NIST SP 800-90C), L20–L22 (audit-log context).
