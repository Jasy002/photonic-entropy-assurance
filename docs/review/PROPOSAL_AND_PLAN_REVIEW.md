# Independent Review and Verification of the Proposal and Research Plan

**Review date:** 31 December 2026
**Reviewer:** Independent technical review (AI-assisted) commissioned by Jasmine Sultana
**Materials reviewed:**

- `docs/proposal/Doctoral_Level_Photonic_Entropy_Assurance_Proposal.docx` (complete text, all 20 sections, 5 tables, 21 references)
- `docs/roadmap/Complete_Photonic_Entropy_Research_Roadmap.docx` (complete text, all sections, 17 tables, appendices A–D)
- `photonic_entropy_assurance_mvp` software MVP (all source files, tests, README, demo run)

**Method:** full read of both documents; cross-document consistency check; bibliographic verification against Crossref, OpenAlex, NIST CSRC, ETSI and QuantERA pages; code review and test execution; targeted probes for edge cases.

---

## 1. Verdict

**Adopt, with revisions (conditional GO).**

The proposal and roadmap are scientifically coherent, unusually disciplined about claims, and honest about what is prior art versus what is proposed. They are suitable as the foundation of a research programme and of a GitHub research repository. They are **not yet the "best possible" plan** in their current form: the novelty is real but fragile, the 12-month doctoral timeline is optimistic if hardware and laboratory access arrive late, the formal-verification and anti-replay parts are underspecified at the engineering level, and the statistical design lacks a sample-size and pre-registration plan. Section 5 lists the required revisions; the revised plan is in `docs/plan/BEST_RESEARCH_PLAN.md` and is adopted by this repository.

| Dimension | Rating | Comment |
|---|---|---|
| Problem significance | High | Real gap between statistical quality, batch provenance and fail-closed release at the consumption boundary. |
| Prior-art awareness | High | Correctly treats ETSI TR 104 171, NIST SP 800-90B, QEnclave/QTEE, HSM-QCC and FONQP as constraints on novelty. |
| Claim discipline and integrity | Excellent | No fabricated results; clear separation of established fact, assumption, hypothesis and target; explicit "must not claim" list. |
| Internal consistency (proposal ↔ roadmap ↔ code) | High | Shared terminology, three configurations A/B/C, same timeline and gates. Minor naming and scope drift noted below. |
| Novelty as currently framed | Moderate / conditional | The contribution bundle is composed of known mechanisms. It becomes defensible only with a sharper claim and written host-lab overlap clearance. |
| Feasibility in 12 months (doctoral, one researcher, hardware + lab + formal verification) | Medium–Low | Realistic only if FONQP access and FPGA/SoC are confirmed by Month 2. Excellent fit for an M.Tech project or a software-first paper. |
| Evaluation design | Good, improvable | Strong fault matrix and metric definitions; missing sample-size/power analysis, randomisation/blinding, and a timestamped pre-registration. |
| Formal-verification plan | Good at property level, weak at toolchain level | Invariants I1–I8 are well chosen; no tool, no assume-guarantee boundary, no plan for signature verification inside the gate. |
| Engineering readiness | Seed-quality, now fixed | The synthetic MVP works, but four defects were found and corrected in this repository (Section 4). |
| Reproducibility | Good moving to strong | Repository structure, CI, CITATION.cff, decision log and pre-registration templates added here. |

---

## 2. Bibliographic and factual verification

Checked on 31 December 2026 via Crossref/OpenAlex metadata, publisher landing pages, and the standards/project pages listed.

