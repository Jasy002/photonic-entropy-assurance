# Data

**No laboratory data is stored in this repository.** Raw, processed and derived data stay distinct; raw data is never overwritten.

| Directory | Purpose | Committed? |
|---|---|---|
| `synthetic/` | Small generated/example datasets with explicit `SYNTHETIC` labels | Only if small and approved |
| `raw_manifest/` | Checksums, sizes, versions and provenance pointers for external/lab data | Manifests only |
| `lab-approved/` (git-ignored) | Approved local copies of laboratory data, if terms permit | **Never** |

Rules: every dataset has a manifest (SHA-256, size, creation command, git commit, data-version label, access/licence terms). Respect host-institution data ownership, retention, confidentiality and publication terms before collecting or sharing any data.
