# Two-variable certification evidence

[Execution plan v1](https://github.com/ozanerdem/sattle/issues/21#issuecomment-7937414486)
starts from Sattle revision `5e251d5a89641075d2adb56b2aef086b0abb2716`.
The final native run used an archive of Sattle revision
`3150424db644f0a745b5db6bdaf91b9def642bf6`, which includes the solver CLI
merged into `main` at `a313466118ddca3615239b6ab2c1da8214a09eba`.
The matrix uses the Rattle compiler at
`3237c1496bb7566637d2bacf51c67d8c984d4e56` on Ubuntu 24.04.5 LTS
for Linux amd64 under Rosetta with Bazel 9.3.1. The compiler SHA-256 is
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.

## Reproduce the checks

Use the [pinned compiler in Docker](../issue-8/WALKTHROUGH.md#reuse-the-compiler-across-worktrees)
with Python 3 available. Set `DRAT_TRIM` to the
[pinned executable](../issue-13/WALKTHROUGH.md#build-the-pinned-checker)
to include the external refutation comparisons in the Python suite.

```sh
bazel test --jobs=1 --nocache_test_results --test_output=all //working:two_variable_certification_test \
  //working:proof_check_test //working:working_test //certificate:check_test //:sattle_cli_test
bazel run --jobs=1 //examples/strategies:strategies
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
```

## Observed results

The first native run passed the three existing targets. Bazel stopped
the matrix at the 60-second limit for small tests. The matrix starts
1,024 processes on a successful run, so the target uses Bazel's medium
test size.

The medium test passed the first rerun in 82.5 seconds. After integrating
the solver CLI, the matrix passed again in 56.2 seconds. All five Bazel
targets passed on the combined revision, including the CLI regression test.
Every completed verdict matched the truth table, and the standalone checker
accepted all 512 candidates.

| Strategy | SAT | UNSAT | UNKNOWN |
| --- | ---: | ---: | ---: |
| Negative-first | 95 | 161 | 0 |
| Positive-first with restart | 95 | 161 | 0 |

The working library target passed 32 cases. The strategy executable
printed `Strategy examples passed`. README synchronization and
`git diff --check` passed. All nine Python tests passed on macOS with
DRAT-trim at revision `effa1dcce85c878236f8313133dff1a2b766cd7c`.

README updated — Current status records the 512 checked session runs and links the remaining seeded replay work. The native matrix verifies the coverage claim.

## Scope of the evidence

The [walkthrough](WALKTHROUGH.md) defines the eight clauses and the
mapping from a reported subset number to its DIMACS input. The matrix
covers two declared variables, each of the 256 clause subsets, and both
working strategies with the specified initial slice and request limit.
It exercises session results and candidate serialization through the
standalone process. The existing [checker proofs](../issue-25/EVIDENCE.md#proof-boundary)
apply to decoded formulas and certificates. General solver correctness
and arbitrary request sequences are outside the coverage of this test.
