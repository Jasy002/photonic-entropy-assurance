# Documentation Index

| Order | Document | What it answers |
|---|---|---|
| 1 | `review/PROPOSAL_AND_PLAN_REVIEW.md` | Is the proposal/roadmap sound? What was verified? What must change? |
| 2 | `plan/BEST_RESEARCH_PLAN.md` | What is the adopted plan (v2)? Claims, hypotheses, architecture, timeline, gates, risks |
| 3 | `plan/HOST_LAB_QUESTIONS.md` | What must be asked/confirmed with FONQP IIT Kharagpur and logged |
| 4 | `threat_model/THREAT_MODEL.md` | Adversary, assumptions, threats T1–T12, control/test status |
| 5 | `data_dictionary/DATA_DICTIONARY.md` | Telemetry, health report and evidence schema drafts |
| 6 | `literature/LITERATURE_MATRIX.csv` | Verified starting literature and standards |
| 7 | `decision_log/DECISION_LOG.md` | What was decided, why, evidence, date, owner |
| – | `proposal/` and `roadmap/` | Original v1 documents (`.docx` canonical + generated `.md`) for archival reference |

Regenerate the Markdown copies after editing a `.docx`:

```bash
python -m pip install -e ".[dev]"
python tools/docx_to_md.py
```
