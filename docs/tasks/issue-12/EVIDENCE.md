# Watched propagation verification

[Issue #12](https://github.com/ozanerdem/sattle/issues/12) adds propagation
for a fixed working clause database. The [walkthrough](WALKTHROUGH.md)
traces a watch move and deductions through a conflict and undo. The
[design](../../design.md#engine-invariants) describes the state transitions.

README updated — Current status records loading, propagation, conflict reporting, and undo in the working solver. The working-library tests exercise these operations with the pinned compiler.

## Environment and commands

The implementation revision is [`531b3b8534426a9806b6c982755e5569475b95f5`](https://github.com/ozanerdem/sattle/commit/531b3b8534426a9806b6c982755e5569475b95f5).
Run the Bazel commands from the repository root in the
[Linux Rattle environment](../../../README.md#use-docker-on-macos).
The run used Bazel 9.3.1 and the saved compiler for Rattle revision
`3237c1496bb7566637d2bacf51c67d8c984d4e56`. The compiler matched the
checksum in the read-only toolchain volume. The Ubuntu 24.04 container
reported `x86_64` and AVX2 under Lima with Rosetta. Each Bazel invocation
used one job under a one-core scheduler lease.

```sh
bazel test --jobs=1 //working:working_test //dimacs:dimacs_test //cnf:cnf_test --test_output=errors
bazel run --jobs=1 //examples/strategies:strategies
python3 scripts/check_readme.py --write
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
```

The Python run used `DRAT_TRIM` from the
[pinned checker build](../issue-13/WALKTHROUGH.md#build-the-pinned-checker).

## Fixtures and expected results

- Loading handles the empty conjunction, an empty clause, repeated and
  contradictory units, and a chain of binary implications. A sparse case
  implies variable `9223372036854775807`.
- A three-literal clause moves a watch, implies its other watch on one
  branch, and keeps its watches when satisfied on another. Undo leaves
  the positions in use when the next assignment falsifies a watch.
- The conflict fixture checks the reported clause, counts watch visits
  separately from completed trail entries, preserves a watch still to be
  visited, and restores the root trail after undo. The API rejects
  decisions during pending propagation or conflict.
- The full-scan tests cover all 512 subsets of the nine non-tautological
  clauses over two variables without repeated literals, including the
  empty clause. They also cover one four-variable formula with ternary
  clauses. At load and at each reachable decision prefix the tests
  compare conflict status or conflict-free assignments, enumerate all
  models extending the incoming trail, and check every reason against
  the trail prefix before its implication. They revisit branches after undo.

## Observed results

| Check | Result |
| --- | --- |
| Working library | All eight tests passed under the pinned compiler. |
| DIMACS and shared CNF runtime targets | Both passed. |
| Strategy example | Printed `Strategy examples passed` and exited 0. |
| README and whitespace | Both passed. The generated example text needed no edits. |
| Python tests | All nine passed with the pinned external checker. |

## Limits

Rattle proof mode is disabled for the working library and runtime tests.
The finite fixtures exercise propagation and undo. General proofs of the
mutable invariants and certification of solver answers are separate work.
