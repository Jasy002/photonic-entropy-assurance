# Decision Log

Record every material planning, scope, protocol or claims decision here at the time it is made. The roadmap asks for: what was decided, why, evidence, date, who approved/owner. New entries are appended; do not rewrite history.

## Decisions taken at repository creation (31 December 2026)

| ID | Decision | Rationale | Evidence | Status |
|---|---|---|---|---|
| D-001 | Adopt the v1 proposal and roadmap as the scholarly foundation, with revisions, and adopt `docs/plan/BEST_RESEARCH_PLAN.md` (v2) as the execution plan of record. | Independent review found the work rigorous and honest but requiring sharper novelty claims, two-track timeline, concrete crypto/formal/statistical specifics. | `docs/review/PROPOSAL_AND_PLAN_REVIEW.md` | Accepted |
| D-002 | Structure the research repository following the roadmap repository layout, using `pea` as the Python package name with `src/` layout, stdlib-only MVP, CI and 16 tests. | Reproducibility from day 1; matches roadmap §12 while keeping a simple importable package. | `pyproject.toml`, `.github/workflows/ci.yml`, `tests/test_pipeline.py` | Accepted |
| D-003 | Fix the four MVP defects found in review: literal `\n` printing, crash on malformed signature, confounded tamper demo, unchecked `policy_version`. | Fail-closed behaviour on hostile input and clear demonstration; no change to scientific scope. | `src/pea/provenance.py`, `src/pea/controller.py`, `run_demo.py`, tests | Accepted |
| D-004 | Keep HMAC-SHA-256 only as a clearly labelled MVP demo mechanism; target Ed25519 over canonical encoding for protocol v0.2. | HMAC uses a shared secret and is not a digital signature; proposal already specifies Ed25519 as initial prototype. | Proposal §10.3; `src/pea/provenance.py` docstring | Accepted (pending WP4) |
| D-005 | Treat in-memory replay state, demo-only health thresholds and missing TOCTOU protection as declared limitations, not solved properties. | Honest claims; roadmap and README already require this discipline. | Review §4; `README.md` | Accepted |
| D-006 | Create the GitHub repository under `Jasy002` as **private** until IP/patent and host-lab overlap clearance is obtained. | Proposal flags unconfirmed IP clearance and a 2026 patent; accidental public disclosure could harm novelty. | Proposal status line; `docs/plan/BEST_RESEARCH_PLAN.md` §10 | Accepted — revisit after Gate G1 |

## Template for future decisions

| ID | Date | Decision / question | Evidence considered | Decision and rationale | Owner / next action |
|---|---|---|---|---|---|
| D-0xx | YYYY-MM-DD | | | | |