| Item in documents | Verification result | Notes |
|---|---|---|
| Paithankar, Sharma, Kar & Varshney (2026), *Femtosecond-laser-based true-random-number generator: Entropy as a service*, Physical Review Applied 25, 014039, DOI 10.1103/pnyx-thqz | **Verified** (Crossref + OpenAlex + APS abstract) | Abstract confirms femtosecond pulsed laser with chirped-pulse amplification, >0.95 bits/bit, thermal-fluctuation analysis, Borel Selector producing an (ε,m)-limiting Borel sequence. Authors and journal match. The abstract's "first of its kind" claim belongs to the FONQP authors, not to this project. |
| Sharma, Paithankar & Varshney (2023), *Femtosecond Laser based Post-Processing Free True Random Number Generator*, FiO/LS 2023, JTu5A.57, DOI 10.1364/FIO.2023.JTu5A.57 | **Verified** (Crossref) | Title, venue and year match. |
| NIST SP 800-90B (2018), DOI 10.6028/NIST.SP.800-90B | **Verified** (OpenAlex + NIST CSRC page) | NIST page carries the planning note dated 05/29/2025: "Two errata have been identified…". Proposal/roadmap instruction to consult the errata is correct. |
| ETSI TR 104 171 V1.1.1 (2026-03), *Implementation Guidelines for Quantum Random Number Generators* | **Partially verified** | The ETSI deliverable URL resolves (HTTP 200, `application/pdf`, 1,131,368 bytes). The PDF content was **not** audited page-by-page in this review; verify specific clause-level claims before citing them in a paper. |
| Ma et al. (2022), *QEnclave – A practical solution for secure quantum cloud computing*, npj Quantum Information 8, 128, DOI 10.1038/s41534-022-00612-5 | **Verified** (OpenAlex) | Authors: Ma, Kashefi, Arapinis, Chakraborty, Kaplan; npj Quantum Information, 2022. |
| Trochatos et al. (2025), *Trusted execution environments for quantum computers*, Frontiers in Computer Science 7, 1521059, DOI 10.3389/fcomp.2025.1521059 | **Verified** (Crossref) | Title, venue, year match. |
| Drahi et al. (2020), *Certified Quantum Random Numbers from Untrusted Light*, Physical Review X 10, 041048, DOI 10.1103/PhysRevX.10.041048 | **Verified** (Crossref) | Title, venue, year match. |
| *A fast and robust quantum random number generator with a self-contained integrated photonic randomness core*, Nature Electronics 7, 396–404 (2024), DOI 10.1038/s41928-024-01140-0 | **Verified** (Crossref) | Exact title confirmed; the proposal's reference list uses the correct full title. |
| QuantERA HSM-QCC (Hardware Security Module for secure delegated Quantum Cloud Computing) | **Verified** (QuantERA project page) | Call 2023, start July 2024, duration 36 months, funding €1,284,464, status "In Progress", coordinator Pepijn Pinkse (University of Twente). Public description focuses on a modified HSM providing secure delegated quantum-cloud execution via universal blind quantum computing, not on photonic entropy-batch provenance. This lowers the publicly visible overlap risk, but unpublished consortium work and the related 2026 patent still require written host-lab confirmation. |
| FONQP group page (`https://fonqp.iitkgp.ac.in/`) | **Not independently checked** | Treated as a contact reference only. |

**Document integrity:** both `.docx` files are valid ZIP/OOXML packages (19 members each, `word/document.xml` present, 5 tables in the proposal and 17 in the roadmap). Metadata is default `python-docx` output (empty title/subject, template timestamps, revision 1); filename of the roadmap carried a copied-file suffix "(1)" which was cleaned in this repository copy.

---

## 3. Internal consistency assessment

| Topic | Proposal | Roadmap | MVP code/README | Consistent? |
|---|---|---|---|---|
| Research problem and contribution boundary | Sections 4, 7 | Sections 1–4 | README "What it does / does NOT prove" | Yes |
| Three configurations A/B/C | Section 13.1 | Section 7.1 | Only partially: software pipeline without hardware gate, synthetic source only | Yes as scoped |
| Fault matrix E0–E12 | Table 3 | Section 7.2 | Simulation covers a subset (modification, replay, wrong job, health failure) | Yes at MVP stage |
| Evidence fields | Section 7.5 (full record: config/calibration/controller/firmware/nonce/timestamp) | Section 4.4 | Evidence has 7 fields only (source, batch, job, counter, digest, policy, health boolean) | **Gap**: documented as MVP subset; must not be described as the full record |
| Freshness / anti-replay | Monotonic counter or persistent ledger | Monotonic counter / consumed nonce ledger | In-memory counter and batch-ID set | **Declared limitation**; not yet persistent |
| Signature scheme | Ed25519 initial prototype, PQC evaluated separately | "Cryptographic library with documented algorithms" | HMAC-SHA-256 with shared demo key | **Declared limitation**; README correctly says HMAC is not a digital signature |
| Timeline | 12 months, gates G1–G5 | 12-month calendar + 16-week plan | README calls code "Milestone 1" | Mostly consistent; milestone labels differ (proposal G-gates vs roadmap M0–M11) |
| Terminology | PPES unless a QRNG proof exists; simulator is not quantum entropy | Same | Same, printed notice in demo | Yes |

