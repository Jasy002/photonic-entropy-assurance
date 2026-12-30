# Experiment Run Manifest Template

Every experiment run must have a unique manifest. Never overwrite raw data. Never store private keys or lab secrets in a manifest.

| Field | Value |
|---|---|
| `run_id` | Unique immutable experiment identifier (e.g., `RUN-2026-12-31-0001`) |
| `date_time` | ISO-8601 timestamp with timezone; note clock source |
| `git_commit` | Exact code revision (full SHA) |
| `config_hash` | SHA-256 of the configuration file(s) used |
| `dataset_version` | Dataset manifest ID and version |
| `session_id` | Independent acquisition session identifier |
| `execution_label` | `PHYSICAL` / `SIMULATED` / `SYNTHETIC` / `SOFTWARE_TEST` / `RTL_TEST` |
| `source_status` | Source identifier if permitted; otherwise `NOT_APPLICABLE` |
| `fault_class` | Nominal (`E0`) or exact injected fault (`E1`–`E12`, with sub-label) |
| `injection_point` | Where/how the fault was injected (or `NONE`) |
| `batch_size` | Samples/bytes per batch |
| `policy_version` | Exact health/release policy version |
| `key_mode` | `TEST_KEY` / `LAB_KEY_REFERENCE` (never the key material) |
| `operator` | Initials/ID where permitted |
| `outcome` | `RELEASED` / `BLOCKED` and reason code(s) |
| `metrics` | Latency, throughput, counters as applicable |
| `deviations_notes` | Anomalies, operator notes, excluded-run rationale |

## Outcome log line (one per decision)

```json
{"run_id":"RUN-2026-12-31-0001","session_id":"S001","batch_id":"...","job_id":"...","policy_version":"demo-v1","outcome":"BLOCKED","reasons":["payload_digest_mismatch"],"latency_us":null,"git_commit":"...","config_hash":"..."}
```
