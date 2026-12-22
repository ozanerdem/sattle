# Restart and stop verification

[Issue #17](https://github.com/ozanerdem/sattle/issues/17) ·
[Approved plan v1](https://github.com/ozanerdem/sattle/issues/17#issuecomment-7936569537) ·
[Walkthrough](WALKTHROUGH.md)

README updated — The search loop, restart explanation and Current status describe the tested restart, UNKNOWN and inspection behavior. The snippet check and strategy example confirm the existing sample signatures and calls.

## Session fixtures

The [session tests](../../../working/src/session/tests.rt) use the public
session methods. The SAT fixture declares eight variables and has six
clauses `(1) (-1 2) (-3 4) (-3 -4) (-4 -5 6) (-4 -5 -6)`. The UNSAT
fixture adds `(7 8) (7 -8) (-7 8) (-7 -8)`.

| Request sequence | Observed result |
| --- | --- |
| Positive decision limits 1, 2 and 1, then restart on either fixture | Two levels are removed. The trail retains `1, 2, -3` with clause reasons and the database retains additions `(-3)` and `(-5 -4)` in order. The cursor is at the end of the trail. There is no pending work, conflict or clause left to propagate. The returned decision, propagation, conflict and learning counts are all zero. Cumulative work stays the same. |
| Resume the SAT fixture with negative decisions | The first decision is `-4`. The original-formula checker accepts the complete model `[1, 2, -3, -4, -5, -6, -7, -8]`. |
| Resume the UNSAT fixture with negative decisions | The session reaches a root conflict. Replay against the original formula accepts the ordered additions `(-3), (-5 -4), (7), ()`. |
| Restart at level zero while searching after learning | Returns `RestartAtRoot`. The full snapshot matches and the next valid search reaches SAT. |
| Stop while searching, at level zero and above it | The session reports UNKNOWN and disables search. The original input, trail, learned clauses and work are preserved. Inspection reports the retained assignments and still handles free and out-of-range variables. |
| Try search, restart and stop after SAT, UNSAT, Failed or UNKNOWN | Each call returns `NotSearching`. Snapshots match across each rejection, including after a second stop. The snapshots cover status, counts, assignments, reasons, cursor, watches, learned clauses, the ordered proof additions and any candidate. |

## Reproduce the checks

The Linux copies of both session source files matched implementation
revision [`2565f67f9044c5e1680b54e68d0f537c5308d19f`](https://github.com/ozanerdem/sattle/commit/2565f67f9044c5e1680b54e68d0f537c5308d19f)
by SHA-256. The checks ran on Ubuntu 24.04.5 `x86_64` under Rosetta
with Bazel 9.3.1. Use the [pinned Rattle toolchain](../issue-8/WALKTHROUGH.md#reuse-the-compiler-across-worktrees)
at `3237c1496bb7566637d2bacf51c67d8c984d4e56`. Set `DRAT_TRIM` to
the [pinned checker](../issue-13/WALKTHROUGH.md#build-the-pinned-checker)
at `effa1dcce85c878236f8313133dff1a2b766cd7c`. Run the checks from
the repository root.

```sh
bazel test --jobs=1 //working:working_test //working:proof_check_test //cnf:cnf_test //rup:rup_test --test_output=errors
bazel run --jobs=1 //examples/strategies:strategies
python3 scripts/check_readme.py --write
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
```

All four Bazel targets passed. The working target ran 27 tests, including
10 session tests. The example printed `Strategy examples passed`. All
nine Python tests passed with the pinned checker. README generation and
validation and the whitespace check succeeded.

## Proof boundary

The tests exercise the transitions and the proof history on the
recorded request sequences with Rattle proofs disabled. The model and
RUP checker theorems cover decoded candidates. The restart refutation is
replayed in the session fixture. The separate process in
`//working:proof_check_test` verifies the existing engine proof fixtures.