---

## 4. Software MVP review (original folder) and fixes applied in this repository

The original `C:\TEE\photonic_entropy_assurance_mvp` passed its 5 tests and its demo ran, but four defects and several coverage gaps were found. All were fixed when migrating into this structured repository.

| # | Finding (original) | Severity | Fix in this repository |
|---|---|---|---|
| 1 | `run_demo.py` used `"\\n[1] …"` double-escaped strings, printing a literal `\n` instead of newlines. | Cosmetic | Correct `"\n…"` strings. |
| 2 | `verify_evidence()` raised `TypeError` on non-string signatures (e.g., `None`, `bytes`, integers) instead of failing closed. | Robustness / security-relevant | `verify_evidence()` now returns `False` for malformed inputs; `authorize()` rejects non-`Evidence` objects with `malformed_evidence`. |
| 3 | Demo tamper scenario reused the controller that had already accepted the batch, so rejection reasons were confounded with replay reasons. | Demonstration clarity | Each scenario uses a fresh controller (except the explicit replay scenario), isolating each failure reason. |
| 4 | `policy_version` in signed evidence was never checked; an attacker-chosen policy label signed with the same key was accepted. | Policy bypass under key compromise / misconfiguration | `ReleaseController(approved_policy_version=…)` rejects mismatches with `policy_version_mismatch`; counter type validated. |
| 5 | Test coverage was 5 tests; lacked health failure, short/empty batch, policy mismatch, batch-ID mismatch, malformed signature/evidence, counter ordering, multi-batch acceptance. | Verification gap | Expanded to 16 tests, all passing (`python -m unittest discover -s tests -v`). |
| 6 | No packaging, CI, license, citation file, or structured docs. | Reproducibility | Added `pyproject.toml`, GitHub Actions CI, `LICENSE`, `CITATION.cff`, `.gitignore`, structured docs and templates. |

Remaining MVP limitations that are **by design** and must stay visible: synthetic bytes only; demo-only health thresholds; no min-entropy estimation; no RCT/APT; in-memory replay state lost on restart (replay succeeds against a new controller instance); no time-of-check/time-of-use protection; no Qiskit or FPGA integration.

---

## 5. Substantive weaknesses and required revisions

### R1. Sharpen the novelty or it will be judged incremental (highest priority)

The proposal already concedes that generic provenance, attestation, monitoring, signed packets, FPGA gating and QTEE are prior art. Yet the contribution statement is still a *bundle*: "monitor + bind + enforce". A systems examiner or reviewer will ask what is new beyond a careful integration of known components. Fix by decomposing the claim into three falsifiable sub-claims and making each independently reportable:

- **C1 (source-specific, empirical):** a telemetry-derived operational envelope and health policy for the FONQP femtosecond-laser source, calibrated on development sessions and evaluated on held-out sessions, with detection/false-alarm confidence intervals. This is unique to the source and cannot be copied from ETSI guidance.
- **C2 (protocol + formal boundary):** an evidence record and release-boundary construction whose safety invariants (including *released bytes = verified bytes* under an explicit adversarial buffer model) are machine-checked, not only tested.
- **C3 (measured trade-offs):** end-to-end comparison of baseline, software-only and FPGA-assisted designs under the same fault matrix, with ablations isolating each mechanism's contribution.

Include a **falsification condition** per claim (e.g., if the telemetry cannot separate a chosen fault class from normal drift with useful false-alarm rate, C1 is reported as negative). Commit in advance to reporting negative results. Before any "first" claim, obtain written confirmation from FONQP/HSM-QCC that the source-specific mechanism is not already implemented or patented.

### R2. Make the timeline defensible

Twelve months for a single researcher to cover laboratory characterisation, protocol implementation, formal verification, FPGA bring-up, Qiskit integration, held-out evaluation and a manuscript is only feasible if the source data and hardware are immediately available. State two explicit tracks: a **12-month M.Tech/paper track** with hard gates and fallbacks (software-only + RTL simulation if no FPGA; synthetic-only framework paper if no lab access), and an **18–24-month doctoral extension** for physical validation, PQC signature evaluation and full ablation. Put dates and owner next to each gate.

