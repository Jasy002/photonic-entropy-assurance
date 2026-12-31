# Section-level reading note: QEnclave (L05), QTEE review (L06) and HSM-QCC project page (L07)

**Status:** WP1 related-work reading note (supporting D-022, 1 January 2027; sources retrieved 1 January 2027). This is a working summary of three related-work sources, not a legal, patent or freedom-to-operate analysis, not an overlap clearance and not a novelty finding. It records what the sources say and what they do **not** cover, so that the novelty/prior-art memo draft can rely on read text instead of metadata alone. It changes no code, protocol or evidence claim.

## 1. Sources and read scope

| ID | Source | Version read | Verification and file | Read scope |
|---|---|---|---|---|
| L05 | Ma, Y., Kashefi, E., Arapinis, M., Chakraborty, K., & Kaplan, M. QEnclave - A practical solution for secure quantum cloud computing. npj Quantum Information 8, 128 (2022). DOI `10.1038/s41534-022-00612-5` | **arXiv:2109.02952v3** (21 Sep 2021), 25 pages | PDF 782,107 bytes; SHA-256 `83079041d63fb78fff9b40a27b351d1851a8d658eb3f7f1bf7120fe64a387981`; file `qenclave_arxiv.pdf` | Abstract, §1, §2.1, §2.3–§2.4, §3.2, §4 (proofs in outline), §5, §6, Protocol 2, Functionality 1 |
| L06 | Trochatos, T., Xu, C., Deshpande, S., Lu, Y., Ding, Y., & Szefer, J. Trusted execution environments for quantum computers. Frontiers in Computer Science 7, 1521059 (published 18 June 2025). DOI `10.3389/fcomp.2025.1521059` | Publisher open-access PDF (CC BY), 27 pages | PDF 1,799,962 bytes; SHA-256 `bdc20193f4535b4c81bc6e64a60c52ff9f98208a16a9e8594e54c79b7c86fc99`; file `qtee_frontiers.pdf` | Abstract, §1, §4, selected parts of §5–§21 (architecture, threat models, evaluation setup, comparison, trusted controller, QOS, conclusion); detailed benchmark tables and most references not audited |
| L07 | QuantERA. Hardware Security Module for secure delegated Quantum Cloud Computing (HSM-QCC). Project page `https://quantera.eu/hsm-qcc/` | Public web page | HTML 130,953 bytes; SHA-256 `def0d19fa7add1ef77e5617a18f2474e8491581a665d8c59b303c265382c2f21`; file `hsm_qcc.html` | Whole public page (project description, consortium, call, dates, budget, status) |

**Version caveats**

- **L05:** the read version is the arXiv v3 preprint. The published npj Quantum Information version (gold open access per OpenAlex) was not retrieved: the publisher PDF endpoint returned a 3,038-byte bot/challenge response and the Edinburgh repository returned HTTP 403. The published article may differ in wording, layout and reference numbering; no page-level citation to the published version should be made from this note. Titles, authors and topic match the matrix entry.
- **L06:** read from the publisher's open-access PDF, so version and metadata are the published ones.
- **L07:** a project web page, not a peer-reviewed paper. It reports aims, consortium and administrative data only; it contains **no** work packages, deliverables, publications, technical results or metrics. The page can change without notice; the SHA-256 above identifies the copy read.

## 2. QEnclave (L05)

### 2.1 What the source is

A quantum trusted execution environment ("Quantum TEE") proposal for **blind delegated quantum computation (DQC) with a fully classical client**. A remote client uses a secure hardware device attached to a quantum server to obtain blind delegated computation while talking to the server only classically. The security argument is stated in the Abstract Cryptography framework and yields composable **blindness**; the construction is not a random number generator, an entropy source, a health-testing scheme or an audit/evidence architecture.

### 2.2 Section-level summary

