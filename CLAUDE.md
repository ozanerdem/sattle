# Working on Sattle

Sattle is an independent SAT solver in Rattle. Start with
[the design](docs/design.md) for the proposed solver contract and
[the README](README.md) for the current executable and toolchain.

## Implementation boundaries

- Write original code and tests. Use Tactix, Kissat and the neighboring
  CP Tactix project to study algorithms and compare behavior. Do not copy,
  translate, vendor or link their implementations into Sattle.
- Keep the solver responsible for logical deductions, state transitions,
  models and proof records. Give strategies read-only observations and
  checked requests. The default strategy must use the same interface as
  every other strategy.
- When adding an operation, document its preconditions, what survives a
  restart, where it can stop and how to check its conclusions. Test an
  unexpected call order as well as the default path.
- Keep the design current when changing a contract. Distinguish proposed
  behavior from demonstrated results in the README and task evidence.

## Build and verification

The entry point is `src/main.rt`. Follow the README bootstrap instructions
on x86-64 Linux with AVX2 before running `bazel run //:sattle`. The Rust
dialect marker in Rattle source does not make this a Cargo project.
The pinned Rattle submodule supplies the toolchain. The Bazel target uses
`proved = False`. A successful build gives no formal correctness guarantee.

Run the checks for the changed behavior and `git diff --check`. Record
skipped checks and their prerequisites. For solver failures preserve the
original CNF, strategy, seed and request sequence. Reduce both the formula
and the sequence when making a regression test.

## Tracked work

Use the installed pick-next-task skill. Run its
`python3 <skill>/scripts/task_config.py` from the repository root before
tracker actions, replacing `<skill>` with the skill directory. Follow the
resolved profile and controller. If unconfigured, follow the skill's setup
guide once the GitHub origin and owner are known. Design milestones alone
do not establish readiness or authorize a claim.

For an approved issue, record the walkthrough and reproducible evidence in
`docs/tasks/issue-N/WALKTHROUGH.md` and `docs/tasks/issue-N/EVIDENCE.md`.
Include the revision, commands, expected and observed outcomes, and limits
of the evidence.

## Keep the README current

Update README.md in the same PR when a change affects the design, public
API, CLI, strategy interface, capabilities or implementation status.
If no reader-facing update is needed, explain why in the task evidence.
Follow the [Sattle task profile](docs/task-profile.md) and run
`python3 scripts/check_readme.py` before review.
