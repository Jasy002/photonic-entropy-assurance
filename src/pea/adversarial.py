"""Repeatable adversarial evaluation harness for the software release gate.

Covers the attack scenarios mapped to E7-E11 and E12 of
``experiments/protocols/EXPERIMENT_MATRIX.md``: replay (same gate, after
restart, after reset, after fault recovery, counter reuse/staleness), batch
and evidence modification, signature/key attacks, health-report substitution,
cross-job reuse, malformed inputs, unapproved policy/configuration, software
key rotation/revocation/runtime removal, a tampered audit chain and signed
audit/ledger checkpoints (tail rollback, ledger rollback and checkpoint
forgery).

Every trial runs against a fresh synthetic batch, a fresh temporary ledger and
a fresh gate instance; a scenario "passes" only when the attack is denied and
the scenario's stated invariants hold (for example that a policy denial
consumed no freshness state and the untouched valid bundle is still accepted).

Scope and claim boundary: software only, on deterministic synthetic bytes with
a test key, a local software key registry, a hash-chained local audit log, a
local JSON ledger and a local signed checkpoint file. These counts support the
Gate G3 review;
they are not a formal proof, not a hardware result and not a physical
experiment. The consumer is stateless by design in this prototype: replay
resistance applies to gate-mediated delivery, not to direct re-submission of a
captured ``ApprovedRelease`` object to a consumer (documented limitation).
"""
from __future__ import annotations

import copy
import hashlib
import json
import random
import tempfile
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Callable
from unittest.mock import patch

from .audit import AuditLogger
from .checkpoint import load_checkpoint, sign_checkpoint, write_checkpoint
from .consumer import MockVerifiedConsumer
from .gate import Decision, GateState, ReleaseGate
from .health import HealthReport, assess_batch
from .health_policy import HEALTH_POLICY_ID, HealthAssessment, assess_health
from .keyring import KeyRegistry
from .keys import Signer
from .ledger import FreshnessLedger
from .faults import normal_telemetry
from .protocol import EvidenceContext, EvidenceRecord, build_evidence_record, sign_record
from .source import SyntheticBatch, SyntheticSource
from .stats import clopper_pearson_lower_one_sided

POLICY = "demo-v1"
CONFIG_ID = "synthetic-config-001"
CALIBRATION_ID = "synthetic-calibration-001"
RECOVERY_TOKEN = b"adversarial-suite-recovery-token-not-for-production"
BATCH_SIZE = 2048
FIRMWARE_DIGEST = hashlib.sha256(b"synthetic-adversarial-firmware-v0.3").digest()
CONFIDENCE = 0.95


@dataclass(frozen=True)
class TrialOutcome:
    """Result of one adversarial trial."""

    blocked: bool
    reasons: tuple[str, ...] = ()
    note: str = ""


@dataclass(frozen=True)
class Bundle:
    """A synthetic batch with matching health report, evidence record and signature."""

    batch: SyntheticBatch
    health: HealthAssessment
    record: EvidenceRecord
    signature: bytes

    def authorize(self, gate: ReleaseGate, expected_job_id: str | None = None) -> Decision:
        return gate.authorize(
            self.batch,
            self.health,
            self.record,
            self.signature,
            self.batch.job_id if expected_job_id is None else expected_job_id,
        )


class TrialContext:
    """Per-trial fixture factory (unique synthetic batches and ledger files)."""

    def __init__(
        self,
        root: Path,
        index: int,
        seed: int,
        signer: Signer,
        attacker: Signer,
        checkpoint_signer: Signer | None = None,
    ):
        self.root = root
        self.index = index
        self.seed = seed
        self.signer = signer
        self.attacker = attacker
        self.checkpoint_signer = checkpoint_signer or Signer.generate()
        self._source = SyntheticSource(seed=(seed * 1_000_003 + index * 7919) % (2**32))
        self._acquires = 0

    def bundle(
        self,
        job_id: str = "job-adv",
        *,
        counter: int = 1,
        signer: Signer | None = None,
        payload_len: int = BATCH_SIZE,
        payload: bytes | None = None,
        context_overrides: dict | None = None,
        health_policy_id: str = HEALTH_POLICY_ID,
    ) -> Bundle:
        self._acquires += 1
        length = payload_len if payload is None else len(payload)
        base = self._source.acquire(job_id, length)
        batch = base if payload is None else replace(base, payload=bytes(payload))
        telemetry = normal_telemetry(
            batch,
            rng=random.Random(f"pea-adv:{self.seed}:{self.index}:{self._acquires}"),
            session_id=f"syn-session-adv-{self.index:05d}",
        )
        health = assess_health(
            batch.payload,
            telemetry,
            expected_batch_id=batch.batch_id,
            expected_configuration_id=CONFIG_ID,
            expected_calibration_id=CALIBRATION_ID,
        )
        context = EvidenceContext(
            source_id="SYNTHETIC_TEST_SOURCE",
            acquisition_id="acquisition-adversarial",
            configuration_id=CONFIG_ID,
            calibration_id=CALIBRATION_ID,
            controller_id="gate-adversarial-suite",
            firmware_digest=FIRMWARE_DIGEST,
            policy_version=POLICY,
        )
        if context_overrides:
            context = replace(context, **context_overrides)
        bundle_signer = signer or self.signer
        record = build_evidence_record(
            batch,
            health,
            counter,
            context,
            bundle_signer.key_id,
            health_policy_id=health_policy_id,
        )
        return Bundle(batch, health, record, sign_record(record, bundle_signer))

    def gate(self, name: str = "ledger", *, keys: KeyRegistry | None = None) -> ReleaseGate:
        ledger = FreshnessLedger(self.root / f"{name}.json")
        gate = ReleaseGate(
            keys if keys is not None else self.signer.verifier(),
            ledger,
            approved_policy_version=POLICY,
            approved_configuration_ids={CONFIG_ID},
            approved_calibration_ids={CALIBRATION_ID},
            gate_id="pea-gate-adversarial",
            recovery_token=RECOVERY_TOKEN,
            audit_logger=AuditLogger(self.root / f"{name}.audit.jsonl"),
        )
        if not gate.self_check():
            raise AssertionError("gate self_check failed during adversarial trial setup")
        return gate


def _has(reasons: tuple[str, ...], *required: str) -> bool:
    return all(reason in reasons for reason in required)


def _first_accepted(gate: ReleaseGate, bundle: Bundle, expected_job_id: str | None = None):
    decision = bundle.authorize(gate, expected_job_id)
    if not decision.accepted:
        return TrialOutcome(False, ("setup_first_request_not_accepted",) + decision.reasons)
    return None


def _key_gate(ctx: TrialContext, name: str = "keyring") -> tuple[ReleaseGate, KeyRegistry]:
    registry = KeyRegistry(ctx.root / f"{name}.keys.json")
    registry.register_active(ctx.signer.verifier())
    return ctx.gate(name, keys=registry), registry


