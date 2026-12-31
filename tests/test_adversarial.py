"""Tests for the repeatable adversarial evaluation harness (software only)."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pea.adversarial import (
    SCENARIOS,
    ScenarioSpec,
    TrialOutcome,
    run_suite,
)
from pea.keys import Signer
from pea.stats import clopper_pearson_lower_one_sided


class AdversarialSuiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Five repetitions cycle every malformed-input variant (the longest cycle is 5).
        cls.report = run_suite(repetitions=5, seed=20261231)

    def test_every_declared_scenario_passes_all_trials(self):
        report = self.report
        self.assertEqual(len(report.scenarios), len(SCENARIOS))
        self.assertEqual(len(report.scenarios), 35)
        self.assertEqual(report.total_trials, 35 * 5)
        self.assertEqual(report.total_blocked, report.total_trials)
        self.assertTrue(report.all_passed)
        self.assertEqual(report.overall_rejection_rate, 1.0)
        expected_lower = clopper_pearson_lower_one_sided(report.total_blocked, report.total_trials, 0.95)
        self.assertEqual(report.overall_lower_bound_95, expected_lower)
        for item in report.scenarios:
            with self.subTest(scenario=item.scenario_id):
                self.assertEqual(item.trials, 5)
                self.assertEqual(item.blocked, 5)
                self.assertEqual(item.rejection_rate, 1.0)
                self.assertEqual(item.failures, ())
                self.assertGreater(item.lower_bound_95, 0.5)
                self.assertTrue(item.reason_codes)
                self.assertFalse(any(code.startswith("exception:") for code in item.reason_codes))
                self.assertNotIn("setup_first_request_not_accepted", item.reason_codes)

    def test_expected_reason_codes_for_representative_scenarios(self):
        by_id = {item.scenario_id: item for item in self.report.scenarios}
        expectations = {
            "E7_replay_same_gate": {
                "stale_or_replayed_counter",
                "replayed_batch_id",
                "replayed_evidence_id",
            },
            "E7_replay_after_gate_restart": {
                "stale_or_replayed_counter",
                "replayed_batch_id",
                "replayed_evidence_id",
            },
            "E7_replay_after_reset_and_self_check": {"self_check_required", "replayed_batch_id"},
            "E7_replay_after_fault_recovery": {"stale_or_replayed_counter", "replayed_batch_id"},
            "E8_modified_payload_byte": {"payload_digest_mismatch"},
            "E8_modified_evidence_field": {"invalid_evidence_authentication"},
            "E8_tampered_signature": {"invalid_evidence_authentication"},
            "E8_untrusted_signing_key": {"invalid_evidence_authentication"},
            "E8_substituted_health_report": {"health_report_digest_mismatch"},
            "E9_valid_batch_wrong_expected_job": {"job_id_mismatch"},
            "E10_health_policy_id_spoof": {"health_policy_mismatch"},
            "E10_signed_failed_health_report": {"health_check_failed", "evidence_reports_health_failure"},
            "E12_malformed_signature_inputs": {"invalid_evidence_authentication"},
            "E12_malformed_evidence_inputs": {"malformed_evidence"},
            "E12_malformed_health_report_inputs": {"malformed_health_report"},
            "E12_malformed_batch_inputs": {"malformed_batch_or_job"},
            "E12_unapproved_configuration_evidence": {"configuration_not_approved"},
            "E12_policy_version_mismatch": {"policy_version_mismatch"},
            "E12_revoked_active_key_denied": {"key_revoked"},
            "E12_removed_key_unavailable": {"key_unavailable"},
            "E12_retired_key_still_verifies_after_rotation": {"stale_or_replayed_counter", "replayed_batch_id"},
            "E12_revoked_retired_key_denied": {"key_revoked"},
            "E12_consumer_rejects_revoked_key": {"key_revoked"},
            "E11_tampered_audit_faults_gate": {"audit_integrity_failure"},
            "E11_audit_checkpoint_blocks_audit_tail_tampering": {"audit_anchor_failure"},
            "E11_audit_checkpoint_blocks_ledger_rollback_and_forgery": {"audit_anchor_failure"},
            "E12_consumer_rejects_non_release_objects": {"invalid_release_object"},
        }
        for scenario_id, required in expectations.items():
            with self.subTest(scenario=scenario_id):
                self.assertTrue(required.issubset(set(by_id[scenario_id].reason_codes)))

    def test_report_dict_and_markdown_include_scope_and_all_scenarios(self):
        payload = self.report.to_dict()
        self.assertEqual(payload["repetitions"], 5)
        self.assertEqual(payload["seed"], 20261231)
        self.assertIn("not a formal proof", payload["scope"])
        self.assertEqual(len(payload["scenarios"]), 35)
        table = self.report.markdown_table()
        self.assertTrue(table.startswith("| Scenario | Exp. |"))
        for spec in SCENARIOS:
            self.assertIn(f"`{spec.scenario_id}`", table)

    def test_same_seed_and_repetitions_are_reproducible(self):
        first = run_suite(repetitions=1, seed=77, scenarios=(SCENARIOS[0], SCENARIOS[6])).to_dict()
        second = run_suite(repetitions=1, seed=77, scenarios=(SCENARIOS[0], SCENARIOS[6])).to_dict()
        self.assertEqual(first, second)

    def test_subset_and_workdir_are_respected(self):
        spec = SCENARIOS[0]
        with tempfile.TemporaryDirectory() as tmp:
            report = run_suite(repetitions=1, scenarios=(spec,), workdir=tmp)
            self.assertEqual(len(report.scenarios), 1)
            self.assertEqual(report.scenarios[0].scenario_id, spec.scenario_id)
            trial_dir = Path(tmp) / spec.scenario_id / "0000"
            self.assertTrue((trial_dir / "ledger.json").exists())
            self.assertTrue((trial_dir / "ledger.audit.jsonl").exists())

    def test_failed_and_raising_scenarios_are_recorded_not_swallowed(self):
        def always_fails(ctx):
            return TrialOutcome(False, ("expected_failure",), "detail")

        def raises(ctx):
            raise RuntimeError("harness boom")

        scenarios = (
            ScenarioSpec("test_always_fails", ("E7",), "fails by design", "none", always_fails),
            ScenarioSpec("test_raises", ("E7",), "raises by design", "none", raises),
        )
        report = run_suite(repetitions=1, scenarios=scenarios)
        self.assertFalse(report.all_passed)
        self.assertEqual(report.total_blocked, 0)
        by_id = {item.scenario_id: item for item in report.scenarios}
        self.assertEqual(by_id["test_always_fails"].blocked, 0)
        self.assertEqual(by_id["test_always_fails"].reason_codes, ("expected_failure",))
        self.assertIn("trial 0: reasons=['expected_failure']", by_id["test_always_fails"].failures[0])
        self.assertEqual(by_id["test_raises"].reason_codes, ("exception:RuntimeError",))
        self.assertIn("exception:RuntimeError", by_id["test_raises"].failures[0])

    def test_invalid_arguments_are_rejected(self):
        for repetitions in (0, -1, True, 1.5, "10"):
            with self.subTest(repetitions=repetitions):
                with self.assertRaises(ValueError):
                    run_suite(repetitions=repetitions)  # type: ignore[arg-type]
        with self.assertRaises(ValueError):
            run_suite(repetitions=1, scenarios=())
        signer = Signer.generate()
        with self.assertRaises(ValueError):
            run_suite(repetitions=1, signer=signer, attacker=signer)


if __name__ == "__main__":
    unittest.main()
