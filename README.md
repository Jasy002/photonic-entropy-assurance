# Photonic Entropy Assurance

**Hardware-Assisted Runtime Assurance and Provenance for Photonic Physical Entropy in Quantum-Computing Workflows**

Research repository of **Jasmine Sultana** ([Jasy002](https://github.com/Jasy002)) · ORCID [0009-0002-4044-8611](https://orcid.org/0009-0002-4044-8611)

[![CI](https://github.com/Jasy002/photonic-entropy-assurance/actions/workflows/ci.yml/badge.svg)](https://github.com/Jasy002/photonic-entropy-assurance/actions/workflows/ci.yml)

> **Status:** proposed work. Laboratory access, hardware availability, IP clearance, novelty and experimental results are **not yet confirmed**. The software in this repository is a **synthetic software-only assurance MVP** — it does not use or certify photonic/quantum randomness.

---

## What is in this repository

| Path | Contents |
|---|---|
| `docs/proposal/` | Full doctoral-level research proposal (`.docx` canonical + generated `PROPOSAL.md`) |
| `docs/roadmap/` | Complete 12-month research roadmap and execution plan v1 (`.docx` + generated `ROADMAP.md`) |
| `docs/review/PROPOSAL_AND_PLAN_REVIEW.md` | Independent review of both documents, reference verification results, MVP defect findings, required revisions |
| `docs/plan/BEST_RESEARCH_PLAN.md` | **Adopted research plan v2**: sharper claims with falsification conditions, protocol v0.2, gated timeline, fallbacks |
| `docs/plan/HOST_LAB_QUESTIONS.md` | Questions and outreach log for the prospective host laboratory (FONQP, IIT Kharagpur) |
| `docs/threat_model/THREAT_MODEL.md` | Draft threat model v0.2 (threats, assumptions, controls, test status) |
| `docs/data_dictionary/DATA_DICTIONARY.md` | Telemetry, health report and evidence schema drafts |
| `docs/literature/LITERATURE_MATRIX.csv` | Verified starting literature/standards matrix |
| `docs/decision_log/DECISION_LOG.md` | Decisions D-001… with rationale; append-only |
| `experiments/protocols/` | Experiment matrix E0–E12 and pre-registration statistical analysis plan |
| `experiments/run_manifests/` | Run manifest template |
| `configs/`, `data/`, `notebooks/`, `figures/`, `paper/` | Placeholders and data-governance notes for upcoming work |
| `src/pea/`, `tests/`, `run_demo.py` | Synthetic software assurance MVP (Python 3.11+, standard library only) |
| `tools/docx_to_md.py` | Regenerates the Markdown copies from the `.docx` sources |

## Quick start (MVP)

No third-party packages are required.

```powershell
# Windows PowerShell (from the repository root)
python -m unittest discover -s tests -v
python run_demo.py
```

```bash
# Linux / macOS
python3 -m unittest discover -s tests -v
python3 run_demo.py
```

Optional editable install and CI-identical test run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
python -m unittest discover -s tests -v
```

## What the MVP does

- synthetic deterministic byte source (`SyntheticSource`, **not** a photonic source);
- basic format/operational checks with **demo-only** thresholds (size, byte diversity, extreme-byte fraction, adjacent repeats);
- SHA-256 batch digest; canonical JSON; HMAC-SHA-256 evidence tag for the prototype (a shared-secret MAC, **not** a digital signature);
- job binding, `policy_version` check, in-memory counter/batch replay prevention;
- fail-closed release decision to a mock consumer, robust to malformed signature/evidence input (16 unit tests).

## What the MVP does NOT do or prove

- It does not generate, estimate or certify photonic/quantum randomness, min-entropy or NIST SP 800-90B compliance.
- Demo health thresholds are not derived from source telemetry and must not be presented as validated.
- Replay state is **in-memory** and is lost on restart; there is no TOCTOU buffer protection; keys are hard-coded demo keys.
- It does not yet implement Ed25519, persistent freshness state, the full evidence schema, Qiskit integration or FPGA enforcement — those are planned in `docs/plan/BEST_RESEARCH_PLAN.md`.

## Six-month / twelve-month execution at a glance

Read `docs/plan/BEST_RESEARCH_PLAN.md` for the full plan. Summary: **WP0–WP8** across a gated 12-month track (M.Tech / first paper) with a fallback to a software-only synthetic study if host-lab access or FPGA hardware is not confirmed by the Month-2 gate; an optional 18–24-month doctoral extension covers full physical validation and hardware evaluation.

## Claim discipline (applies to every file in this repository)

- Use **PPES** (photonic physical entropy source) unless a quantum security proof justifies "QRNG".
- Never equate statistical tests with entropy or quantum certification.
- Never report simulated or synthetic faults as physical measurements.
- Never claim novelty for generic provenance, attestation, monitoring, FPGA gating or QTEE; the contribution is conditional on prior-art and host-lab overlap clearance.
- Never put private keys, lab secrets or restricted raw data in Git.

## Citation and licence

See `CITATION.cff`. Code is MIT-licensed (`LICENSE`); research documents under `docs/` are © 2026 Jasmine Sultana, shared for academic review, all rights reserved unless a separate document licence is added.

## Contact

Open an issue on this repository or contact the author through GitHub ([@Jasy002](https://github.com/Jasy002)).