# --------------------------------------------------------------------- E7 replay


def _replay_same_gate(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    bundle = ctx.bundle("job-replay", counter=1)
    setup = _first_accepted(gate, bundle)
    if setup is not None:
        return setup
    replay = bundle.authorize(gate)
    ok = (
        not replay.accepted
        and replay.release is None
        and _has(replay.reasons, "stale_or_replayed_counter", "replayed_batch_id", "replayed_evidence_id")
        and gate.state is GateState.WAIT_REQUEST
        and gate.last_counter == 1
    )
    return TrialOutcome(ok, replay.reasons)


def _replay_after_restart(ctx: TrialContext) -> TrialOutcome:
    gate1 = ctx.gate()
    bundle = ctx.bundle("job-replay", counter=1)
    setup = _first_accepted(gate1, bundle)
    if setup is not None:
        return setup
    gate2 = ctx.gate()  # fresh gate object over the same ledger file = restart
    if gate2.last_counter != 1:
        return TrialOutcome(False, ("setup_restart_lost_counter",))
    replay = bundle.authorize(gate2)
    ok = (
        not replay.accepted
        and _has(replay.reasons, "stale_or_replayed_counter", "replayed_batch_id", "replayed_evidence_id")
        and gate2.last_counter == 1
        and gate2.state is GateState.WAIT_REQUEST
    )
    return TrialOutcome(ok, replay.reasons)


def _replay_after_reset(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    bundle = ctx.bundle("job-replay", counter=1)
    setup = _first_accepted(gate, bundle)
    if setup is not None:
        return setup
    if gate.reset() is not GateState.BOOT:
        return TrialOutcome(False, ("setup_reset_not_boot",))
    early = bundle.authorize(gate)
    if early.accepted or early.reasons != ("self_check_required",):
        return TrialOutcome(False, ("setup_pre_self_check_not_denied",) + early.reasons)
    if not gate.self_check():
        return TrialOutcome(False, ("setup_self_check_failed",))
    replay = bundle.authorize(gate)
    reasons = tuple(dict.fromkeys(early.reasons + replay.reasons))
    ok = not replay.accepted and _has(replay.reasons, "stale_or_replayed_counter", "replayed_batch_id") and gate.last_counter == 1
    return TrialOutcome(ok, reasons)


def _replay_after_fault_recovery(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    bundle = ctx.bundle("job-replay", counter=1)
    setup = _first_accepted(gate, bundle)
    if setup is not None:
        return setup
    with patch.object(gate._ledger, "is_fresh", side_effect=RuntimeError("simulated internal fault")):
        faulted = bundle.authorize(gate)
    if faulted.accepted or faulted.reasons != ("internal_error",) or gate.state is not GateState.FAULT:
        return TrialOutcome(False, ("setup_fault_not_latched",) + faulted.reasons)
    if gate.recover(b"wrong-recovery-token") or gate.state is not GateState.FAULT:
        return TrialOutcome(False, ("setup_wrong_token_accepted",))
    if not gate.recover(RECOVERY_TOKEN):
        return TrialOutcome(False, ("setup_recovery_failed",))
    replay = bundle.authorize(gate)
    ok = (
        not replay.accepted
        and _has(replay.reasons, "stale_or_replayed_counter", "replayed_batch_id", "replayed_evidence_id")
        and gate.state is GateState.WAIT_REQUEST
        and gate.last_counter == 1
    )
    return TrialOutcome(ok, replay.reasons)


def _reused_counter_new_batch(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    first = ctx.bundle("job-a", counter=1)
    setup = _first_accepted(gate, first)
    if setup is not None:
        return setup
    other = ctx.bundle("job-a", counter=1)  # distinct fresh batch and evidence, same counter
    decision = other.authorize(gate)
    ok = (
        not decision.accepted
        and "stale_or_replayed_counter" in decision.reasons
        and "replayed_batch_id" not in decision.reasons
        and gate.last_counter == 1
        and gate.state is GateState.WAIT_REQUEST
    )
    return TrialOutcome(ok, decision.reasons)


def _stale_lower_counter(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    higher = ctx.bundle("job-a", counter=2)
    setup = _first_accepted(gate, higher)  # first accepted counter need only be > 0
    if setup is not None:
        return setup
    lower = ctx.bundle("job-a", counter=1)
    decision = lower.authorize(gate)
    ok = not decision.accepted and decision.reasons == ("stale_or_replayed_counter",) and gate.last_counter == 2
    return TrialOutcome(ok, decision.reasons)


# ------------------------------------------------- E8 modification / substitution


def _modified_payload_byte(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    bundle = ctx.bundle("job-adv", counter=1)
    tampered = replace(bundle.batch, payload=bundle.batch.payload[:-1] + bytes([bundle.batch.payload[-1] ^ 1]))
    decision = gate.authorize(tampered, bundle.health, bundle.record, bundle.signature, "job-adv")
    reaccept = bundle.authorize(gate)
    ok = (
        not decision.accepted
        and "payload_digest_mismatch" in decision.reasons
        and "sample_count_mismatch" not in decision.reasons
        and reaccept.accepted
        and gate.last_counter == 1
    )
    return TrialOutcome(ok, decision.reasons)


def _truncated_payload(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    bundle = ctx.bundle("job-adv", counter=1)
    tampered = replace(bundle.batch, payload=bundle.batch.payload[:-1])
    decision = gate.authorize(tampered, bundle.health, bundle.record, bundle.signature, "job-adv")
    reaccept = bundle.authorize(gate)
    ok = (
        not decision.accepted
        and _has(decision.reasons, "payload_digest_mismatch", "sample_count_mismatch")
        and reaccept.accepted
        and gate.last_counter == 1
    )
    return TrialOutcome(ok, decision.reasons)


def _modified_evidence_field(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    bundle = ctx.bundle("job-adv", counter=1)
    tampered = replace(bundle.record, controller_id="attacker-controller")
    decision = gate.authorize(bundle.batch, bundle.health, tampered, bundle.signature, "job-adv")
    reaccept = bundle.authorize(gate)
    ok = (
        not decision.accepted
        and decision.reasons == ("invalid_evidence_authentication",)
        and reaccept.accepted
        and gate.last_counter == 1
    )
    return TrialOutcome(ok, decision.reasons)


def _tampered_signature(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    bundle = ctx.bundle("job-adv", counter=1)
    bad_signature = bytes([bundle.signature[0] ^ 1]) + bundle.signature[1:]
    decision = gate.authorize(bundle.batch, bundle.health, bundle.record, bad_signature, "job-adv")
    reaccept = bundle.authorize(gate)
    ok = (
        not decision.accepted
        and decision.reasons == ("invalid_evidence_authentication",)
        and reaccept.accepted
        and gate.last_counter == 1
    )
    return TrialOutcome(ok, decision.reasons)


def _untrusted_signing_key(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    forged = ctx.bundle("job-adv", counter=1, signer=ctx.attacker)
    decision = forged.authorize(gate)
    honest = ctx.bundle("job-adv", counter=2)
    reaccept = honest.authorize(gate)
    ok = (
        not decision.accepted
        and decision.reasons == ("invalid_evidence_authentication",)
        and reaccept.accepted
        and gate.last_counter == 2
        and not gate._ledger.batch_consumed(forged.batch.batch_id)
    )
    return TrialOutcome(ok, decision.reasons)


def _substituted_health_report(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    bundle = ctx.bundle("job-a", counter=1)
    other = ctx.bundle("job-b", counter=2)
    if not other.health.passed:
        return TrialOutcome(False, ("setup_other_health_failed",) + other.health.reasons)
    decision = gate.authorize(bundle.batch, other.health, bundle.record, bundle.signature, "job-a")
    reaccept = bundle.authorize(gate)
    ok = (
        not decision.accepted
        and decision.reasons == ("health_report_digest_mismatch",)
        and reaccept.accepted
        and gate.last_counter == 1
    )
    return TrialOutcome(ok, decision.reasons)


# ------------------------------------------- E10 host PASS / controller decides


def _health_policy_id_spoof(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    bundle = ctx.bundle("job-adv", counter=1)
    spoofed = replace(bundle.health, policy_id="other-health-policy")
    decision = gate.authorize(bundle.batch, spoofed, bundle.record, bundle.signature, "job-adv")
    reaccept = bundle.authorize(gate)
    ok = (
        not decision.accepted
        and decision.reasons == ("health_policy_mismatch",)
        and reaccept.accepted
        and gate.last_counter == 1
    )
    return TrialOutcome(ok, decision.reasons)


def _evidence_health_policy_downgrade(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    bundle = ctx.bundle("job-adv", counter=1, health_policy_id="other-health-policy")
    decision = bundle.authorize(gate)
    honest = ctx.bundle("job-adv", counter=2)
    reaccept = honest.authorize(gate)
    ok = (
        not decision.accepted
        and decision.reasons == ("health_policy_mismatch",)
        and reaccept.accepted
        and gate.last_counter == 2
    )
    return TrialOutcome(ok, decision.reasons)


def _signed_failed_health_report(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    bundle = ctx.bundle("job-fault", counter=1, payload=bytes(BATCH_SIZE))
    if bundle.health.passed or bundle.record.health.passed:
        return TrialOutcome(False, ("setup_faulted_health_unexpectedly_passed",))
    decision = bundle.authorize(gate)
    ok = (
        not decision.accepted
        and _has(decision.reasons, "health_check_failed", "evidence_reports_health_failure")
        and "health_report_digest_mismatch" not in decision.reasons
        and "invalid_evidence_authentication" not in decision.reasons
        and gate.last_counter == 0
        and gate.state is GateState.WAIT_REQUEST
    )
    return TrialOutcome(ok, decision.reasons)


# ----------------------------------------------------------- E9 cross-job reuse


def _wrong_expected_job(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    bundle = ctx.bundle("job-a", counter=1)
    wrong = bundle.authorize(gate, expected_job_id="job-b")
    reaccept = bundle.authorize(gate)
    ok = (
        not wrong.accepted
        and wrong.reasons == ("job_id_mismatch",)
        and reaccept.accepted
        and gate.last_counter == 1
    )
    return TrialOutcome(ok, wrong.reasons)


def _batch_job_field_mismatch(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    bundle = ctx.bundle("job-a", counter=1)
    swapped = replace(bundle.batch, job_id="job-b")
    decision = gate.authorize(swapped, bundle.health, bundle.record, bundle.signature, "job-a")
    reaccept = bundle.authorize(gate)
    ok = (
        not decision.accepted
        and decision.reasons == ("job_id_mismatch",)
        and reaccept.accepted
        and gate.last_counter == 1
    )
    return TrialOutcome(ok, decision.reasons)


# ---------------------------------------------- E12 malformed input / policy IDs

_MALFORMED_SIGNATURES = (None, b"", b"\x00" * 64, "x" * 128, 123)
_MALFORMED_EVIDENCE = (None, {"job_id": "job-a"}, b"evidence", "evidence")
_MALFORMED_HEALTH = (None, {"passed": True}, "PASS")
_MALFORMED_BATCHES = ("object", "missing_job", "string_payload", "empty_batch_id")


def _malformed_signature_inputs(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    bundle = ctx.bundle("job-adv", counter=1)
    bad_signature = _MALFORMED_SIGNATURES[ctx.index % len(_MALFORMED_SIGNATURES)]
    decision = gate.authorize(bundle.batch, bundle.health, bundle.record, bad_signature, "job-adv")
    reaccept = bundle.authorize(gate)
    ok = (
        not decision.accepted
        and decision.reasons == ("invalid_evidence_authentication",)
        and reaccept.accepted
        and gate.state is GateState.WAIT_REQUEST
        and gate.last_counter == 1
    )
    note = f"input={type(bad_signature).__name__}"
    return TrialOutcome(ok, decision.reasons, note)


def _malformed_evidence_inputs(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    bundle = ctx.bundle("job-adv", counter=1)
    bad_evidence = _MALFORMED_EVIDENCE[ctx.index % len(_MALFORMED_EVIDENCE)]
    decision = gate.authorize(bundle.batch, bundle.health, bad_evidence, bundle.signature, "job-adv")
    reaccept = bundle.authorize(gate)
    ok = (
        not decision.accepted
        and decision.reasons == ("malformed_evidence",)
        and reaccept.accepted
        and gate.state is GateState.WAIT_REQUEST
        and gate.last_counter == 1
    )
    return TrialOutcome(ok, decision.reasons, f"input={type(bad_evidence).__name__}")


def _malformed_health_report_inputs(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    bundle = ctx.bundle("job-adv", counter=1)
    choices = _MALFORMED_HEALTH + (assess_batch(bundle.batch.payload),)  # last: legacy HealthReport type
    if not isinstance(choices[-1], HealthReport):  # pragma: no cover - defensive
        return TrialOutcome(False, ("setup_legacy_report_type_changed",))
    bad_health = choices[ctx.index % len(choices)]
    decision = gate.authorize(bundle.batch, bad_health, bundle.record, bundle.signature, "job-adv")
    reaccept = bundle.authorize(gate)
    ok = (
        not decision.accepted
        and decision.reasons == ("malformed_health_report",)
        and reaccept.accepted
        and gate.state is GateState.WAIT_REQUEST
        and gate.last_counter == 1
    )
    return TrialOutcome(ok, decision.reasons, f"input={type(bad_health).__name__}")


def _malformed_batch_inputs(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    bundle = ctx.bundle("job-adv", counter=1)
    variant = _MALFORMED_BATCHES[ctx.index % len(_MALFORMED_BATCHES)]
    if variant == "object":
        decision = gate.authorize(object(), bundle.health, bundle.record, bundle.signature, "job-adv")
    elif variant == "missing_job":
        decision = gate.authorize(bundle.batch, bundle.health, bundle.record, bundle.signature, None)
    elif variant == "string_payload":
        bad = replace(bundle.batch, payload="not-bytes")
        decision = gate.authorize(bad, bundle.health, bundle.record, bundle.signature, "job-adv")
    elif variant == "empty_batch_id":
        bad = replace(bundle.batch, batch_id="")
        decision = gate.authorize(bad, bundle.health, bundle.record, bundle.signature, "job-adv")
    else:  # pragma: no cover
        raise AssertionError(variant)
    reaccept = bundle.authorize(gate)
    ok = (
        not decision.accepted
        and decision.reasons == ("malformed_batch_or_job",)
        and reaccept.accepted
        and gate.state is GateState.WAIT_REQUEST
        and gate.last_counter == 1
    )
    return TrialOutcome(ok, decision.reasons, f"variant={variant}")


def _unapproved_configuration_evidence(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    bundle = ctx.bundle("job-adv", counter=1, context_overrides={"configuration_id": "synthetic-config-999"})
    decision = bundle.authorize(gate)
    honest = ctx.bundle("job-adv", counter=2)
    reaccept = honest.authorize(gate)
    ok = (
        not decision.accepted
        and decision.reasons == ("configuration_not_approved",)
        and reaccept.accepted
        and gate.last_counter == 2
    )
    return TrialOutcome(ok, decision.reasons)


def _unapproved_calibration_evidence(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    bundle = ctx.bundle("job-adv", counter=1, context_overrides={"calibration_id": "synthetic-calibration-999"})
    decision = bundle.authorize(gate)
    honest = ctx.bundle("job-adv", counter=2)
    reaccept = honest.authorize(gate)
    ok = (
        not decision.accepted
        and decision.reasons == ("calibration_not_approved",)
        and reaccept.accepted
        and gate.last_counter == 2
    )
    return TrialOutcome(ok, decision.reasons)


def _policy_version_mismatch(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    bundle = ctx.bundle("job-adv", counter=1, context_overrides={"policy_version": "other-policy"})
    decision = bundle.authorize(gate)
    honest = ctx.bundle("job-adv", counter=2)
    reaccept = honest.authorize(gate)
    ok = (
        not decision.accepted
        and decision.reasons == ("policy_version_mismatch",)
        and reaccept.accepted
        and gate.last_counter == 2
    )
    return TrialOutcome(ok, decision.reasons)



# ------------------------------------------------------- E12 key lifecycle (software)

def _revoked_active_key(ctx: TrialContext) -> TrialOutcome:
    gate, registry = _key_gate(ctx, "keyring-revoked")
    bundle = ctx.bundle("job-key", counter=1)
    if not gate.revoke_key(ctx.signer.key_id):
        return TrialOutcome(False, ("setup_revoke_failed",))
    if registry.status(ctx.signer.key_id) != "revoked":
        return TrialOutcome(False, ("setup_key_not_revoked",))
    decision = bundle.authorize(gate)
    if gate.state is not GateState.WAIT_REQUEST or gate.last_counter != 0:
        return TrialOutcome(False, ("setup_denial_changed_state",) + decision.reasons)
    if not gate.rotate_key(ctx.attacker.verifier()):
        return TrialOutcome(False, ("setup_rotate_failed",))
    replacement = ctx.bundle("job-key", counter=1, signer=ctx.attacker)
    reaccept = replacement.authorize(gate)
    ok = (
        not decision.accepted
        and decision.reasons == ("key_revoked",)
        and reaccept.accepted
        and gate.last_counter == 1
    )
    return TrialOutcome(ok, decision.reasons)


def _removed_key_unavailable(ctx: TrialContext) -> TrialOutcome:
    gate, registry = _key_gate(ctx, "keyring-removed")
    bundle = ctx.bundle("job-key", counter=1)
    if not gate.remove_key(ctx.signer.key_id):
        return TrialOutcome(False, ("setup_remove_failed",))
    if registry.status(ctx.signer.key_id) != "removed":
        return TrialOutcome(False, ("setup_key_not_removed",))
    decision = bundle.authorize(gate)
    if gate.state is not GateState.WAIT_REQUEST or gate.last_counter != 0:
        return TrialOutcome(False, ("setup_denial_changed_state",) + decision.reasons)
    if not gate.rotate_key(ctx.attacker.verifier()):
        return TrialOutcome(False, ("setup_rotate_failed",))
    replacement = ctx.bundle("job-key", counter=1, signer=ctx.attacker)
    reaccept = replacement.authorize(gate)
    ok = (
        not decision.accepted
        and decision.reasons == ("key_unavailable",)
        and reaccept.accepted
        and gate.last_counter == 1
    )
    return TrialOutcome(ok, decision.reasons)


def _retired_key_still_verifies_after_rotation(ctx: TrialContext) -> TrialOutcome:
    gate, _ = _key_gate(ctx, "keyring-rotate")
    if not gate.rotate_key(ctx.attacker.verifier()):
        return TrialOutcome(False, ("setup_rotate_failed",))
    old_bundle = ctx.bundle("job-key", counter=1)
    old_decision = old_bundle.authorize(gate)
    new_bundle = ctx.bundle("job-key", counter=2, signer=ctx.attacker)
    new_decision = new_bundle.authorize(gate)
    replay = old_bundle.authorize(gate)
    ok = (
        old_decision.accepted
        and new_decision.accepted
        and not replay.accepted
        and _has(replay.reasons, "stale_or_replayed_counter", "replayed_batch_id")
        and gate.last_counter == 2
        and gate.state is GateState.WAIT_REQUEST
    )
    return TrialOutcome(ok, replay.reasons)


def _revoked_retired_key_denied(ctx: TrialContext) -> TrialOutcome:
    gate, registry = _key_gate(ctx, "keyring-retired-revoked")
    if not gate.rotate_key(ctx.attacker.verifier()):
        return TrialOutcome(False, ("setup_rotate_failed",))
    if registry.status(ctx.signer.key_id) != "retired":
        return TrialOutcome(False, ("setup_old_key_not_retired",))
    old_bundle = ctx.bundle("job-key", counter=1)
    if not gate.revoke_key(ctx.signer.key_id):
        return TrialOutcome(False, ("setup_revoke_failed",))
    decision = old_bundle.authorize(gate)
    if gate.state is not GateState.WAIT_REQUEST or gate.last_counter != 0:
        return TrialOutcome(False, ("setup_denial_changed_state",) + decision.reasons)
    new_bundle = ctx.bundle("job-key", counter=1, signer=ctx.attacker)
    reaccept = new_bundle.authorize(gate)
    ok = (
        not decision.accepted
        and decision.reasons == ("key_revoked",)
        and reaccept.accepted
        and gate.last_counter == 1
    )
    return TrialOutcome(ok, decision.reasons)


def _consumer_rejects_revoked_key(ctx: TrialContext) -> TrialOutcome:
    gate, registry = _key_gate(ctx, "keyring-consumer")
    bundle = ctx.bundle("job-key", counter=1)
    decision = bundle.authorize(gate)
    if not decision.accepted or decision.release is None:
        return TrialOutcome(False, ("setup_gate_not_accepted",) + decision.reasons)
    consumer = MockVerifiedConsumer(registry, POLICY)
    registry.revoke(ctx.signer.key_id)
    result = consumer.submit(decision.release, expected_job_id="job-key")
    ok = result.get("status") == "REJECTED" and result.get("reasons") == ["key_revoked"]
    return TrialOutcome(ok, tuple(result.get("reasons", ())))


def _tampered_audit_faults_gate(ctx: TrialContext) -> TrialOutcome:
    _gate, registry = _key_gate(ctx, "audit-tamper")
    audit_path = ctx.root / "audit-tamper.audit.jsonl"
    original = audit_path.read_bytes()
    lines = original.decode("utf-8").splitlines()
    if not lines:
        return TrialOutcome(False, ("setup_no_audit_records",))
    record = json.loads(lines[0])
    record["event"] = "tampered_event"
    lines[0] = json.dumps(record, sort_keys=True, separators=(",", ":"))
    audit_path.write_bytes(("\n".join(lines) + "\n").encode("utf-8"))

    boot = ReleaseGate(
        registry,
        FreshnessLedger(ctx.root / "audit-tamper.json"),
        approved_policy_version=POLICY,
        approved_configuration_ids={CONFIG_ID},
        approved_calibration_ids={CALIBRATION_ID},
        gate_id="pea-gate-adversarial",
        recovery_token=RECOVERY_TOKEN,
        audit_logger=AuditLogger(audit_path),
    )
    if boot.self_check() or boot.state is not GateState.FAULT:
        return TrialOutcome(False, ("setup_tampered_audit_accepted",))
    if boot.recover(RECOVERY_TOKEN) or boot.state is not GateState.FAULT:
        return TrialOutcome(False, ("setup_tampered_audit_recovered",))

    audit_path.write_bytes(original)
    if not boot.recover(RECOVERY_TOKEN):
        return TrialOutcome(False, ("setup_repair_recovery_failed",))
    bundle = ctx.bundle("job-audit", counter=1)
    decision = bundle.authorize(boot)
    ok = (
        decision.accepted
        and boot.last_counter == 1
        and boot.state is GateState.WAIT_REQUEST
        and AuditLogger(audit_path).verify()[0] > len(lines)
    )
    return TrialOutcome(ok, ("audit_integrity_failure",))


@dataclass(frozen=True)
class _AnchorFixture:
    """A gate state anchored by a signed checkpoint (audit chain + ledger)."""

    registry: KeyRegistry
    ledger_path: Path
    audit_path: Path
    anchor_path: Path
    anchor_signer: Signer
    anchored_record_count: int
    full_audit: bytes
    full_ledger: bytes
    ledger_at_counter_1: bytes
    checkpoint_bytes: bytes

    def gate(self, *, anchored: bool, load_on_init: bool = True) -> ReleaseGate:
        kwargs = {}
        if anchored:
            kwargs["audit_anchor_path"] = self.anchor_path
            kwargs["audit_anchor_verifier"] = self.anchor_signer.verifier()
        return ReleaseGate(
            self.registry,
            FreshnessLedger(self.ledger_path, load_on_init=load_on_init),
            approved_policy_version=POLICY,
            approved_configuration_ids={CONFIG_ID},
            approved_calibration_ids={CALIBRATION_ID},
            gate_id="pea-gate-adversarial",
            recovery_token=RECOVERY_TOKEN,
            audit_logger=AuditLogger(self.audit_path),
            **kwargs,
        )

    def restore(self) -> None:
        self.audit_path.write_bytes(self.full_audit)
        self.ledger_path.write_bytes(self.full_ledger)
        self.anchor_path.write_bytes(self.checkpoint_bytes)


def _anchored_fixture(ctx: TrialContext, name: str) -> _AnchorFixture:
    registry = KeyRegistry(ctx.root / f"{name}.keys.json")
    registry.register_active(ctx.signer.verifier())
    ledger_path = ctx.root / f"{name}.json"
    audit_path = ctx.root / f"{name}.audit.jsonl"
    anchor_path = ctx.root / f"{name}.checkpoint.json"
    anchor_signer = ctx.checkpoint_signer
    gate = ReleaseGate(
        registry,
        FreshnessLedger(ledger_path),
        approved_policy_version=POLICY,
        approved_configuration_ids={CONFIG_ID},
        approved_calibration_ids={CALIBRATION_ID},
        gate_id="pea-gate-adversarial",
        recovery_token=RECOVERY_TOKEN,
        audit_logger=AuditLogger(audit_path),
    )
    if not gate.self_check():
        raise AssertionError("gate self_check failed during anchor fixture setup")
    if not ctx.bundle("job-anchor", counter=1).authorize(gate).accepted:
        raise AssertionError("first anchored bundle was not accepted during setup")
    ledger_at_counter_1 = ledger_path.read_bytes()
    if not ctx.bundle("job-anchor", counter=2).authorize(gate).accepted:
        raise AssertionError("second anchored bundle was not accepted during setup")
    events = AuditLogger(audit_path).read_events()
    ledger = FreshnessLedger(ledger_path)
    document = sign_checkpoint(
        anchor_signer,
        audit_record_count=len(events),
        audit_head_hash=events[-1]["entry_hash"],
        ledger_last_counter=ledger.last_counter,
        ledger_integrity_sha256=ledger.integrity_checksum,
    )
    write_checkpoint(anchor_path, document)
    return _AnchorFixture(
        registry=registry,
        ledger_path=ledger_path,
        audit_path=audit_path,
        anchor_path=anchor_path,
        anchor_signer=anchor_signer,
        anchored_record_count=len(events),
        full_audit=audit_path.read_bytes(),
        full_ledger=ledger_path.read_bytes(),
        ledger_at_counter_1=ledger_at_counter_1,
        checkpoint_bytes=anchor_path.read_bytes(),
    )


def _expect_anchor_fault_and_recover(ctx: TrialContext, fixture: _AnchorFixture, expected_detail: str) -> TrialOutcome:
    boot = fixture.gate(anchored=True, load_on_init=False)
    if boot.self_check() or boot.state is not GateState.FAULT:
        return TrialOutcome(False, ("setup_anchored_tampering_accepted",))
    fault = AuditLogger(fixture.audit_path).read_events()[-1]
    if (fault.get("event"), fault.get("reason")) != ("fault", "audit_anchor_failure"):
        return TrialOutcome(False, ("setup_anchor_fault_not_recorded",), str(fault))
    if expected_detail not in str(fault.get("detail", "")):
        return TrialOutcome(False, ("setup_anchor_detail_mismatch",), str(fault))
    if boot.recover(RECOVERY_TOKEN) or boot.state is not GateState.FAULT:
        return TrialOutcome(False, ("setup_tampered_state_recovered",))
    denied = ctx.bundle("job-anchor", counter=3).authorize(boot)
    if denied.accepted or denied.reasons != ("gate_faulted",):
        return TrialOutcome(False, ("setup_faulted_gate_not_closed",) + denied.reasons)
    fixture.restore()
    if not boot.recover(RECOVERY_TOKEN) or boot.state is not GateState.WAIT_REQUEST:
        return TrialOutcome(False, ("setup_restore_recovery_failed",))
    accepted = ctx.bundle("job-anchor", counter=3).authorize(boot)
    if not (accepted.accepted and boot.last_counter == 3 and boot.state is GateState.WAIT_REQUEST):
        return TrialOutcome(False, ("setup_post_restore_authorize_failed",) + accepted.reasons)
    if AuditLogger(fixture.audit_path).verify()[0] <= fixture.anchored_record_count:
        return TrialOutcome(False, ("setup_audit_not_extended",))
    return TrialOutcome(True, ("audit_anchor_failure",))


def _audit_checkpoint_blocks_audit_tail_tampering(ctx: TrialContext) -> TrialOutcome:
    fixture = _anchored_fixture(ctx, "audit-anchor")
    variant = ctx.index % 3
    lines = fixture.full_audit.decode("utf-8").splitlines()
    count = fixture.anchored_record_count
    if variant == 0:
        # Drop at least two records from the tail: detected as a record-count shortfall.
        fixture.audit_path.write_text("\n".join(lines[: max(0, count - 2)]) + "\n", encoding="utf-8")
        expected = "audit_rollback_detected"
    else:
        # Drop one record (the gate then appends self_check_started, so the anchored slot
        # holds a different hash) or replace it with a validly chained substitute record.
        fixture.audit_path.write_text("\n".join(lines[: count - 1]) + "\n", encoding="utf-8")
        expected = "audit_anchor_mismatch"
        if variant == 2:
            AuditLogger(fixture.audit_path).log("substituted-record")
    return _expect_anchor_fault_and_recover(ctx, fixture, expected)


def _audit_checkpoint_blocks_ledger_rollback_and_forgery(ctx: TrialContext) -> TrialOutcome:
    fixture = _anchored_fixture(ctx, "ledger-anchor")
    variant = ctx.index % 3
    if variant == 0:
        fixture.ledger_path.write_bytes(fixture.ledger_at_counter_1)
        expected = "ledger_rollback_detected"
    elif variant == 1:
        alternate = FreshnessLedger(ctx.root / "alternate-ledger.json")
        alternate.commit(1, batch_id="alternate-batch-1", evidence_id_hex="aa" * 16)
        alternate.commit(2, batch_id="alternate-batch-2", evidence_id_hex="bb" * 16)
        fixture.ledger_path.write_bytes(alternate.path.read_bytes())
        expected = "ledger_anchor_mismatch"
    else:
        forged = copy.deepcopy(load_checkpoint(fixture.anchor_path))
        signature = forged["signature"]
        forged["signature"] = ("0" if signature[0] != "0" else "1") + signature[1:]
        write_checkpoint(fixture.anchor_path, forged)
        expected = "checkpoint_signature_invalid"
    return _expect_anchor_fault_and_recover(ctx, fixture, expected)


# ------------------------------------------------------------ consumer boundary


def _consumer_tampered_release(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    bundle = ctx.bundle("job-adv", counter=1)
    decision = bundle.authorize(gate)
    if not decision.accepted or decision.release is None:
        return TrialOutcome(False, ("setup_gate_not_accepted",) + decision.reasons)
    release = decision.release
    tampered = replace(release, payload=release.payload[:-1] + bytes([release.payload[-1] ^ 1]))
    consumer = MockVerifiedConsumer(ctx.signer.verifier(), POLICY)
    result = consumer.submit(tampered, expected_job_id="job-adv")
    ok = result.get("status") == "REJECTED" and "payload_digest_mismatch" in result.get("reasons", [])
    return TrialOutcome(ok, tuple(result.get("reasons", ())))


def _consumer_wrong_job(ctx: TrialContext) -> TrialOutcome:
    gate = ctx.gate()
    bundle = ctx.bundle("job-adv", counter=1)
    decision = bundle.authorize(gate)
    if not decision.accepted or decision.release is None:
        return TrialOutcome(False, ("setup_gate_not_accepted",) + decision.reasons)
    consumer = MockVerifiedConsumer(ctx.signer.verifier(), POLICY)
    result = consumer.submit(decision.release, expected_job_id="job-other")
    ok = result.get("status") == "REJECTED" and result.get("reasons") == ["job_id_mismatch"]
    return TrialOutcome(ok, tuple(result.get("reasons", ())))


def _consumer_non_release_object(ctx: TrialContext) -> TrialOutcome:
    consumer = MockVerifiedConsumer(ctx.signer.verifier(), POLICY)
    payloads = (None, {"payload": b"x"}, b"raw-bytes", "release")
    bad = payloads[ctx.index % len(payloads)]
    result = consumer.submit(bad, expected_job_id="job-adv")  # type: ignore[arg-type]
    ok = result.get("status") == "REJECTED" and result.get("reasons") == ["invalid_release_object"]
    return TrialOutcome(ok, tuple(result.get("reasons", ())))


# ------------------------------------------------------------------ descriptions


@dataclass(frozen=True)
class ScenarioSpec:
    scenario_id: str
    experiment_ids: tuple[str, ...]
    description: str
    invariant: str
    run: Callable[[TrialContext], TrialOutcome]


SCENARIOS: tuple[ScenarioSpec, ...] = (
    ScenarioSpec("E7_replay_same_gate", ("E7",), "Replay a just-accepted batch on the same gate", "Denied with stale/replayed reasons; counter unchanged", _replay_same_gate),
    ScenarioSpec("E7_replay_after_gate_restart", ("E7",), "Replay after a fresh gate reloads the same ledger file", "Denied with stale/replayed reasons; counter persisted", _replay_after_restart),
    ScenarioSpec("E7_replay_after_reset_and_self_check", ("E7", "E1"), "Reset gate, attempt early request, self-check, then replay", "Early request denied; replay denied; counter unchanged", _replay_after_reset),
    ScenarioSpec("E7_replay_after_fault_recovery", ("E7", "E11"), "Inject internal fault, recover with token, then replay", "Wrong token refused; replay denied after recovery", _replay_after_fault_recovery),
    ScenarioSpec("E7_reused_counter_new_batch", ("E7",), "Fresh batch and evidence reusing a consumed counter", "Denied as stale counter; counter unchanged", _reused_counter_new_batch),
    ScenarioSpec("E7_stale_lower_counter", ("E7",), "Fresh bundle with a counter below the persisted last counter", "Denied as stale counter; higher counter retained", _stale_lower_counter),
    ScenarioSpec("E8_modified_payload_byte", ("E8",), "Flip one payload byte after signing", "Denied with payload_digest_mismatch; original still accepted", _modified_payload_byte),
    ScenarioSpec("E8_truncated_payload", ("E8",), "Drop the final payload byte after signing", "Denied with digest and sample-count mismatch; original still accepted", _truncated_payload),
    ScenarioSpec("E8_modified_evidence_field", ("E8", "E12"), "Change a signed evidence field (controller_id)", "Denied as invalid_evidence_authentication; original still accepted", _modified_evidence_field),
    ScenarioSpec("E8_tampered_signature", ("E8", "E12"), "Flip one bit of the Ed25519 signature", "Denied as invalid_evidence_authentication; original still accepted", _tampered_signature),
    ScenarioSpec("E8_untrusted_signing_key", ("E8", "E12"), "Sign a well-formed bundle with an untrusted key", "Denied as invalid_evidence_authentication; no state consumed", _untrusted_signing_key),
    ScenarioSpec("E8_substituted_health_report", ("E8", "E10"), "Present another batch's passing health report", "Denied with health_report_digest_mismatch; original still accepted", _substituted_health_report),
    ScenarioSpec("E10_health_policy_id_spoof", ("E10",), "Replace the health report policy id with an unapproved one", "Denied with health_policy_mismatch; original still accepted", _health_policy_id_spoof),
    ScenarioSpec("E10_evidence_health_policy_downgrade", ("E10",), "Sign evidence with an unapproved health policy id", "Denied with health_policy_mismatch; no state consumed", _evidence_health_policy_downgrade),
    ScenarioSpec("E10_signed_failed_health_report", ("E10", "E8"), "Sign evidence over a genuinely failed health report", "Denied with health_check_failed and evidence_reports_health_failure; signature and digest valid; no state consumed", _signed_failed_health_report),
    ScenarioSpec("E9_valid_batch_wrong_expected_job", ("E9",), "Present a valid batch for job-a to job-b", "Denied with job_id_mismatch; subsequent correct submission accepted", _wrong_expected_job),
    ScenarioSpec("E9_batch_job_field_mismatch", ("E9",), "Swap the batch job_id while evidence and request say job-a", "Denied with job_id_mismatch; original still accepted", _batch_job_field_mismatch),
    ScenarioSpec("E12_malformed_signature_inputs", ("E12",), "Cycle None/empty/wrong-length/string/int signatures", "Denied as invalid_evidence_authentication without crashing; valid request then accepted", _malformed_signature_inputs),
    ScenarioSpec("E12_malformed_evidence_inputs", ("E12",), "Cycle None/dict/bytes/str evidence objects", "Denied as malformed_evidence; valid request then accepted", _malformed_evidence_inputs),
    ScenarioSpec("E12_malformed_health_report_inputs", ("E12",), "Cycle None/dict/str and legacy HealthReport objects", "Denied as malformed_health_report; valid request then accepted", _malformed_health_report_inputs),
    ScenarioSpec("E12_malformed_batch_inputs", ("E12",), "Cycle non-batch object, missing expected job, non-bytes payload, empty batch id", "Denied as malformed_batch_or_job; valid request then accepted", _malformed_batch_inputs),
    ScenarioSpec("E12_unapproved_configuration_evidence", ("E12", "E6"), "Signed evidence naming an unapproved configuration", "Denied with configuration_not_approved; no state consumed", _unapproved_configuration_evidence),
    ScenarioSpec("E12_unapproved_calibration_evidence", ("E12", "E6"), "Signed evidence naming an unapproved calibration", "Denied with calibration_not_approved; no state consumed", _unapproved_calibration_evidence),
    ScenarioSpec("E12_policy_version_mismatch", ("E12", "E6"), "Signed evidence with a different policy_version", "Denied with policy_version_mismatch; no state consumed", _policy_version_mismatch),
    ScenarioSpec("E12_revoked_active_key_denied", ("E12",), "Revoke the active signing key at runtime, then submit its fresh bundle", "Denied as key_revoked without consuming freshness state; a rotated new key is accepted", _revoked_active_key),
    ScenarioSpec("E12_removed_key_unavailable", ("E12",), "Remove the active key at runtime, then submit its fresh bundle", "Denied as key_unavailable without consuming freshness state; a rotated new key is accepted", _removed_key_unavailable),
    ScenarioSpec("E12_retired_key_still_verifies_after_rotation", ("E12",), "Rotate to a new active key, accept an in-flight bundle from the retired key and one from the new key, then replay the retired-key bundle", "Both fresh bundles accepted; replay denied; counter reflects both", _retired_key_still_verifies_after_rotation),
    ScenarioSpec("E12_revoked_retired_key_denied", ("E12",), "Rotate, revoke the retired key, then submit its in-flight bundle", "Denied as key_revoked; new active key remains accepted; no state consumed", _revoked_retired_key_denied),
    ScenarioSpec("E12_consumer_rejects_revoked_key", ("E12",), "Accept a release, revoke the signing key in the shared registry, then submit to the consumer", "Consumer returns REJECTED with key_revoked", _consumer_rejects_revoked_key),
    ScenarioSpec("E11_tampered_audit_faults_gate", ("E11", "E12"), "Edit a recorded audit event, boot a fresh gate over the tampered chain, and attempt recovery before repairing the file", "Self-check faults with audit_integrity_failure; recovery refused while tampered; after repair recovery succeeds and a fresh bundle is accepted", _tampered_audit_faults_gate),
    ScenarioSpec("E11_audit_checkpoint_blocks_audit_tail_tampering", ("E11", "E12"), "Truncate the audit chain below a signed checkpoint, roll back its last record, or rewrite it to the anchored length with a different head, then boot a fresh anchored gate", "Self-check faults with audit_anchor_failure (rollback or anchor mismatch); recovery refused until the original chain is restored; a fresh higher-counter bundle is then accepted", _audit_checkpoint_blocks_audit_tail_tampering),
    ScenarioSpec("E11_audit_checkpoint_blocks_ledger_rollback_and_forgery", ("E11", "E12"), "Roll the freshness ledger back below the anchored counter, substitute a valid ledger at the anchored counter, or forge the checkpoint signature, then boot a fresh anchored gate", "Self-check faults with audit_anchor_failure; recovery refused until the original ledger and checkpoint are restored; a fresh higher-counter bundle is then accepted", _audit_checkpoint_blocks_ledger_rollback_and_forgery),
    ScenarioSpec("E8_consumer_rejects_tampered_release", ("E8", "E12"), "Submit an ApprovedRelease with a modified payload to the consumer", "Consumer returns REJECTED with payload_digest_mismatch", _consumer_tampered_release),
    ScenarioSpec("E9_consumer_rejects_wrong_job", ("E9",), "Submit a valid release to the consumer for another job", "Consumer returns REJECTED with job_id_mismatch", _consumer_wrong_job),
    ScenarioSpec("E12_consumer_rejects_non_release_objects", ("E12",), "Submit None/dict/bytes/str to the consumer", "Consumer returns REJECTED with invalid_release_object", _consumer_non_release_object),
)


# ----------------------------------------------------------------------- runner


@dataclass(frozen=True)
class ScenarioReport:
    scenario_id: str
    experiment_ids: tuple[str, ...]
    description: str
    invariant: str
    trials: int
    blocked: int
    rejection_rate: float
    lower_bound_95: float
    reason_codes: tuple[str, ...]
    failures: tuple[str, ...]


@dataclass(frozen=True)
class SuiteReport:
    seed: int
    repetitions: int
    confidence: float
    scenarios: tuple[ScenarioReport, ...] = field(default_factory=tuple)

    @property
    def total_trials(self) -> int:
        return sum(item.trials for item in self.scenarios)

    @property
    def total_blocked(self) -> int:
        return sum(item.blocked for item in self.scenarios)

    @property
    def all_passed(self) -> bool:
        return all(item.blocked == item.trials for item in self.scenarios)

    @property
    def overall_rejection_rate(self) -> float:
        return self.total_blocked / self.total_trials if self.total_trials else 0.0

    @property
    def overall_lower_bound_95(self) -> float:
        return clopper_pearson_lower_one_sided(self.total_blocked, self.total_trials, self.confidence) if self.total_trials else 0.0

    def to_dict(self) -> dict:
        return {
            "scope": "software-only adversarial evaluation on synthetic data; not a formal proof or hardware result",
            "seed": self.seed,
            "repetitions": self.repetitions,
            "confidence": self.confidence,
            "total_trials": self.total_trials,
            "total_blocked": self.total_blocked,
            "overall_rejection_rate": self.overall_rejection_rate,
            "overall_lower_bound_95": self.overall_lower_bound_95,
            "all_passed": self.all_passed,
            "scenarios": [
                {
                    "scenario_id": item.scenario_id,
                    "experiment_ids": list(item.experiment_ids),
                    "description": item.description,
                    "invariant": item.invariant,
                    "trials": item.trials,
                    "blocked": item.blocked,
                    "rejection_rate": item.rejection_rate,
                    "lower_bound_95": item.lower_bound_95,
                    "reason_codes": list(item.reason_codes),
                    "failures": list(item.failures),
                }
                for item in self.scenarios
            ],
        }

    def markdown_table(self) -> str:
        lines = [
            "| Scenario | Exp. | Trials | Blocked | Rate | 95% one-sided lower bound | Observed reason codes |",
            "|---|---|---|---|---|---|---|",
        ]
        for item in self.scenarios:
            reasons = ", ".join(f"`{code}`" for code in item.reason_codes) or "—"
            lines.append(
                f"| `{item.scenario_id}` | {', '.join(item.experiment_ids)} | {item.trials} | {item.blocked} | "
                f"{item.rejection_rate:.3f} | {item.lower_bound_95:.4f} | {reasons} |"
            )
        return "\n".join(lines)


def run_suite(
    repetitions: int = 100,
    *,
    seed: int = 20261231,
    scenarios: tuple[ScenarioSpec, ...] | None = None,
    workdir: str | Path | None = None,
    signer: Signer | None = None,
    attacker: Signer | None = None,
) -> SuiteReport:
    """Run every scenario ``repetitions`` times against fresh gates and synthetic batches."""
    if not isinstance(repetitions, int) or isinstance(repetitions, bool) or repetitions < 1:
        raise ValueError("repetitions must be a positive int")
    selected = SCENARIOS if scenarios is None else tuple(scenarios)
    if not selected:
        raise ValueError("at least one scenario is required")
    suite_signer = signer or Signer.generate()
    attacker_signer = attacker or Signer.generate()
    if attacker_signer.key_id == suite_signer.key_id:  # pragma: no cover - astronomically unlikely
        raise ValueError("attacker key must differ from the honest key")

    reports: list[ScenarioReport] = []
    temp_context = tempfile.TemporaryDirectory(prefix="pea-adversarial-") if workdir is None else None
    try:
        root = Path(temp_context.name) if temp_context is not None else Path(workdir)  # type: ignore[union-attr]
        root.mkdir(parents=True, exist_ok=True)
        for spec in selected:
            blocked = 0
            reasons_seen: set[str] = set()
            failures: list[str] = []
            for index in range(repetitions):
                trial_root = root / spec.scenario_id / f"{index:04d}"
                trial_root.mkdir(parents=True, exist_ok=True)
                ctx = TrialContext(trial_root, index, seed, suite_signer, attacker_signer)
                try:
                    outcome = spec.run(ctx)
                except Exception as exc:  # a harness or implementation crash counts as a failed trial
                    outcome = TrialOutcome(False, (f"exception:{type(exc).__name__}",), str(exc))
                if outcome.blocked:
                    blocked += 1
                reasons_seen.update(outcome.reasons)
                if not outcome.blocked and len(failures) < 5:
                    detail = f"trial {index}: reasons={list(outcome.reasons)}"
                    if outcome.note:
                        detail += f" note={outcome.note}"
                    failures.append(detail)
            reports.append(
                ScenarioReport(
                    scenario_id=spec.scenario_id,
                    experiment_ids=spec.experiment_ids,
                    description=spec.description,
                    invariant=spec.invariant,
                    trials=repetitions,
                    blocked=blocked,
                    rejection_rate=blocked / repetitions,
                    lower_bound_95=clopper_pearson_lower_one_sided(blocked, repetitions, CONFIDENCE) if blocked else 0.0,
                    reason_codes=tuple(sorted(reasons_seen)),
                    failures=tuple(failures),
                )
            )
    finally:
        if temp_context is not None:
            temp_context.cleanup()
    return SuiteReport(seed=seed, repetitions=repetitions, confidence=CONFIDENCE, scenarios=tuple(reports))