| Section | Content | Relevance to this repository |
|---|---|---|
| Abstract, §1 | Problem: privacy of delegated quantum computation; information-theoretic impossibility of composable RSP over a purely classical channel; alternative: a hardware assumption. Contributions: (i) the **Remote State Rotation (RSR)** ideal functionality and a construction of remote state preparation from it; (ii) a practical QEnclave built from a classical TEE plus protected interaction with the quantum apparatus. Claims "perfect blindness" under the hardware assumption; explicitly says the protocol does **not** offer verifiability. | Different problem domain (circuit privacy of delegated computation), not entropy assurance or evidence release. Its "hardware assumption" is exactly the kind of assumption this repository's software-only prototype does **not** have. |
| §2.1 | TEE background: tamper-resistant environment isolated from the rich execution environment; properties claimed: authenticity of executed code, integrity of run-time states, confidentiality of code and data, remote attestation; examples: smartcards, TPM, Intel SGX, ARM TrustZone. Remote attestation is signed by the TEE manufacturer; anonymous attested execution functionality `G_att` (Functionality 1). | Establishes that remote attestation and hardware roots of trust are prior, established TEE concepts. The repository has no TEE, no manufacturer attestation, no TPM/SGX/TrustZone and must not borrow "enclave", "attested" or "TEE" for its software-only records and checkpoints. |
| §2.2–§2.3 | Quantum notation and Abstract Cryptography: resources, converters, distinguishers; a protocol constructs an ideal resource from a real resource within epsilon if correctness and security (existence of a simulator) hold. | A formal, composability-oriented proof style. It concerns blindness of delegated computation, not a machine-checked release-boundary invariant for evidence; nothing here discharges the repository's C2 formal-methods requirement. |
| §2.4 | DQC notions: blindness (server learns nothing about computation, input, output) and verifiability (client can check the result); ideal functionalities and universal blind quantum computation (UBQC). | Terminology contrast only. |
| §3.1–§3.2 | Remote state preparation (RSP) functionalities; §3.2 cites the impossibility of composable-secure RSP from a classical channel alone, motivating an extra (hardware) assumption. | Shows why hardware assumptions enter this line of work; the repository makes no comparable formal impossibility or hardware claim. |
| §4 | **RSR ideal functionality** (Definition 7): after receiving a single-qubit state from the server interface, it applies a rotation by an angle chosen uniformly at random from a fixed set, outputs the rotated state at the server interface and the angle at the client interface. Lemma 1 and Theorems 3–4 argue that UBQC with RSR constructs DQC with perfect blindness in the Abstract Cryptography framework (the proof equations are satisfied with epsilon = 0) and hold even if the server controls the qubit source. | The only "randomness" here is the uniform choice of a rotation angle from a fixed set in an ideal functionality. That is not entropy generation, entropy estimation, health testing or random bit certification. |
| §5 | **Specification**: QEnclave is built from a standard secure processor plus a quantum apparatus implementing single-qubit rotations, with the apparatus and the processor-to-apparatus link inside the trusted area. Protocol 2: key exchange (DDH-based exchange or KEMs are mentioned), post-quantum signatures for remote attestation, and authenticated encryption of rotation angles; the client verifies the manufacturer-signed attestation and asserts that a ciphertext has not been seen before (anti-replay check). | Shows the full stack a hardware-assisted design needs: trusted fabrication, TEE attestation, post-quantum signature/key establishment, protected processor-to-quantum-device path. None of these components exists in this repository. The anti-replay check is a protocol-level freshness check, not a ledger, audit chain or checkpoint. |
| §5 (assumptions) and §6 | Explicit exclusions: QEnclave is assumed fabricated correctly by a certified manufacturer; hardware-dependent attacks such as side-channel attacks on specific enclave products are excluded; counterfeiting the QEnclave is not considered; verifiability is left open (trap-qubit technique does not directly transfer); further applications (e.g. semi-quantum money) are speculative. | The source states its own trust and physical assumptions plainly. It offers no support for any claim of side-channel resistance, hardware assurance or verifiability on the repository's side. |

### 2.3 What the source does not cover