### R3. Close the cryptographic engineering gaps

- **Canonical encoding:** choose a standard now — deterministic CBOR (RFC 8949 §4.2) or JSON Canonicalization Scheme (RFC 8785) — instead of ad hoc JSON.
- **Signature migration:** move from MVP HMAC to Ed25519 with domain separation and a versioned evidence schema; plan a separate PQC evaluation rather than mixing it into the core claim.
- **Key management:** state where the signing key lives for each architectural variant (host process vs secure element vs FPGA), who can rotate/revoke it, and why the claim changes accordingly.
- **Anti-replay durability:** specify persistent monotonic counter storage, boot/rollback semantics, and what happens if non-volatile state fails (release must fail closed).
- **Health-report binding:** sign the health result *summary* (policy ID, report digest, timestamp/counter) rather than a bare boolean, so a passing boolean cannot be detached from its evidence.
- **TOCTOU:** return/lock the verified buffer or verify inside the release gate; do not let the consumer read an unprotected copy after authorization.

### R4. Make formal verification concrete

Name the toolchain (e.g., SymbiYosys with an SMT solver for control-FSM invariants; cocotb/Verilator for simulation), map each invariant I1–I8 to the exact module and assumption, and distinguish what is proved, what is assumed (cryptographic verifier correctness, key secrecy), and what is only tested. Formal verification of the full system including host software is not credible in 12 months; bounded verification of the release state machine and buffer-ownership logic is.

### R5. Strengthen the statistical design

Pre-register primary endpoints, sample sizes and analysis methods. Illustrative anchors: bounding an FPR of 1% to ±0.5% at 95% confidence needs ≈1,520 valid batches; with zero observed failures, *n* = 300 gives a 95% upper bound near 1% (rule of three). Treat independent acquisition sessions as the replication unit, randomise fault-injection order where safe, separate development from held-out sessions, report exact confidence intervals (Clopper–Pearson or bootstrap over sessions), and pre-specify how multiple fault classes are reported (per-class, no fishing).

### R6. Resolve minor inconsistencies and housekeeping

- Align milestone labels between proposal (G1–G5) and roadmap (M0–M11/G1–G5) and reference them consistently in future documents.
- Update the roadmap Appendix D audit statement when the documents are revised; re-run the docx metadata cleanup (title, author, dates) before circulating.
- Keep the `.docx` as canonical and regenerate `PROPOSAL.md` / `ROADMAP.md` with `tools/docx_to_md.py` after edits.
- The proposal says "HMAC is not a digital signature" but code/variable names still say `signature`; acceptable for the MVP, but the protocol milestone should rename to `mac`/`tag` until Ed25519 is implemented.
- ETSI TR 104 171: perform and record a clause-level read before citing specific recommendations.

---

## 6. What to keep unchanged

- The **claim-discipline language** ("must not be claimed", "conditional novelty", physical vs simulated labelling, no fabricated thresholds) is the strongest part of both documents. Keep it verbatim in the manuscript.
- The **prior-art positioning** and honest acknowledgement that ETSI TR 104 171 narrows the novelty space; reviewers reward this.
- The **three-configuration comparison** (baseline / software / FPGA-assisted) and the **E0–E12 fault matrix**; these are a solid experimental backbone.
- The **preserve-the-source** rule (do not modify laser, detector or Borel Selector in the initial study) — it protects both novelty and experimental validity.
- The **PPES terminology** and the rule that Qiskit simulation demonstrates workflow integration, not entropy certification.

---

## 7. Bottom line

The proposal answers "is this a defensible research problem?" with **yes**. It answers "is this the strongest possible plan as written?" with **not yet**. With the revisions in Section 5 — sharper falsifiable claims, two-track timeline with fallbacks, concrete cryptography/anti-replay/formal-method choices, and a pre-registered statistical analysis plan — it becomes a strong plan suitable for adoption. Those revisions are implemented in `docs/plan/BEST_RESEARCH_PLAN.md`, which supersedes the planning sections of the v1 roadmap while preserving the original documents as the scholarly record.
