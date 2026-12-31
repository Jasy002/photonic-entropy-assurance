# Adversarial Test Report (software prototype, synthetic data)

**Scope.** Software-only adversarial evaluation of the release gate and verified consumers on deterministic synthetic bytes with TEST-ONLY Ed25519 keys, a local single-writer JSON ledger, a file-backed software key registry, a hash-chained audit log and local signed audit/ledger checkpoints. It is not a formal proof, not a hardware root-of-trust result and not a physical experiment. The consumer is stateless by design in this prototype, so replay resistance applies to gate-mediated delivery, not to direct re-submission of a captured `ApprovedRelease` object.

**Reproduce.**

```bash
python -m pip install -e ".[dev]"
python run_adversarial_suite.py --repetitions 100 --seed 20261231 --json experiments\reports\adversarial_suite_seed20261231.json --markdown experiments\reports\ADVERSARIAL_TEST_REPORT.md
```

| Run field | Value |
|---|---|
| Package version | `0.6.0` |
| Python | 3.15.2 |
| Seed | `20261231` |
| Repetitions per scenario | 100 |
| Scenarios | 35 |
| Total trials | 3500 |
| Blocked (attack denied and stated invariant held) | 3500 |
| Overall rejection rate | 1.000 |
| 95% one-sided Clopper-Pearson lower bound | 0.9991 |
| All scenarios passed | yes |

## Results

Each trial uses a fresh synthetic batch, fresh temporary ledger/gate and the declared adversarial operation. `Blocked` means the attack was denied without crashing **and** the scenario invariant held (for example, no freshness state consumed on denial and the untouched valid bundle still accepted).

| Scenario | Exp. | Trials | Blocked | Rate | 95% one-sided lower bound | Observed reason codes |
|---|---|---|---|---|---|---|
| `E7_replay_same_gate` | E7 | 100 | 100 | 1.000 | 0.9705 | `replayed_batch_id`, `replayed_evidence_id`, `stale_or_replayed_counter` |
| `E7_replay_after_gate_restart` | E7 | 100 | 100 | 1.000 | 0.9705 | `replayed_batch_id`, `replayed_evidence_id`, `stale_or_replayed_counter` |
| `E7_replay_after_reset_and_self_check` | E7, E1 | 100 | 100 | 1.000 | 0.9705 | `replayed_batch_id`, `replayed_evidence_id`, `self_check_required`, `stale_or_replayed_counter` |
| `E7_replay_after_fault_recovery` | E7, E11 | 100 | 100 | 1.000 | 0.9705 | `replayed_batch_id`, `replayed_evidence_id`, `stale_or_replayed_counter` |
| `E7_reused_counter_new_batch` | E7 | 100 | 100 | 1.000 | 0.9705 | `stale_or_replayed_counter` |
| `E7_stale_lower_counter` | E7 | 100 | 100 | 1.000 | 0.9705 | `stale_or_replayed_counter` |
| `E8_modified_payload_byte` | E8 | 100 | 100 | 1.000 | 0.9705 | `payload_digest_mismatch` |
| `E8_truncated_payload` | E8 | 100 | 100 | 1.000 | 0.9705 | `payload_digest_mismatch`, `sample_count_mismatch` |
| `E8_modified_evidence_field` | E8, E12 | 100 | 100 | 1.000 | 0.9705 | `invalid_evidence_authentication` |
| `E8_tampered_signature` | E8, E12 | 100 | 100 | 1.000 | 0.9705 | `invalid_evidence_authentication` |
| `E8_untrusted_signing_key` | E8, E12 | 100 | 100 | 1.000 | 0.9705 | `invalid_evidence_authentication` |
| `E8_substituted_health_report` | E8, E10 | 100 | 100 | 1.000 | 0.9705 | `health_report_digest_mismatch` |
| `E10_health_policy_id_spoof` | E10 | 100 | 100 | 1.000 | 0.9705 | `health_policy_mismatch` |
| `E10_evidence_health_policy_downgrade` | E10 | 100 | 100 | 1.000 | 0.9705 | `health_policy_mismatch` |
| `E10_signed_failed_health_report` | E10, E8 | 100 | 100 | 1.000 | 0.9705 | `evidence_reports_health_failure`, `health_check_failed` |
| `E9_valid_batch_wrong_expected_job` | E9 | 100 | 100 | 1.000 | 0.9705 | `job_id_mismatch` |
| `E9_batch_job_field_mismatch` | E9 | 100 | 100 | 1.000 | 0.9705 | `job_id_mismatch` |
| `E12_malformed_signature_inputs` | E12 | 100 | 100 | 1.000 | 0.9705 | `invalid_evidence_authentication` |
| `E12_malformed_evidence_inputs` | E12 | 100 | 100 | 1.000 | 0.9705 | `malformed_evidence` |
| `E12_malformed_health_report_inputs` | E12 | 100 | 100 | 1.000 | 0.9705 | `malformed_health_report` |
| `E12_malformed_batch_inputs` | E12 | 100 | 100 | 1.000 | 0.9705 | `malformed_batch_or_job` |
| `E12_unapproved_configuration_evidence` | E12, E6 | 100 | 100 | 1.000 | 0.9705 | `configuration_not_approved` |
| `E12_unapproved_calibration_evidence` | E12, E6 | 100 | 100 | 1.000 | 0.9705 | `calibration_not_approved` |
| `E12_policy_version_mismatch` | E12, E6 | 100 | 100 | 1.000 | 0.9705 | `policy_version_mismatch` |
| `E12_revoked_active_key_denied` | E12 | 100 | 100 | 1.000 | 0.9705 | `key_revoked` |
| `E12_removed_key_unavailable` | E12 | 100 | 100 | 1.000 | 0.9705 | `key_unavailable` |
| `E12_retired_key_still_verifies_after_rotation` | E12 | 100 | 100 | 1.000 | 0.9705 | `replayed_batch_id`, `replayed_evidence_id`, `stale_or_replayed_counter` |
| `E12_revoked_retired_key_denied` | E12 | 100 | 100 | 1.000 | 0.9705 | `key_revoked` |
| `E12_consumer_rejects_revoked_key` | E12 | 100 | 100 | 1.000 | 0.9705 | `key_revoked` |
| `E11_tampered_audit_faults_gate` | E11, E12 | 100 | 100 | 1.000 | 0.9705 | `audit_integrity_failure` |
| `E11_audit_checkpoint_blocks_audit_tail_tampering` | E11, E12 | 100 | 100 | 1.000 | 0.9705 | `audit_anchor_failure` |
| `E11_audit_checkpoint_blocks_ledger_rollback_and_forgery` | E11, E12 | 100 | 100 | 1.000 | 0.9705 | `audit_anchor_failure` |
| `E8_consumer_rejects_tampered_release` | E8, E12 | 100 | 100 | 1.000 | 0.9705 | `payload_digest_mismatch` |
| `E9_consumer_rejects_wrong_job` | E9 | 100 | 100 | 1.000 | 0.9705 | `job_id_mismatch` |
| `E12_consumer_rejects_non_release_objects` | E12 | 100 | 100 | 1.000 | 0.9705 | `invalid_release_object` |

