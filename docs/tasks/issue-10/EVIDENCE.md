# Total model checker evidence

The checker and regression fixtures are in Sattle revision
`47d48b086d0f5bb4da318a081130f8542b96d61b`. The Linux environment uses
Rattle revision `3237c1496bb7566637d2bacf51c67d8c984d4e56` and Bazel
9.3.1 on Ubuntu 24.04 under Docker and Rosetta on macOS, with two virtual
CPUs, 10 GiB of configured memory and 16 GiB of guest swap. The compiler's
SHA-256 is
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.
The checker and DIMACS files in the container matched their checkout
checksums. Bazel reused the dependency cache from the preceding CNF
build with the same pin.

## What the proof covers

The `#[total]` contract on [`check_model`](../../../cnf/src/model.rt)
requires termination without a panic and identifies its Boolean result
with [`accepts`](../../../cnf/specs/Model.antt). The
[`accepts-exactly-models` theorem](../../../cnf/proofs/Model.antt)
connects that result to the shared CNF semantics. It uses the original
clauses encoded as lists of signed variable indices. For a formula with a
declared count in `0..=i64::MAX`, the result is true exactly when the
candidate represents a total assignment that satisfies the formula.
In the same proof file, `occurs-iff-member` connects the Boolean test for
each sign to membership in the original candidate list.

The theorem assumes the clauses came from a valid decoded formula.
Parsing and the adapter that converts retained decoded literals to signed
indices are covered by runtime tests. The Rattle compiler, AnTT checker
and execution environment remain in the trusted base.

## Reproduce the checks

Run these commands in the [Linux amd64 environment with the pinned
compiler](../issue-8/WALKTHROUGH.md#reuse-the-compiler-across-worktrees).

```sh
bazel build --jobs=1 //cnf:cnf
bazel test --jobs=1 //cnf:cnf_test //dimacs:dimacs_test //dimacs:stdin_test --test_output=all
bazel run --jobs=1 //:sattle
bazel run --jobs=1 //examples/strategies:strategies
```

In a disposable copy, replace the final `satisfied` value in
`check_model` with `true`. Keep its postcondition. Run the CNF proof
build and expect failure at the return that would accept a falsified
clause. Restore the source and run the build again.

Run these from the checkout root. Set `DRAT_TRIM` to the [pinned
checker](../issue-13/WALKTHROUGH.md#build-the-pinned-checker) to include the
three external checker tests.

```sh
python3 scripts/check_readme.py --write
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
```

## Results

| Check | Observed result |
| --- | --- |
| CNF proof build | Bazel exited 0 after checking the theorem for the library and its test-bearing variant. |
| CNF runtime tests | All four passed. The fixtures compared both true and false truth-table rows and rejected malformed candidates. |
| DIMACS runtime tests | All seven unit tests and the stdin test passed. The checker returned false, true and false when called immediately after decoding with a missing value, a valid assignment, and the same missing value again. |
| Starter and strategy example | Printed `Hello, world!` and `Strategy examples passed`. |
| Deliberately incorrect return | Rattle rejected the return goal of `check_model` when the result was replaced with `true`. The proof build passed after restoring the source. |
| README and repository checks | README synchronization, all eight Python tests with the pinned external checker, and the whitespace check passed. |

After incorporating `main` at `021ac61a6042fbeb0524eda1f4e0f21418b2fb1a`,
the proof build and all three test targets above passed again.
`bazel test --jobs=1 //working:working_test --test_output=all` also
passed with the working clause database using the combined DIMACS library.

At closeout, the model checker and DIMACS sources matched the tested
revision after incorporating the RUP checker from `main` at
`a5b49ae4a2dca36fd3cd6ef39710835c4d4d6e21`. The README check, all
nine Python tests with the pinned external checker, and the whitespace
check passed on that combined revision.

README updated — Verification roadmap and Current status describe the total model checker. The CNF proof build and DIMACS integration fixtures verify the stated scope.
