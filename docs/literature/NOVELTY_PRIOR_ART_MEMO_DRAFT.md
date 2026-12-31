# Novelty and prior-art memo — DRAFT v0.2

**Status (1 January 2027):** **Draft for WP1, unfrozen, not cleared.** This is not a legal opinion, not a patent search, not a freedom-to-operate analysis and not a novelty determination. It does **not** close Gate G1. The repository remains public with synthetic/demo content only; no public novelty claim is made until G1 is closed (plan v2 §1.3, §7.3, §10; D-013).

**Changes in v0.2 (D-022):** added the related-work reading note for L05–L07 (`docs/literature/NOTES_TEE_RELATED_WORK.md`): full-text reads of QEnclave (arXiv v3 preprint) and the QTEE review (Frontiers open access), and a full read of the public HSM-QCC project page. Updated the basis, missing-input list, C1–C3 tables, non-novel list, prior-art map, open actions and version block. No candidate claim status changed (C1 open, C2 not substantiated, C3 not started); G1 remains open.

## 1. Basis and limits of this draft

**What this draft is based on**

- Adopted research plan v2 (`docs/plan/BEST_RESEARCH_PLAN.md`), especially the three candidate claims C1–C3 (§1.2) and the non-claims (§1.3).
- The 22-entry literature/standards matrix (`docs/literature/LITERATURE_MATRIX.csv`, L01–L22), whose entries are **metadata-verified** (title/authors/year/venue/DOI or URL). Four entries have reading notes (L03, L04, L05, L06) and L07 is a project page read in full; L01, L02 and L08–L22 are metadata/abstract-level only.
- Clause-level reading notes on two public documents: NIST SP 800-90B (2018) with the 29 May 2025 errata (`docs/literature/NOTES_NIST_SP800_90B.md`) and ETSI TR 104 171 V1.1.1 (2026-03) (`docs/literature/NOTES_ETSI_TR_104_171.md`).
- Section-level reading note on the related TEE/HSM works L05–L07 (`docs/literature/NOTES_TEE_RELATED_WORK.md`).
- Repository evidence as recorded in the Gate G3 evidence pack (`docs/review/GATE_G3_EVIDENCE_PACK.md`, claims K-01…K-12), the adversarial report and the implementation status record. Software-only, synthetic data, package 0.6.0, protocol v0.3.

**What it is not based on (and why this is only a draft)**

| Missing or limited input | Consequence |
|---|---|
| Full-text read of FONQP 2026 (L01) and its supplement, and of L02 | Cannot state precisely what the source paper already reports on telemetry, monitoring, estimator, Borel Selector or fault detection. Only the abstract-level points are known. |
| Non-public HSM-QCC material; host-lab confirmation of any overlap with L05–L07 | The public HSM-QCC page lists no work packages, deliverables or publications; absence of public mention is not evidence of absence. L05 was read from the arXiv v3 preprint, not the npj version of record. The public-document reads found no overlap with the evidence protocol or telemetry envelope, but non-public work remains unknown. |
| Patent search | No patent database, claim set or family was searched. No conclusion about patentability or freedom to operate is possible. |
| Host-laboratory answers and written access/data/IP terms | Overlap with existing host-lab monitoring or provenance work, and permission to publish source-linked results, are unknown. `docs/plan/HOST_LAB_QUESTIONS.md` remains to be sent and logged. |
| Formal-methods and hardware evidence | No RTL, formal proof, FPGA/SoC or TOCTOU-free buffer boundary exists; no measured hardware/software configuration comparison exists. |
| Independent review and full-text reads of the remaining matrix entries | Claims about what prior literature establishes beyond the four reading notes remain unverified; no exhaustive prior-art search has been performed. L08–L22 are metadata/abstract-level unless a note says otherwise. |

## 2. Bottom line (draft)

