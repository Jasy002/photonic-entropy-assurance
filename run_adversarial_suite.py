"""Run the repeatable adversarial evaluation harness for the software gate.

Scope: software only, deterministic synthetic bytes, TEST-ONLY keys and a local
single-writer JSON ledger. 100% rejection over the seeded trials with a 95%
one-sided lower bound is test evidence for Gate G3 review; it is not a formal
proof, not a hardware result and not a physical experiment.

Examples:
    python run_adversarial_suite.py
    python run_adversarial_suite.py --repetitions 100 --seed 20261231 \
        --json experiments/reports/adversarial_suite_seed20261231.json \
        --markdown experiments/reports/ADVERSARIAL_TEST_REPORT.md
"""
from __future__ import annotations

import argparse
import json
import platform
import sys
from pathlib import Path

from pea import __version__
from pea.adversarial import SCENARIOS, SuiteReport, run_suite

REPORT_SCHEMA = "pea-adversarial-report/0.1"


def _command_line(argv: list[str] | None = None) -> str:
    args = sys.argv[1:] if argv is None else argv
    return " ".join(["python", Path(sys.argv[0]).name, *args])


def render_markdown(report: SuiteReport, *, command: str | None = None) -> str:
    command = command or _command_line()
    lines = [
        "# Adversarial Test Report (software prototype, synthetic data)",
        "",
        "**Scope.** Software-only adversarial evaluation of the release gate and verified consumers on "
        "deterministic synthetic bytes with TEST-ONLY Ed25519 keys, a local single-writer JSON ledger, a file-backed "
        "software key registry, a hash-chained audit log and local signed audit/ledger checkpoints. "
        "It is not a formal proof, not a hardware root-of-trust result and not a physical experiment. "
        "The consumer is stateless by design in this prototype, so replay resistance applies to "
        "gate-mediated delivery, not to direct re-submission of a captured `ApprovedRelease` object.",
        "",
        "**Reproduce.**",
        "",
        "```bash",
        "python -m pip install -e \".[dev]\"",
        command,
        "```",
        "",
        "| Run field | Value |",
        "|---|---|",
        f"| Package version | `{__version__}` |",
        f"| Python | {platform.python_version()} |",
        f"| Seed | `{report.seed}` |",
        f"| Repetitions per scenario | {report.repetitions} |",
        f"| Scenarios | {len(report.scenarios)} |",
        f"| Total trials | {report.total_trials} |",
        f"| Blocked (attack denied and stated invariant held) | {report.total_blocked} |",
        f"| Overall rejection rate | {report.overall_rejection_rate:.3f} |",
        f"| 95% one-sided Clopper-Pearson lower bound | {report.overall_lower_bound_95:.4f} |",
        f"| All scenarios passed | {'yes' if report.all_passed else 'NO'} |",
        "",
        "## Results",
        "",
        "Each trial uses a fresh synthetic batch, fresh temporary ledger/gate and the declared adversarial "
        "operation. `Blocked` means the attack was denied without crashing **and** the scenario invariant "
        "held (for example, no freshness state consumed on denial and the untouched valid bundle still accepted).",
        "",
        report.markdown_table(),
        "",
        "## Scenarios and invariants",
        "",
        "| Scenario | Experiment | What is exercised | Invariant checked |",
        "|---|---|---|---|",
    ]
    for spec in SCENARIOS:
        description = spec.description.replace("|", "\\|")
        invariant = spec.invariant.replace("|", "\\|")
        lines.append(
            f"| `{spec.scenario_id}` | {', '.join(spec.experiment_ids)} | "
            f"{description} | {invariant} |"
        )
    lines.extend(
        [
            "",
            "## What this report does not show",
            "",
            "- No formal verification: machine-checked properties (SymbiYosys/SMT on RTL) remain WP6 and must "
            "be reported separately from these tests.",
            "- No hardware root of trust, protected non-volatile anti-rollback storage, TOCTOU-safe buffer "
            "ownership or malicious-host resistance. The software gate trusts its host process; an adversary "
            "that can rewrite the ledger JSON and its unkeyed checksum can roll it back.",
            "- Key rotation/revocation/removal, audit hash chaining and audit/ledger rollback detection are exercised "
            "only with local software files and a trusted host. A signed checkpoint (`src/pea/checkpoint.py`) binds an "
            "audit position (record count and head hash) and ledger state, and a gate configured with the checkpoint "
            "file and public key faults (`audit_anchor_failure`) when the chain or ledger falls below it or the "
            "signature is invalid. Limits: the checkpoint key is software-only; an adversary who can rewrite the "
            "checkpoint file and the data files, or who holds the checkpoint signing key, is not detected; rollback to "
            "exactly the anchored state is indistinguishable from that state; the anchor binds a point in time, not "
            "later records. There is no protected key storage, hardware-backed revocation or anti-rollback storage, "
            "external timestamping, or malicious-host resistance.",
            "- No photonic source, entropy assessment, physical fault injection or held-out evaluation. "
            "Restart semantics under simulated process crashes are defined and tested in "
            "`docs/protocol/EVIDENCE_PROTOCOL_V0_3.md`; they are not a hardware power-loss guarantee.",
            "- The 100% rejection counts are finite seeded software trials; the lower bound is a statistical "
            "summary of those trials, not a proof about arbitrary implementations or adversaries.",
            "",
            "See `docs/protocol/EVIDENCE_PROTOCOL_V0_3.md`, `docs/threat_model/THREAT_MODEL.md` and "
            "`experiments/protocols/EXPERIMENT_MATRIX.md` for claim boundaries and traceability.",
            "",
        ]
    )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the software adversarial evaluation harness (synthetic data only).")
    parser.add_argument("--repetitions", type=int, default=100, help="trials per scenario (default: 100)")
    parser.add_argument("--seed", type=int, default=20261231, help="suite seed (default: 20261231)")
    parser.add_argument("--json", type=Path, default=None, help="write full JSON report to this path")
    parser.add_argument("--markdown", type=Path, default=None, help="write Markdown report to this path")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        report = run_suite(repetitions=args.repetitions, seed=args.seed)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    command = _command_line(argv)
    markdown = render_markdown(report, command=command)
    print(markdown)
    if args.markdown is not None:
        args.markdown.parent.mkdir(parents=True, exist_ok=True)
        args.markdown.write_text(markdown + "\n", encoding="utf-8", newline="\n")
    if args.json is not None:
        document = {
            "schema": REPORT_SCHEMA,
            "package_version": __version__,
            "python_version": platform.python_version(),
            "command": command,
            "result": report.to_dict(),
        }
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return 0 if report.all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