A keyword scan of the extracted arXiv v3 text found **no** occurrence of "entropy", "QRNG", "audit", "provenance", "health test", "monitoring" or "rollback"; "remote attestation" occurs in the TEE sense (manufacturer-signed attestation of an enclave). The word "random" in the extracted text is limited to "random number generator" in the TPM description and to random choice of rotation angles.

The source contains:

- no entropy-source model, min-entropy estimate, estimator, health test or telemetry envelope;
- no evidence record, canonical encoding, signature format, ledger, audit log or checkpoint;
- no notion of a release boundary binding verified evidence to released bytes, and no formal or machine-checked invariant about releasing data;
- no statistical or adversarial trial results about an entropy source or evidence pipeline.

Its formal proofs are for **blindness** of delegated quantum computation in the Abstract Cryptography framework.

## 3. QTEE review (L06)

### 3.1 What the source is

A journal article that consolidates and extends the authors' earlier work on **quantum trusted execution environments (QTEEs)** for cloud quantum computers: QC-TEE, SoteriaQ, CASQUE, trusted controller architectures, and quantum operating-system (QOS) support. It is a hardware/architecture and systems-security paper about **protecting the confidentiality of quantum circuits and data from an honest-but-curious cloud provider or insider**. It is not an entropy-source, QRNG, health-testing or audit-evidence paper.

### 3.2 Section-level summary

| Section | Content | Relevance to this repository |
|---|---|---|
| Abstract, §1 | Motivation: cloud quantum providers or insiders can read circuits and control pulses. Contributions: decoy-pulse obfuscation (QC-TEE/SoteriaQ), pulse-switching obfuscation (CASQUE), system software and QOS support, and threat-model/architecture categorisation. Targets superconducting qubit machines. | Confirms that a substantial hardware-security literature exists around quantum-cloud TEEs. It concerns circuit privacy, not entropy assurance or an evidence/release protocol. |
| §4 Threat models | Entities: user, cloud provider (including malicious insiders), quantum-computer manufacturer. Provider assumed **honest-but-curious** (performs requested operations, may try to learn); attacker means include directly reading submitted circuits/pulses and collecting side-channel traces (power, EM). Two threat models: A (trusted QPU, untrusted controller) and B (untrusted QPU, trusted controller, e.g. classical CPU/FPGA controller protected by TEE-like mechanisms). Fault-injection and supply-chain/hardware-modification attacks are explicitly left to future work. | Its adversaries and assets (circuit confidentiality) differ from this repository's threat model (evidence integrity, freshness, fail-closed release, rollback). It cannot be cited as prior art on those mechanisms, and it does not validate them. |
| §5–§10 SoteriaQ | Adds hardware inside the dilution refrigerator: decryption engine and input bitmap, RF switches with a hardware security engine to attenuate decoy pulses, encryption engine plus a **TRNG** for the optional randomize-output function. Post-quantum public-key cryptography to establish a shared secret and symmetric cryptography (an AES-GCM hardware implementation is mentioned). | The TRNG is a **given off-the-shelf component**: the paper says existing TRNG designs are available and that TRNG design is not the focus of the study. It provides no entropy assessment, health test, monitoring or provenance for that TRNG. This is the only role of randomness in the paper. |
| §8–§10 SoteriaQ evaluation | Fidelity/variational-distance evaluation on IBM 7-qubit and 27-qubit machines and an Aer simulator, 22 QASMBench benchmarks; the authors state they cannot modify IBM Quantum computers and therefore evaluate expected impact; combinatorial attack-complexity estimates (assume attacker does not know the circuit; with some algorithm knowledge the examples still exceed 2^256); scalability and expected power estimates. | Demonstrates evaluation practice for hardware-security proposals (simulation plus limited real-backend runs of fidelity impact, combinatorial attack complexity). This is neither a physical implementation of the proposed hardware nor a template for the repository's C3 configuration comparison. |
| §11–§18 CASQUE | Alternative obfuscation by switching pulses between control/drive channels (Beneš networks), encrypted metadata for channel mapping, extended CASQUE+ with dummy qubits/gates; fidelity evaluation on a 7-qubit IBM machine assuming ideal switches; comparison with SoteriaQ in terms of delay/security trade-off; both application-agnostic. | Another architecture for circuit privacy. No entropy monitoring, evidence record, audit or release boundary. |
| §19 Trusted controller | Abstracted controller as CPU/FPGA plus DAC/ADC; four trust combinations; discusses what a trusted CPU/FPGA or DAC/ADC could do (decrypt circuits, add gates and inverses, swap qubits, dummy shots, hide power signatures, inject noise). | Presented as an architecture discussion and roadmap under an honest-but-curious passive-attack model; active attacks/fault injection stated as orthogonal future work. The paper does not report a measured or formally analysed implementation of the trusted-controller options. |
| §20 QOS support | Existing QTEEs (QC-TEE, SoteriaQ, CASQUE); three-phase circuit lifecycle (secure loading with encrypted metadata, execution, result return); QOS must keep each circuit associated with its encrypted metadata and track which backend can execute it, because the keys and obfuscation are backend-specific; scheduling therefore cannot move a circuit to another quantum computer; QOS changes described as minimal. | Systems-layer metadata handling for circuit obfuscation. Not evidence metadata, canonical records, audit logging, checkpoints or release-boundary enforcement. |
| §21 Conclusion | Claims feasibility, scalability and minimal overhead; future work on other quantum platforms and integrating TEE advances. | No claim or evidence relevant to this repository's candidate contributions beyond the general observation that hardware TEE work is active prior art. |