1. **C1 (FONQP-specific telemetry envelope with calibrated thresholds and held-out evaluation)** is the most plausible candidate contribution, because the reviewed standards and guidance require source-specific health testing and statistical monitoring but do not supply a calibrated envelope for this source. It is **not yet substantiated**: it depends on host-lab telemetry access, a documented source/telemetry model, calibration and held-out results, and confirmation that the host laboratory has not already done this work. Status: **open, potentially defensible**.
2. **C2 (evidence protocol and release-boundary construction with machine-checked safety invariants, including released bytes = verified bytes under an explicit adversarial buffer model)** is **not currently substantiated**. Generic provenance logging, signed packets and audit trails are already described in public guidance and standards, and the repository's present evidence is software-only on synthetic data with tests, not a machine-checked boundary property. The related TEE/HSM sources (L05–L07) describe hardware enclaves, TEE remote attestation and circuit-privacy architectures; they contain no evidence record, audit chain, checkpoint or release-boundary construction and no formal invariant about releasing data. A defensible claim would require the formal boundary model and proof/check, not the generic idea of attestation. Status: **narrowed; claim must be withheld until formal evidence exists**.
3. **C3 (end-to-end measured comparison of baseline, software-only and hardware-assisted configurations under one fault matrix)** has **not been started**; only a software-only synthetic adversarial suite exists. Status: **no novelty support yet**.
4. **What is not novel or not ours:** the femtosecond-laser source, the existing source/conditioner and Borel Selector, generic health testing (RCT/APT), generic statistical monitoring/logging, generic provenance metadata and attestation, TEE/enclave remote attestation and transcript/architecture concepts for quantum-cloud circuit privacy, software hash-chained audit logs, digital signatures or canonical encoding, and physical/side-channel protection concepts. These are either pre-existing source work or public prior guidance/standards/research.

No conclusion of novelty, priority, patentability or freedom to operate is made.

## 3. Candidate claims against the reviewed evidence

