# Session inspection and bounded search checks

[Issue #16](https://github.com/ozanerdem/sattle/issues/16) ·
[Approved plan v1](https://github.com/ozanerdem/sattle/issues/16#issuecomment-7936110243) ·
[Walkthrough](WALKTHROUGH.md)

README updated — Current status and the search-loop example describe session inspection, the decision limit, and checked candidates. The session tests, strategy example and snippet check cover those claims.

## Session fixtures

The [session tests](../../../working/src/session/tests.rt) call `search`
on the same session across requests. The counts below are work within
each request. Each run starts from `(-1 2) (-1 -2) (1 3)` with all
three variables free.

| Polarity and decision limit | Decisions, propagations, conflicts, learned | Observation |
| --- | --- | --- |
| Positive, first slice of 1 | 1, 2, 1, 1 | Learns `-1`. Level zero, variables 1 false and 3 true, with 2 free. Search remains available. |
| Positive, next slice of 1 | 1, 1, 0, 0 | Variable 2 becomes true. The original-formula checker accepts `[-1, 3, 2]`. |
| Negative, first slice of 1 | 1, 2, 0, 0 | Level one, variables 1 false and 3 true, with 2 free. Search remains available. |
| Negative, next slice of 1 | 1, 1, 0, 0 | Variable 2 becomes false. The original-formula checker accepts `[-1, 3, -2]`. |

A single request with a limit of two gives the same final trail, watches,
learned clauses, model, and inspection result for each corresponding
polarity. The two deltas sum to the work of the continuous request.
Both sliced runs return `Sat` on their last allowed decision.

| Case | Observed result |
| --- | --- |
| `p cnf 3 0`, positive polarity, `Some(-3)`, limit 2 | Decides `-3` and then `1`. The next negative slice decides `-2` and checks the total model, including all three declared variables. |
| Invalid search requests after learning | Zero budget, zero literal, out-of-range overrides including `i32::MIN` on this input, and assigned overrides return the expected errors. The trail, cursor, watches, clauses, candidate and counters match their snapshots. |
| Search after `Sat`, `Unsat`, or `Failed` | Returns `NotSearching`. The state still matches its snapshot. |
| `p cnf 0 0`, unit-only input, and input with an empty clause | Load checks the empty model and the root unit model, and replays an empty-clause refutation for the contradictory input. Load contributes propagation or conflict work to cumulative counts. |
| Four binary sign combinations, positive slice of 1 | One decision triggers two conflicts and one learned unit. The session returns `Unsat` at the limit after replaying `-1 0` and `0` against the original formula. |
| Injected mismatch between the original formula and working clauses | Full assignment fails model checking. The request returns `RejectedModel`, records the decision and disables further search. |

## Reproduce the checks

The Linux copies of the working library, session, session tests and
strategy example matched the corresponding files at implementation
revision [`1b19927e214cfaf3d635e2da3634aa43c72e4abb`](https://github.com/ozanerdem/sattle/commit/1b19927e214cfaf3d635e2da3634aa43c72e4abb)
by SHA-256.

Use the [pinned Rattle compiler](../issue-8/WALKTHROUGH.md#reuse-the-compiler-across-worktrees)
at revision `3237c1496bb7566637d2bacf51c67d8c984d4e56` and set
`DRAT_TRIM` to the [pinned checker executable](../issue-13/WALKTHROUGH.md#build-the-pinned-checker)
at revision `effa1dcce85c878236f8313133dff1a2b766cd7c`. The Bazel and
Python suites ran in Ubuntu 24.04 on Linux `x86_64` under Rosetta with
Bazel 9.3.1. Run source and whitespace checks from the checkout root.

```sh
bazel test --jobs=1 //working:working_test //working:proof_check_test //cnf:cnf_test //rup:rup_test --test_output=errors
bazel run --jobs=1 //examples/strategies:strategies
python3 scripts/check_readme.py --write
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
```

All four Bazel targets passed. The working-engine target ran 23 tests,
including all six session tests. The example printed
`Strategy examples passed` with both Rattle and the Rust compatibility
build. README generation and validation succeeded. All nine Python
tests passed with the pinned checker. The diff passed the whitespace
check.

## Proof boundary

The session and working-engine tests run with proofs disabled. The model
and RUP checker theorems cover decoded candidates. These tests exercise
how the session reaches a boundary, counts work and retains checked
candidates on specific inputs. The standalone checker test replays
working-engine fixtures in a separate process. Host publication through
that checker remains part of the solver CLI work.