### 3.3 What the source does not cover

A keyword scan of the extracted text found **no** occurrence of "entropy", "QRNG", "attestation", "audit", "provenance" or "health test"; "random number" appears only around the assumed TRNG, and "monitor" appears once in an unrelated side-channel context.

The source contains:

- no entropy-source characterisation, min-entropy estimation, health tests, telemetry thresholds or physical-source monitoring;
- no canonical evidence record, cryptographic audit log, ledger, checkpoint, freshness anchor or rollback detection;
- no release-boundary function, released-bytes-equals-verified-bytes property, or formal/machine-checked invariant;
- no attestation/audit/provenance protocol (attestation is not discussed);
- no side-channel or physical-fault resistance result that this repository can cite as its own.

## 4. HSM-QCC project page (L07)

### 4.1 What the public page says

| Field | Content on the page |
|---|---|
| Project | Hardware Security Module for secure delegated Quantum Cloud Computing (HSM-QCC) |
| Funder/call | QuantERA, Call 2023, call topic "Applied Quantum Science", area of research "Quantum computation" |
| Start / duration / funding / status | July 2024 / 36 months / EUR 1,284,464 / In Progress |
| Coordinator | Pepijn Pinkse (University of Twente, NL) |
| Consortium listed | University of Twente (NL), QuixQuantum (DE), Veriqloud (FR), LIP6 (FR), Thales SIX GTS France (FR), Eötvös Loránd University (HU), University of Edinburgh (UK) |
| Aim | An independent trusted execution module (a modified HSM with single-qubit quantum rotation capability) co-located with a quantum cloud platform; remote users obfuscate computations over classical cryptographic channels following the Universal Blind Quantum Computing principle, using a general-purpose compiler; integration of software and hardware to establish secure optical access for photonic quantum computing in a multi-user cloud; validation and demonstration phases |
| Stated lineage | Built on the QEnclave concept (cites Ma et al., npj Quantum Information 8, 128 (2022)); consortium members were involved in QEnclave |

### 4.2 What the page does not cover

The page lists no work packages, deliverables, milestones, publications, technical results or metrics. A keyword scan of the saved page found **no** occurrence of "entropy", "random", "attestation", "audit", "monitoring", "telemetry", "health", "provenance" or "work package", and no mention of the host laboratory, IIT Kharagpur or a femtosecond-laser source. The two occurrences of "photonic" and one of "optical" refer to secure optical access for photonic quantum computing.