| Claim (plan §1.2) | What would make it specific | What the reviewed sources already cover | Current repository evidence | Draft status and falsifier |
|---|---|---|---|---|
| **C1** Telemetry-derived operational envelope and health policy for the FONQP femtosecond-laser source, with calibrated thresholds, held-out evaluation and reported detection/false-alarm intervals. | Thresholds derived from FONQP source telemetry and a documented physical model; calibration/held-out separation; reported per-fault-class detection and false-alarm behaviour on sessions independent of calibration. | NIST SP 800-90B §4 requires source-specific health tests, and the approved continuous tests' cutoffs derive from the assessed min-entropy and the selected false-positive probability; §4.1 notes raw noise-source testing is technology-specific. ETSI TR 104 171 §5.1.3 recommends statistical monitoring of raw output with rolling-window statistics, configurable thresholds and logged anomaly responses; §5.1.2 calls for runtime conditional min-entropy estimation. Neither document provides a FONQP-specific envelope, telemetry mapping, calibrated thresholds or FONQP results. The related TEE/HSM works (L05–L07) do not address entropy-source telemetry or health monitoring; QTEE (L06) treats its TRNG as a given component and states TRNG design is not its focus. | Only a **demonstration** envelope on synthetic telemetry (`SYNTHETIC_ENVELOPE_POLICY`: optical power, temperature, detector bias, ADC clipping, calibration age, clock/pulse status, approved configuration/calibration IDs) and demonstration RCT/APT-style checks with assumed 8 bits/byte. No physical telemetry, no calibration, no held-out sessions. | **Open / potentially defensible**, conditional on G1/G2. Falsified if the host laboratory already has overlapping monitoring/envelope work or IP restriction; if telemetry cannot separate chosen fault classes from normal drift at a useful false-alarm rate; or if thresholds do not transfer to held-out sessions. |
| **C2** Evidence protocol and release-boundary construction whose safety invariants — including released bytes = verified bytes under an explicit adversarial buffer model — are machine-checked. | A concrete canonical protocol **plus** a formal/mechanical check of the boundary property for the implemented release function under a stated adversarial buffer/DMA model; beyond generic signing/logging. | ETSI TR 104 171 §5.1.7 recommends source-specific proof-of-origin, runtime provenance logging (timestamp, firmware ID, pipeline identifier) and authenticated usability interfaces; §5.1.6 layers 3–4 recommend hardware root of trust and authenticated/auditable channels. Audit-log integrity and tamper-evident logging have prior art (Schneier & Kelsey 1999; Crosby & Wallach 2009); Certificate Transparency (RFC 6962) covers append-only Merkle logs; Ed25519 (RFC 8032) and CBOR (RFC 8949) are standard primitives. QEnclave (L05) uses hardware TEE remote attestation with post-quantum signatures and proves blindness of delegated computation in the Abstract Cryptography framework; the QTEE review (L06) covers hardware/software QTEE architectures (QC-TEE, SoteriaQ, CASQUE, trusted controller, QOS). None of these is a construction of an evidence record, audit chain, checkpoint or release boundary; their proofs concern circuit privacy, not evidence release. None of these is this repository's invention. | Software-only implementation: canonical EvidenceRecord v0.3, deterministic CBOR, Ed25519 signatures, persistent freshness ledger, key lifecycle, hash-chained audit log, signed local audit/ledger checkpoints, fail-closed gate, Qiskit simulator consumer; 35-scenario synthetic adversarial suite (3,500/3,500 blocked) and 174 unit tests. **No** RTL, formal tool run, machine-checked invariant, DMA/buffer-ownership model, hardware root of trust, external anchoring or proof against a malicious host. Local checkpoint anchor is alterable/rollback-able by the same host attacker (G3 pack limits). | **Narrowed / currently unsupported as a novelty claim.** Falsified (and claim removed) if the invariants cannot be verified for the implemented boundary or the boundary is shown bypassable in the tested architecture. The generic protocol/evidence construction may still be a useful contribution, but "machine-checked" and "TOCTOU-free" must not appear until evidence exists. |
| **C3** End-to-end measured comparison (baseline vs software-only vs hardware-assisted) under one fault matrix, with ablations and cost metrics. | Measured, reproducible comparison across configurations using pre-registered fault classes and reported uncertainty; physical/simulated/synthetic labels kept separate. | NIST SP 800-90B and ETSI TR 104 171 provide requirements/guidance, not an end-to-end comparison of this architecture. The fault matrix E0–E12 and thresholds are defined at plan level. L05–L07 contain no measured comparison of an evidence pipeline or entropy-source fault matrix (QTEE's fidelity/variational-distance evaluations concern circuit obfuscation, not this architecture). | Synthetic software fault-injection only; no physical, simulated-physical or hardware-assisted configuration exists or has been measured. The adversarial report is a software test result, not a configuration comparison. | **Not started; no novelty support.** Falsified if no measurable difference appears between configurations or the evaluation cannot be run reproducibly. |

## 4. What the reviewed sources already cover (not novel, not ours)

- **The physical source, its estimator and conditioning.** FONQP 2026 (L01) and its 2023 precursor (L02) are the host laboratory's prior work; the plan excludes modifying the laser/detector/conditioner and treats the Borel Selector as existing. Our matrix entries for L01/L02 are abstract/metadata-level; the full paper and supplement still must be read before describing that work.
- **Quantum randomness, QRNG reviews and certified randomness.** L10–L14 and L08/L09 cover QRNG theory, implementations and certified/device-independent randomness. They are contrast references only; no QRNG or quantum certification is claimed for the FONQP source or this software.
- **Entropy-source validation and health tests.** NIST SP 800-90B defines the validation data model, IID/non-IID tracks, estimators, RCT/APT and developer-defined alternatives (noted in `NOTES_NIST_SP800_90B.md`). NIST SP 800-90C (L16) covers RBG constructions. NIST SP 800-22 (L15) is a statistical test suite, not an entropy proof. The repository implements none of these as a conforming assessment; its RCT/APT-style checks are demonstration parameters for synthetic bytes.
- **Monitoring, anomaly response and provenance.** ETSI TR 104 171 §5.1.2–§5.1.3 and §5.1.6–§5.1.7 already describe online min-entropy estimation, at-least-1-Hz statistical monitoring, anomaly logging/isolation, provenance metadata and a layered zero-trust architecture. These are guidance, not evidence that the repository does them; they also mean those generic ideas cannot be claimed as new.
- **Physical and side-channel threats.** ETSI TR 104 171 §5.1.4 lists EMI, magnetic fields, radiation, optical injection/blinding, power/timing and post-processing attacks; these are not first identified here, and the repository claims no resistance to them.
- **Audit-log integrity and public logs.** Schneier & Kelsey (1999) and Crosby & Wallach (2009) are established secure/tamper-evident logging prior art; RFC 6962 defines Certificate Transparency. The repository's unkeyed SHA-256 audit chain plus local software-signed checkpoint is simpler and weaker than those designs; it is not CT and has no external log or trusted timestamp.
- **Cryptographic and encoding primitives; key management.** Ed25519 (RFC 8032), deterministic CBOR (RFC 8949) and NIST SP 800-57 key-management concepts are standard prior art (L17–L19). The repository does not claim new primitives or compliance with SP 800-57; keys are TEST-ONLY or local operator keys in software.
- **TEE / quantum-cloud and HSM context (L05–L07, read at section/public-page level; see `NOTES_TEE_RELATED_WORK.md`).** QEnclave (L05) is a quantum TEE for blind delegated quantum computation with a classical client: single-qubit remote state rotations, a remote-state-rotation ideal functionality, composability proofs for blindness in Abstract Cryptography, and a specification using a classical secure processor, manufacturer-signed remote attestation, post-quantum signatures/authenticated encryption and a protected processor-to-quantum-apparatus path; it explicitly excludes side-channel attacks on enclave products, device counterfeiting, and does not claim verifiability; it needs a correctly fabricated device and a trusted manufacturer. The QTEE review (L06) covers hardware/software QTEE architectures for superconducting quantum computers (QC-TEE/SoteriaQ decoy-pulse obfuscation, CASQUE pulse switching, trusted controller options, QOS support) under an honest-but-curious cloud-provider model, with fault injection and supply-chain attacks left to future work; its TRNG is an assumed off-the-shelf component for output randomization and design of TRNGs is stated not to be its focus. HSM-QCC (L07, public project page only) describes an HSM-based trusted module with single-qubit rotations for UBQC-style delegated photonic quantum-cloud computing and publishes no work packages, deliverables or technical results on that page. None of the three reports an entropy-source telemetry envelope, health policy, evidence record, audit log, checkpoint or release boundary; they are generic TEE/enclave/attestation and circuit-privacy prior art, and the repository claims no TEE, HSM-QCC or hardware-security contribution.
- **Statistical test suites and filtering.** ETSI TR 104 171 Annex E and NIST SP 800-22 describe statistical batteries; Annex C describes Bloom-filter post-processing for a simulation-oriented source. Neither establishes cryptographic unpredictability, and the repository implements neither as its contribution.

## 5. Narrow candidate gap statement (conditional, not for public claim yet)

Subject to full-text checks, patent search, host-lab confirmation and the G2/G3/G4 evidence gates, the only candidate defensible contribution is the **conjunction** of:

1. a source-specific, telemetry-derived operational envelope and health policy for the FONQP femtosecond-laser source, with a documented model, calibrated thresholds and held-out evaluation reporting detection and false-alarm behaviour by fault class; and
2. a canonical evidence protocol bound to the exact delivered bytes, source/configuration state, freshness and consumer job, enforced at a fail-closed release boundary whose safety invariants are machine-checked under an explicit adversarial buffer model; and
3. an end-to-end, pre-registered comparison of baseline, software-only and hardware-assisted configurations under one fault matrix, with ablations and cost metrics.

Each generic element appears in prior guidance or standards. The candidate contribution is the **specific construction, its source-specific calibration/evaluation, and the verifiable boundary property taken together** — not any single component. On current evidence, element 1 is untested, element 2 is software-only and not machine-checked, and element 3 has not started. The gap statement should therefore remain internal until Gate G1 and the relevant evidence gates are satisfied.

If the prior-art/host-lab overlap check removes novelty (plan risk R1), the fallback in plan v2 is to re-scope toward an **evaluation and formal-verification** question before investing in RTL, and to stop duplicating any component the host already has.

## 6. Prior-art map (themes, entries and caveats)

| Theme | Matrix entries | Verification/read level | Implication for claims |
|---|---|---|---|
| FONQP source and femtosecond-laser TRNG | L01, L02 | Metadata + abstract-level notes; full text and supplement not read | Host-lab prior work, not ours; unknown overlap on telemetry/monitoring. Highest-priority full read. |
| QRNG reviews, certified and device-independent randomness | L08, L09, L10–L14 | Metadata/abstract-level; content not deep-read | Contrast and framing only; no quantum certification claim. |
| Entropy-source standards and health tests | L03, L15, L16 | L03 clause-level note + errata; L15/L16 metadata only | Generic validation, health testing and construction prior art; source-specific envelope is the gap, not health testing itself. |
| QRNG implementation, monitoring, provenance, EZT | L04 | Clause-level note (clauses 1–6, Annexes A–E) | Generic monitoring/provenance/EZT guidance exists; cannot claim those ideas; no EZT-compliance claim. |
| Quantum cryptography context | L12 | Metadata/abstract-level | Context only. |
| TEE/quantum-cloud/HSM context | L05–L07 | L05 read from arXiv v3 preprint; L06 open-access full text read; L07 public project page read in full (no work packages/publications there) | Quantum-TEE circuit privacy, enclave remote attestation and HSM-for-UBQC context; no entropy-source telemetry/health, evidence-record, audit or release-boundary construction found in the public material; non-public HSM-QCC work and host-lab overlap remain unknown; no TEE/HSM novelty claim. |
| Secure and tamper-evident audit logs; transparency logs | L20–L22 | Metadata/abstract-level; L21 publisher page bot-blocked, DOI resolved via OpenAlex | Generic audit-log integrity prior art; our chain/checkpoint is weaker and not CT. |
| Standard cryptographic primitives and encoding | L18, L19 | Metadata verified; content not clause-audited | No new primitive; no RFC conformance audit claim. |
| Key management | L17 | Metadata verified; content not clause-audited | Software-only keys, no SP 800-57 compliance claim. |
| Statistical tests and bias filtering | L04 Annex C/E, L15 | Annex C/E read as secondary; L15 metadata only | Statistical testing/filtering is not entropy proof; not our contribution. |

## 7. Falsifiers and Gate G1 kill criteria

Gate G1 is defined in plan v2 as: **specific non-duplicative claim survives; access terms documented.** This draft would be falsified or narrowed by any of the following:

1. **Host-lab overlap or IP restriction:** the host discloses existing monitoring/envelope, provenance, evidence-record or release-boundary work, or IP/confidentiality terms that cover it. Action: drop or re-scope the overlapping component; consider the evaluation/formal-verification fallback before RTL investment.
2. **No source or raw-data access (risk R2):** written access terms are not agreed by the end of Month 2. Action: software-only synthetic Track S with explicit framework-study labelling; remove source-specific C1 language.
3. **Telemetry insufficient (risk R3):** normal drift and chosen fault classes are not separable on development sessions. Action: narrow RQ1/RQ2 to observable fault classes or report a negative result; do not invent sensor variables.
4. **No hardware/formal toolchain (risk R4):** no FPGA/SoC board or formal tool run. Action: remove hardware-assisted and machine-checked claims; keep only what is tested.
5. **Boundary property fails or is bypassable:** the implemented release boundary cannot be verified under the stated buffer model. Action: remove the C2 formal-claim language.
6. **No measurable configuration difference:** Action: remove C3.
7. **Patent overlap:** a patent claim covers the construction. Action: re-scope; no freedom-to-operate conclusion is made here because no patent search has been done.

## 8. What can be said publicly now

- This is a **software-only, synthetic-data prototype** (package 0.6.0, wire protocol v0.3) with bounded software claims K-01…K-12 in `docs/review/GATE_G3_EVIDENCE_PACK.md`; Gate G3 is assembled for review and **not closed**.
- No physical experiment, hardware implementation, RTL, formal proof, entropy estimate, QRNG certification, ETSI EZT compliance, NIST SP 800-90B validation, or novelty/priority claim is made.
- NIST SP 800-90B and ETSI TR 104 171 may be cited as **public context** using the clause-level notes with their stated limits; they do not validate or certify this repository.
- Literature entries are metadata-verified only unless a note says otherwise; no finding is attributed to a paper that has not been read.

## 9. Open actions to complete WP1 and Gate G1

1. Deep-read the FONQP 2026 paper and supplement; write the two-page technical note on estimator, assumptions, Borel Selector and telemetry required by the fixed 14-day start list.
2. ~~Deep-read L05, L06 and L07 (QEnclave, QTEE, HSM-QCC)~~ — done at section/public-page level in D-022 (`NOTES_TEE_RELATED_WORK.md`); no overlap with the evidence protocol or telemetry envelope was found in the public material. Remaining: monitor public HSM-QCC outputs and ask the host laboratory about non-public work packages/overlap; read the npj version of record for L05 if page-level citation is needed.
3. Perform and document a patent search (databases, search strings, dates, relevant claims/families, limitations). None has been done yet.
4. Send `docs/plan/HOST_LAB_QUESTIONS.md` to the host laboratory, log the date and response, and resolve the IP/confidentiality questions.
5. Agree written access, data, publication and IP terms before collecting any laboratory data.
6. Replace this draft with a reviewed novelty memo (v1.0) that records the final C1–C3 statement, evidence and reviewer/G1 decision.
7. Complete the pre-registration `[AT FREEZE]` fields once track, thresholds, seeds and stack versions are decided; obtain the external timestamp/DOI before held-out collection.
8. Record the G1 decision in the decision log only when the above are documented; G1 remains **open** until then.

## 10. Version and sign-off block

| Field | Value |
|---|---|
| Version | 0.2 (draft) |
| Date | 1 January 2027 |
| Author | Repository author (draft for WP1) |
| Status | Draft, unapproved, not a novelty clearance |
| Basis snapshot | Literature matrix 22 entries (metadata-verified; reading notes for L03–L06 and full public-page read of L07); NIST SP 800-90B + errata note; ETSI TR 104 171 note; TEE/HSM related-work note (L05–L07); package 0.6.0 / G3 evidence pack |
| Next review | After FONQP full read, patent search, HSM-QCC non-public material and host-lab response |
| Reviewer / G1 decision | Blank — not yet reviewed |

## 11. References

- `docs/plan/BEST_RESEARCH_PLAN.md` (adopted plan v2, §1.2–§1.3, §6, §7.3, §8, §10).
- `docs/literature/LITERATURE_MATRIX.csv` (L01–L22).
- `docs/literature/NOTES_NIST_SP800_90B.md`.
- `docs/literature/NOTES_ETSI_TR_104_171.md`.
- `docs/literature/NOTES_TEE_RELATED_WORK.md`.
- `docs/review/GATE_G3_EVIDENCE_PACK.md`.
- `docs/plan/HOST_LAB_QUESTIONS.md`.
- `docs/decision_log/DECISION_LOG.md` (D-013, D-019, D-020, D-021, D-022).
