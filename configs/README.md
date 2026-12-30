# Configuration

- `synthetic/` — configuration files for synthetic experiments (safe to publish).
- `lab-approved/` — configuration templates and approved manifests for laboratory experiments. Do not commit raw lab data, secrets or unpublished instrument parameters without written permission.

Every experiment configuration must be hashed (`config_hash`) and referenced in its run manifest. Current MVP thresholds live in `src/pea/health.py` and are explicitly **demo-only**; moving them into versioned configuration files is part of WP3.