## Scenarios and invariants

| Scenario | Experiment | What is exercised | Invariant checked |
|---|---|---|---|
| `E7_replay_same_gate` | E7 | Replay a just-accepted batch on the same gate | Denied with stale/replayed reasons; counter unchanged |
| `E7_replay_after_gate_restart` | E7 | Replay after a fresh gate reloads the same ledger file | Denied with stale/replayed reasons; counter persisted |
| `E7_replay_after_reset_and_self_check` | E7, E1 | Reset gate, attempt early request, self-check, then replay | Early request denied; replay denied; counter unchanged |
| `E7_replay_after_fault_recovery` | E7, E11 | Inject internal fault, recover with token, then replay | Wrong token refused; replay denied after recovery |
| `E7_reused_counter_new_batch` | E7 | Fresh batch and evidence reusing a consumed counter | Denied as stale counter; counter unchanged |
| `E7_stale_lower_counter` | E7 | Fresh bundle with a counter below the persisted last counter | Denied as stale counter; higher counter retained |
| `E8_modified_payload_byte` | E8 | Flip one payload byte after signing | Denied with payload_digest_mismatch; original still accepted |
| `E8_truncated_payload` | E8 | Drop the final payload byte after signing | Denied with digest and sample-count mismatch; original still accepted |
| `E8_modified_evidence_field` | E8, E12 | Change a signed evidence field (controller_id) | Denied as invalid_evidence_authentication; original still accepted |
| `E8_tampered_signature` | E8, E12 | Flip one bit of the Ed25519 signature | Denied as invalid_evidence_authentication; original still accepted |
| `E8_untrusted_signing_key` | E8, E12 | Sign a well-formed bundle with an untrusted key | Denied as invalid_evidence_authentication; no state consumed |
| `E8_substituted_health_report` | E8, E10 | Present another batch's passing health report | Denied with health_report_digest_mismatch; original still accepted |
| `E10_health_policy_id_spoof` | E10 | Replace the health report policy id with an unapproved one | Denied with health_policy_mismatch; original still accepted |
| `E10_evidence_health_policy_downgrade` | E10 | Sign evidence with an unapproved health policy id | Denied with health_policy_mismatch; no state consumed |
| `E10_signed_failed_health_report` | E10, E8 | Sign evidence over a genuinely failed health report | Denied with health_check_failed and evidence_reports_health_failure; signature and digest valid; no state consumed |
| `E9_valid_batch_wrong_expected_job` | E9 | Present a valid batch for job-a to job-b | Denied with job_id_mismatch; subsequent correct submission accepted |
| `E9_batch_job_field_mismatch` | E9 | Swap the batch job_id while evidence and request say job-a | Denied with job_id_mismatch; original still accepted |
| `E12_malformed_signature_inputs` | E12 | Cycle None/empty/wrong-length/string/int signatures | Denied as invalid_evidence_authentication without crashing; valid request then accepted |
| `E12_malformed_evidence_inputs` | E12 | Cycle None/dict/bytes/str evidence objects | Denied as malformed_evidence; valid request then accepted |
| `E12_malformed_health_report_inputs` | E12 | Cycle None/dict/str and legacy HealthReport objects | Denied as malformed_health_report; valid request then accepted |
| `E12_malformed_batch_inputs` | E12 | Cycle non-batch object, missing expected job, non-bytes payload, empty batch id | Denied as malformed_batch_or_job; valid request then accepted |
| `E12_unapproved_configuration_evidence` | E12, E6 | Signed evidence naming an unapproved configuration | Denied with configuration_not_approved; no state consumed |
| `E12_unapproved_calibration_evidence` | E12, E6 | Signed evidence naming an unapproved calibration | Denied with calibration_not_approved; no state consumed |
| `E12_policy_version_mismatch` | E12, E6 | Signed evidence with a different policy_version | Denied with policy_version_mismatch; no state consumed |
| `E12_revoked_active_key_denied` | E12 | Revoke the active signing key at runtime, then submit its fresh bundle | Denied as key_revoked without consuming freshness state; a rotated new key is accepted |
| `E12_removed_key_unavailable` | E12 | Remove the active key at runtime, then submit its fresh bundle | Denied as key_unavailable without consuming freshness state; a rotated new key is accepted |
| `E12_retired_key_still_verifies_after_rotation` | E12 | Rotate to a new active key, accept an in-flight bundle from the retired key and one from the new key, then replay the retired-key bundle | Both fresh bundles accepted; replay denied; counter reflects both |
| `E12_revoked_retired_key_denied` | E12 | Rotate, revoke the retired key, then submit its in-flight bundle | Denied as key_revoked; new active key remains accepted; no state consumed |
| `E12_consumer_rejects_revoked_key` | E12 | Accept a release, revoke the signing key in the shared registry, then submit to the consumer | Consumer returns REJECTED with key_revoked |
| `E11_tampered_audit_faults_gate` | E11, E12 | Edit a recorded audit event, boot a fresh gate over the tampered chain, and attempt recovery before repairing the file | Self-check faults with audit_integrity_failure; recovery refused while tampered; after repair recovery succeeds and a fresh bundle is accepted |
| `E11_audit_checkpoint_blocks_audit_tail_tampering` | E11, E12 | Truncate the audit chain below a signed checkpoint, roll back its last record, or rewrite it to the anchored length with a different head, then boot a fresh anchored gate | Self-check faults with audit_anchor_failure (rollback or anchor mismatch); recovery refused until the original chain is restored; a fresh higher-counter bundle is then accepted |
| `E11_audit_checkpoint_blocks_ledger_rollback_and_forgery` | E11, E12 | Roll the freshness ledger back below the anchored counter, substitute a valid ledger at the anchored counter, or forge the checkpoint signature, then boot a fresh anchored gate | Self-check faults with audit_anchor_failure; recovery refused until the original ledger and checkpoint are restored; a fresh higher-counter bundle is then accepted |
| `E8_consumer_rejects_tampered_release` | E8, E12 | Submit an ApprovedRelease with a modified payload to the consumer | Consumer returns REJECTED with payload_digest_mismatch |
| `E9_consumer_rejects_wrong_job` | E9 | Submit a valid release to the consumer for another job | Consumer returns REJECTED with job_id_mismatch |
| `E12_consumer_rejects_non_release_objects` | E12 | Submit None/dict/bytes/str to the consumer | Consumer returns REJECTED with invalid_release_object |

