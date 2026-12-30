"""Unit tests for the synthetic Photonic Entropy Assurance MVP."""
from __future__ import annotations

import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from pea.controller import ReleaseController
from pea.health import assess_batch
from pea.provenance import build_evidence, sign_evidence
from pea.source import SyntheticBatch, SyntheticSource

KEY = b"unit-test-only-secret"


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.source = SyntheticSource(seed=12345)
        self.batch = self.source.acquire("job-A", 2048)
        self.health = assess_batch(self.batch.payload)
        self.evidence = build_evidence(self.batch, self.health, counter=1)
        self.signature = sign_evidence(self.evidence, KEY)

    # --- happy path ---------------------------------------------------------

    def test_valid_batch_is_accepted(self):
        controller = ReleaseController(KEY)
        result = controller.authorize(
            self.batch, self.health, self.evidence, self.signature, "job-A"
        )
        self.assertTrue(result["accepted"], result["reasons"])
        self.assertEqual(result["reasons"], [])

    def test_sequential_batches_with_increasing_counters_are_accepted(self):
        second = self.source.acquire("job-A", 2048)
        second_health = assess_batch(second.payload)
        second_evidence = build_evidence(second, second_health, counter=2)
        second_signature = sign_evidence(second_evidence, KEY)

        controller = ReleaseController(KEY)
        first_result = controller.authorize(
            self.batch, self.health, self.evidence, self.signature, "job-A"
        )
        second_result = controller.authorize(
            second, second_health, second_evidence, second_signature, "job-A"
        )
        self.assertTrue(first_result["accepted"], first_result["reasons"])
        self.assertTrue(second_result["accepted"], second_result["reasons"])

    # --- integrity / binding ------------------------------------------------

    def test_modified_payload_is_rejected(self):
        controller = ReleaseController(KEY)
        altered = replace(
            self.batch,
            payload=self.batch.payload[:-1] + bytes([self.batch.payload[-1] ^ 1]),
        )
        result = controller.authorize(
            altered, self.health, self.evidence, self.signature, "job-A"
        )
        self.assertFalse(result["accepted"])
        self.assertEqual(result["reasons"], ["payload_digest_mismatch"])

    def test_wrong_job_is_rejected(self):
        controller = ReleaseController(KEY)
        result = controller.authorize(
            self.batch, self.health, self.evidence, self.signature, "job-B"
        )
        self.assertFalse(result["accepted"])
        self.assertEqual(result["reasons"], ["job_id_mismatch"])

    def test_batch_id_mismatch_is_rejected(self):
        altered_evidence = replace(self.evidence, batch_id="syn-batch-999999")
        altered_signature = sign_evidence(altered_evidence, KEY)
        result = ReleaseController(KEY).authorize(
            self.batch, self.health, altered_evidence, altered_signature, "job-A"
        )
        self.assertFalse(result["accepted"])
        self.assertIn("batch_id_mismatch", result["reasons"])

    def test_policy_version_mismatch_is_rejected(self):
        other_policy = build_evidence(
            self.batch, self.health, counter=1, policy_version="other-policy"
        )
        other_signature = sign_evidence(other_policy, KEY)
        result = ReleaseController(KEY).authorize(
            self.batch, self.health, other_policy, other_signature, "job-A"
        )
        self.assertFalse(result["accepted"])
        self.assertEqual(result["reasons"], ["policy_version_mismatch"])

    def test_tampered_evidence_field_is_rejected(self):
        tampered_evidence = replace(self.evidence, job_id="job-A", counter=99)
        result = ReleaseController(KEY).authorize(
            self.batch, self.health, tampered_evidence, self.signature, "job-A"
        )
        self.assertFalse(result["accepted"])
        self.assertIn("invalid_evidence_authentication", result["reasons"])

    # --- replay / freshness -------------------------------------------------

    def test_replay_is_rejected(self):
        controller = ReleaseController(KEY)
        first = controller.authorize(
            self.batch, self.health, self.evidence, self.signature, "job-A"
        )
        second = controller.authorize(
            self.batch, self.health, self.evidence, self.signature, "job-A"
        )
        self.assertTrue(first["accepted"])
        self.assertFalse(second["accepted"])
        self.assertIn("stale_or_replayed_counter", second["reasons"])
        self.assertIn("replayed_batch_id", second["reasons"])

    def test_out_of_order_counter_is_rejected(self):
        second = self.source.acquire("job-A", 2048)
        second_health = assess_batch(second.payload)
        first_party = build_evidence(second, second_health, counter=5)
        late = build_evidence(second, second_health, counter=4)
        controller = ReleaseController(KEY)
        first_result = controller.authorize(
            second, second_health, first_party, sign_evidence(first_party, KEY), "job-A"
        )
        late_result = controller.authorize(
            second, second_health, late, sign_evidence(late, KEY), "job-A"
        )
        self.assertTrue(first_result["accepted"], first_result["reasons"])
        self.assertFalse(late_result["accepted"])
        self.assertIn("stale_or_replayed_counter", late_result["reasons"])

    # --- authentication / robustness ---------------------------------------

    def test_bad_signature_is_rejected(self):
        controller = ReleaseController(KEY)
        result = controller.authorize(
            self.batch, self.health, self.evidence, "0" * 64, "job-A"
        )
        self.assertFalse(result["accepted"])
        self.assertEqual(result["reasons"], ["invalid_evidence_authentication"])

    def test_non_string_signature_is_rejected_not_raised(self):
        for bad_signature in (None, 123, b"0" * 64, object()):
            with self.subTest(signature=type(bad_signature).__name__):
                result = ReleaseController(KEY).authorize(
                    self.batch, self.health, self.evidence, bad_signature, "job-A"
                )
                self.assertFalse(result["accepted"])
                self.assertIn("invalid_evidence_authentication", result["reasons"])

    def test_non_evidence_object_is_rejected_not_raised(self):
        for bad_evidence in (None, {}, "evidence"):
            with self.subTest(evidence=type(bad_evidence).__name__):
                result = ReleaseController(KEY).authorize(
                    self.batch, self.health, bad_evidence, self.signature, "job-A"
                )
                self.assertFalse(result["accepted"])
                self.assertEqual(result["reasons"], ["malformed_evidence"])

    def test_empty_key_is_rejected(self):
        with self.assertRaises(ValueError):
            ReleaseController(b"")

    # --- health -------------------------------------------------------------

    def test_health_failure_is_rejected(self):
        unhealthy = SyntheticBatch(
            batch_id="syn-batch-000002", job_id="job-A", payload=bytes(512)
        )
        unhealthy_health = assess_batch(unhealthy.payload)
        self.assertFalse(unhealthy_health.passed)
        unhealthy_evidence = build_evidence(unhealthy, unhealthy_health, counter=1)
        unhealthy_signature = sign_evidence(unhealthy_evidence, KEY)
        result = ReleaseController(KEY).authorize(
            unhealthy, unhealthy_health, unhealthy_evidence, unhealthy_signature, "job-A"
        )
        self.assertFalse(result["accepted"])
        self.assertIn("health_check_failed", result["reasons"])
        self.assertIn("evidence_reports_health_failure", result["reasons"])

    def test_short_and_empty_batches_fail_health(self):
        self.assertIn("batch_too_small", assess_batch(b"x" * 64).reasons)
        empty = assess_batch(b"")
        self.assertFalse(empty.passed)
        self.assertIn("empty_batch", empty.reasons)
        self.assertIn("batch_too_small", empty.reasons)

    def test_synthetic_batches_pass_demo_health_thresholds(self):
        report = assess_batch(self.batch.payload)
        self.assertTrue(report.passed, report.reasons)
        self.assertEqual(report.sample_count, 2048)


if __name__ == "__main__":
    unittest.main()
