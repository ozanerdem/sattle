# CNF semantics and literal conversion evidence

The implementation builds on Sattle revision
`56ac389ef9546e23700cd15eed9025f1a5b1e44c` and pins Rattle revision
`3237c1496bb7566637d2bacf51c67d8c984d4e56`. The Linux amd64
checks ran in Ubuntu 24.04 under Docker and Rosetta on macOS, with two
VM CPUs and 10 GiB of memory. The run used Bazel 9.3.1 and checked the
compiler checksum against the read-only copy from the
[toolchain verification run](../issue-8/EVIDENCE.md#docker-on-macos).

## Proof and runtime coverage

- The conversion contract states exactly when conversion returns a
  literal and specifies both result fields on success. The positive
  index is also a type invariant. [Rattle source](../../../cnf/src/lib.rt)
- The proofs cover formulas with no clauses and formulas containing an
  empty clause, for every declared count. [CNF proofs](../../../cnf/specs/Lib.antt)
- Two assignments satisfy the same formula while giving different values
  to its declared variable 2. [AnTT fixture](../../../cnf/proofs/Examples.antt)
- The runtime tests cover both signs at the lower and upper bounds,
  numbers beyond the upper bound, zero, a declaration of zero variables,
  `i64::MIN`, and a count above `i64::MAX`. [Runtime fixtures](../../../cnf/src/tests.rt)

## Reproduce the checks

Run the Bazel commands inside the amd64 Linux environment described in
the [toolchain walkthrough](../issue-8/WALKTHROUGH.md).

```sh
bazel build --jobs=1 //cnf:cnf
bazel test --jobs=1 //cnf:cnf_test --test_output=all
bazel run --jobs=1 //:sattle
bazel run --jobs=1 //examples/strategies:strategies
```

To exercise the proof gate, make a disposable copy and replace
`negative = is_below raw (pos 0)` with `negative = false` in
`decode_literal`'s postcondition. Run the CNF proof build and expect it to
reject the success case for a negative literal. Restore the postcondition
and repeat the build.

Run the repository checks from the checkout root. Set `DRAT_TRIM` to
the [pinned external checker](../issue-13/WALKTHROUGH.md#build-the-pinned-checker)
to include its three integration tests.

```sh
python3 scripts/check_readme.py --write
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
```

## Observed results

| Check | Result |
| --- | --- |
| CNF proof build | Bazel exited 0 after checking the library and its test-bearing variant. |
| False polarity postcondition | Bazel exited 1 on the return goal for `decode_literal`. After restoring the sign contract, the proof build and runtime tests passed. The CNF source checksums matched the host checkout. |
| CNF runtime harness | Both boundary tests passed. |
| Starter | Printed `Hello, world!` and exited 0. |
| Strategy example | Printed `Strategy examples passed` and exited 0. A local run of CI’s Rust-compatible check produced the same output. |
| README and repository checks | README synchronization and validation passed, along with all eight Python tests with the pinned checker and the whitespace check. |

## Proof boundaries

These proofs concern decoded integers and the mathematical meaning of
clauses and formulas. The package adds no axioms. The Rattle frontend,
AnTT checker, and execution environment are part of the trusted base.
DIMACS decoding and the SAT and UNSAT checkers have their own obligations
in [Level 1](../../design.md#level-1--check-each-answer-against-the-original-formula).

README updated — Verification roadmap and Current status describe the shared definitions and literal conversion. The proof build and runtime fixtures check the stated scope.
