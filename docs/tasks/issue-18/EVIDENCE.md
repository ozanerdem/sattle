# Strategy and request-limit verification

[Issue #18](https://github.com/ozanerdem/sattle/issues/18) ·
[Approved execution plan v1](https://github.com/ozanerdem/sattle/issues/18#issuecomment-7937029618) ·
[Walkthrough](WALKTHROUGH.md)

README updated — The conflict example, strategy API, restart policy and Current status match the engine fixtures. The snippet check and standalone example also pass.

## Requests on the shared formula

The [strategy fixtures](../../../working/src/strategy/tests.rt) use
`(-1 2) (-1 -2) (1 3)`. Both policies start with a slice of one
decision and two allowed requests. Search breaks ties by choosing the
lowest free variable. The effect of the sign choice is visible after
the first request.

| Request | Decisions | Propagations | Conflicts | Learned | Observation |
| --- | ---: | ---: | ---: | ---: | --- |
| Negative `search(1)` | 1 | 2 | 0 | 0 | Searching at level 1. Variable 1 false, variable 2 free, variable 3 true. |
| Negative `search(1)` | 1 | 1 | 0 | 0 | SAT with model `[-1, 3, -2]`. |
| Positive `search(1)` | 1 | 2 | 1 | 1 | Searching at level 0. Learned unit `(-1)`, variable 2 free, variable 3 true. |
| Positive `search(1)` | 1 | 1 | 0 | 0 | SAT with model `[-1, 3, 2]`. |

Neither run requests a restart. The tests check both models against the
original formula. The [session fixture](../../../working/src/session/tests.rt)
also checks the exact learned unit and the retained trail.

## A restart above level zero

Declare five variables with the two clauses `(-1 -2 3) (-1 -2 -3)`.
With three allowed requests, the positive policy takes this path.

| Request | Decisions | Propagations | Conflicts | Learned | Observation |
| --- | ---: | ---: | ---: | ---: | --- |
| Positive `search(2)` | 2 | 2 | 1 | 1 | Searching at level 1 with variable 1 true and variable 2 false. |
| `restart()` | 0 | 0 | 0 | 0 | Searching at level 0 with the assignments cleared. |
| Positive `search(4)` | 4 | 5 | 0 | 0 | SAT at level 4 with model `[1, -2, 3, 4, 5]`, checked against the original clauses. |

With one allowed request, the same policy ends with UNKNOWN at level 1
immediately after search. With two requests, it ends with UNKNOWN at
level 0 immediately after restart. A scripted session verifies the
same request order and checks that doubling a slice above half of
`u64::MAX` saturates at the maximum. The scripted default makes two
negative searches of size 2 even when the first reports an above-root
conflict.

A zero request limit allows root propagation and preserves a root SAT
or UNSAT conclusion. An unfinished load becomes UNKNOWN. A separate
four-clause fixture returns UNSAT on its last allowed search and retains
the refutation. A rejected root restart and zero slice leave later
requests available. The full session snapshot also verifies that invalid
search requests preserve state and the remaining budget. A policy that
returns normally during search leaves the session stopped with UNKNOWN.
A zero-slice error returns to the caller and leaves the session
searching.

## Reproduce the checks

Implementation revision
[`e8b509074accca56db2d24ac02a246c823bc0496`](https://github.com/ozanerdem/sattle/commit/e8b509074accca56db2d24ac02a246c823bc0496).
The changed Rattle files in the Linux test directory matched that
revision's sources by SHA-256. The checks ran with Bazel 9.3.1 under
amd64 Linux in Docker on macOS. Use the [pinned Rattle toolchain](../issue-8/WALKTHROUGH.md#reuse-the-compiler-across-worktrees)
at `3237c1496bb7566637d2bacf51c67d8c984d4e56`. For the Python proof tests,
set `DRAT_TRIM` to the [pinned checker](../issue-13/WALKTHROUGH.md#build-the-pinned-checker)
at `effa1dcce85c878236f8313133dff1a2b766cd7c`. Run from the repository root.

```sh
python3 scripts/check_readme.py --write
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
bazel test --jobs=1 //working:working_test //working:proof_check_test --test_output=errors
bazel run --jobs=1 //examples/strategies:strategies
```

The working suite passed 32 tests. The separate proof target passed its
existing engine fixtures. The Rattle example printed
`Strategy examples passed`, and the Rust-compatible example also passed.
All nine Python tests passed with the pinned checker. README generation,
validation and the whitespace check succeeded.

The working tests use Rattle's unproved build mode and establish the
behavior of the recorded fixtures. The session checks each model
against the original formula and replays each refutation. The
[checker proof](../issue-24/EVIDENCE.md) covers decoded RUP traces.