**Limits of this evidence:** absence of mention on a public page is not evidence of absence of non-public work. The page does not disclose the project's work packages or deliverables; overlapping work, if any, can only be ruled out by the host laboratory's answer and, where relevant, the project's own publications and deliverables. No patent or IP search was performed.

## 5. Implications for candidate claims C1–C3 and the memo draft

| Candidate claim | What L05–L07 contain | Implication |
|---|---|---|
| **C1** FONQP-specific telemetry envelope and health policy with calibrated thresholds and held-out evaluation | Nothing. No physical entropy source, telemetry, monitoring thresholds or health tests appear in L05 or L06; L07's public page concerns circuit privacy in delegated quantum computing. | No public-document overlap found; the C1 gap statement is unchanged at public-document level and remains **open and conditional** on FONQP full text, patent search and host-lab answers. |
| **C2** Evidence protocol and release-boundary construction with machine-checked safety invariants | Nothing at the construction level: no evidence records, audit logs, checkpoints, freshness anchors or release-boundary functions. L05 uses hardware TEE remote attestation and formal composability proofs for **blindness**; L06 assumes TEE/trusted controller hardware and gives architecture/evaluation, no attestation or audit protocol. | No prior construction of the repository's evidence protocol was found in these sources. However, L05 shows the hardware root of trust, manufacturer attestation, post-quantum signatures and formal model required for a hardware-assisted design, and L06 shows TEE/trusted-controller architecture work is active prior art. The repository has none of those components and still has no machine-checked invariant; C2 remains **narrowed and not currently substantiated**, and the software prototype must not borrow TEE/enclave/attested language. |
| **C3** End-to-end measured configuration comparison under one fault matrix | Nothing comparable. L06 reports fidelity/variational-distance evaluations and combinatorial attack-complexity estimates for obfuscation proposals (partly on IBM backends and a simulator, without hardware modification). | Not a predecessor of the planned comparison; C3 remains **not started**. |

**Do not cite L05–L07 as:** evidence that the repository's protocol is novel; a security proof of any repository mechanism; validation of the software-only checkpoints or audit chain; support for a TEE, enclave, attestation or hardware-security claim; or a statement that no overlapping work exists (non-public work packages and host-lab work remain unknown).

## 6. Open items

1. **HSM-QCC non-public material:** obtain work-package/deliverable/publication information where public, and ask the host laboratory directly about HSM-QCC participation or overlap (the question is in `docs/plan/HOST_LAB_QUESTIONS.md`).
2. **L05 published version:** if a citation needs the npj Quantum Information version of record (page numbers, exact wording), retrieve the published article through a legitimate channel and confirm that the read arXiv v3 text matches on the cited points.
3. **Patent and IP overlap:** not addressed here; still pending for Gate G1.
4. **Other matrix entries:** L01/L02 (FONQP 2026 and precursor) remain metadata/abstract-level only; L08–L22 are metadata-verified unless a note says otherwise.

## 7. Sources

- L05: Ma, Y., Kashefi, E., Arapinis, M., Chakraborty, K., & Kaplan, M. QEnclave - A practical solution for secure quantum cloud computing. npj Quantum Information 8, 128 (2022), DOI `10.1038/s41534-022-00612-5`; read from arXiv:2109.02952v3 (21 Sep 2021).
- L06: Trochatos, T., Xu, C., Deshpande, S., Lu, Y., Ding, Y., & Szefer, J. Trusted execution environments for quantum computers. Frontiers in Computer Science 7, 1521059 (2025), DOI `10.3389/fcomp.2025.1521059`, open access CC BY.
- L07: QuantERA project page, Hardware Security Module for secure delegated Quantum Cloud Computing (HSM-QCC), `https://quantera.eu/hsm-qcc/`, retrieved 1 January 2027.
- Matrix: `docs/literature/LITERATURE_MATRIX.csv` (L05–L07).
- Related notes: `docs/literature/NOTES_NIST_SP800_90B.md`, `docs/literature/NOTES_ETSI_TR_104_171.md`, `docs/literature/NOVELTY_PRIOR_ART_MEMO_DRAFT.md`.