## What this report does not show

- No formal verification: machine-checked properties (SymbiYosys/SMT on RTL) remain WP6 and must be reported separately from these tests.
- No hardware root of trust, protected non-volatile anti-rollback storage, TOCTOU-safe buffer ownership or malicious-host resistance. The software gate trusts its host process; an adversary that can rewrite the ledger JSON and its unkeyed checksum can roll it back.
- Key rotation/revocation/removal, audit hash chaining and audit/ledger rollback detection are exercised only with local software files and a trusted host. A signed checkpoint (`src/pea/checkpoint.py`) binds an audit position (record count and head hash) and ledger state, and a gate configured with the checkpoint file and public key faults (`audit_anchor_failure`) when the chain or ledger falls below it or the signature is invalid. Limits: the checkpoint key is software-only; an adversary who can rewrite the checkpoint file and the data files, or who holds the checkpoint signing key, is not detected; rollback to exactly the anchored state is indistinguishable from that state; the anchor binds a point in time, not later records. There is no protected key storage, hardware-backed revocation or anti-rollback storage, external timestamping, or malicious-host resistance.
- No photonic source, entropy assessment, physical fault injection or held-out evaluation. Restart semantics under simulated process crashes are defined and tested in `docs/protocol/EVIDENCE_PROTOCOL_V0_3.md`; they are not a hardware power-loss guarantee.
- The 100% rejection counts are finite seeded software trials; the lower bound is a statistical summary of those trials, not a proof about arbitrary implementations or adversaries.

See `docs/protocol/EVIDENCE_PROTOCOL_V0_3.md`, `docs/threat_model/THREAT_MODEL.md` and `experiments/protocols/EXPERIMENT_MATRIX.md` for claim boundaries and traceability.

