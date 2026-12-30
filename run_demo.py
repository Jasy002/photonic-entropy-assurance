"""End-to-end synthetic demo for the Photonic Entropy Assurance MVP.

Run from the repository root:
    python run_demo.py
"""
from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from pea.consumer import MockQuantumWorkflowConsumer
from pea.controller import ReleaseController
from pea.health import assess_batch
from pea.provenance import build_evidence, sign_evidence
from pea.source import SyntheticBatch, SyntheticSource

DEMO_KEY = b"local-demo-key-do-not-use-in-production"


def main() -> None:
    source = SyntheticSource(seed=20261231)
    consumer = MockQuantumWorkflowConsumer()

    print("=== Photonic Entropy Assurance: synthetic software MVP ===")
    print("NOTICE: synthetic test bytes only; no photonic source or entropy certification.")

    batch = source.acquire(job_id="qjob-001", size=2048)
    health = assess_batch(batch.payload)
    evidence = build_evidence(batch, health, counter=1)
    signature = sign_evidence(evidence, DEMO_KEY)

    # [1] Fresh controller: a valid batch is accepted and reaches the mock consumer.
    controller = ReleaseController(DEMO_KEY)
    decision = controller.authorize(
        batch, health, evidence, signature, expected_job_id="qjob-001"
    )
    print(f"\n[1] Valid batch: {decision}")
    if decision["accepted"]:
        print(f"[1] Consumer: {consumer.submit(batch.payload, batch.job_id)}")

    # [2] Fresh controller: payload modified after evidence was signed.
    tampered = replace(batch, payload=batch.payload[:-1] + bytes([batch.payload[-1] ^ 1]))
    tamper_decision = ReleaseController(DEMO_KEY).authorize(
        tampered, health, evidence, signature, expected_job_id="qjob-001"
    )
    print(f"\n[2] Modified batch: {tamper_decision}")

    # [3] Same controller as [1]: replay of the already-consumed batch.
    replay_decision = controller.authorize(
        batch, health, evidence, signature, expected_job_id="qjob-001"
    )
    print(f"\n[3] Replayed batch: {replay_decision}")

    # [4] Fresh controller: valid batch submitted for the wrong job.
    other_job_decision = ReleaseController(DEMO_KEY).authorize(
        batch, health, evidence, signature, expected_job_id="qjob-999"
    )
    print(f"\n[4] Wrong job: {other_job_decision}")

    # [5] Fresh controller: failing health report, honestly signed and denied.
    unhealthy = SyntheticBatch(batch_id="syn-batch-000002", job_id="qjob-002", payload=bytes(512))
    unhealthy_health = assess_batch(unhealthy.payload)
    unhealthy_evidence = build_evidence(unhealthy, unhealthy_health, counter=1)
    unhealthy_signature = sign_evidence(unhealthy_evidence, DEMO_KEY)
    unhealthy_decision = ReleaseController(DEMO_KEY).authorize(
        unhealthy, unhealthy_health, unhealthy_evidence, unhealthy_signature, expected_job_id="qjob-002"
    )
    print(f"\n[5] Failed health check: {unhealthy_decision}")


if __name__ == "__main__":
    main()
