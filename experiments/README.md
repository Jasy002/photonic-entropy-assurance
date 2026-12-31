# Experiments

- `protocols/EXPERIMENT_MATRIX.md` — fault matrix E0–E12, ablation list, coverage status.
- `protocols/STATISTICAL_ANALYSIS_PLAN.md` — statistical analysis plan for pre-registration (freeze before held-out data); statistical annex to the unfrozen draft `docs/plan/PREREGISTRATION_DRAFT.md`.
- `reports/ADVERSARIAL_TEST_REPORT.md` — generated software-only adversarial evaluation report (35 scenarios x 100 trials, seed 20261231, synthetic data, TEST-ONLY keys, local software key registry, audit file and signed checkpoint file). Companion JSON: `reports/adversarial_suite_seed20261231.json`. Regenerate with `python run_adversarial_suite.py --repetitions 100 --seed 20261231 --json experiments/reports/adversarial_suite_seed20261231.json --markdown experiments/reports/ADVERSARIAL_TEST_REPORT.md`.
- `run_manifests/RUN_MANIFEST_TEMPLATE.md` — required fields per experiment run.
- `logs/` — local experiment logs (git-ignored except `.gitkeep`); publish only approved, non-sensitive logs via a release snapshot.

No physical or laboratory experimental results have been produced yet. The adversarial report is software test evidence on synthetic data, not an experiment on a photonic source and not a formal proof or hardware result.
