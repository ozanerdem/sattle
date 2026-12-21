# First-UIP learning verification

The working engine learns from non-root conflicts. It checks each
candidate by reverse unit propagation against the preceding working
clauses, then undoes decisions, adds the clause and enqueues its
assertion. [Issue #14](https://github.com/ozanerdem/sattle/issues/14) ·
[Approved plan v1](https://github.com/ozanerdem/sattle/issues/14#issuecomment-7894540239) ·
[Walkthrough](WALKTHROUGH.md)

README updated — Current status records first-UIP learning, checking each addition, and retaining clauses across undo. The working-library tests verify those operations.

## Fixtures and assertions

| Clauses and decisions | Expected result |
| --- | --- |
| `(-1 2) (-1 -2) (1 3)`, try `1` first | Conflict in `(-1 -2)`. Learn `(-1)`, jump to root, assert `-1`, and propagate `3`. Variable 2 is still free. After choosing `2`, the original model checker accepts `(-1, 3, 2)`. |
| Same clauses, try `-1` first | Propagate `3` without a conflict. After choosing `2`, the original model checker accepts the same model. |
| `(-3 4) (-1 -3 -4) (3 5)`, decide `1, 2, 3` | Learn `(-3 -1)` and jump from level three to level one. The retained trail is `1, -3` with `-3` pending and its reason set to the new clause. After propagating `5`, undo to root and decide `3`. The retained learned clause implies `-1`. |
| `(-1 2) (-2 3) (-2 4) (-3 -4 5) (-3 -4 -5)`, decide `1` | Resolve through variables 5, 4 and 3. At the first UIP, variable 2 still has a reason, but its negation is the only conflict-level literal left. Learn `(-2)`, jump to root and propagate `-1`. |
| `(-3 4) (-1 -3 -4) (3 5) (-3 1 6) (-3 1 -6)`, decide `1, 3`, undo to root after learning, then decide `3` | The first learned clause `(-3 -1)` becomes the reason for `-1` on the second branch. Resolve through that reason and learn `(-3)` at root. Both clause IDs remain live. |
| `(-5 6) (-1 -2 -5 -6)`, decide `1, 2, 3, 5` | Learn `(-5 -2 -1)` and jump to level two. The initial watches are `-5` and `-2`. Undo level two with the assertion still pending, then decide `5`. The learned watch forces `-2`. |
| Four binary clauses over variables 1 and 2, decide `1` | Learn `(-1)` and propagate to a root conflict. A call to learn again returns a root-conflict error and preserves the state. |

A call to learn with a decision still waiting for propagation returns
`NoConflict` and preserves the pending entry. The assertions check
entailment on every assignment of the selected satisfiable fixtures
separately from the tests for jump levels, pending assertions and
reasons. The model oracle evaluates the original clauses.

The single-addition test starts with
`(1 2) (1 -2) (-1 2) (-1 -2) (3 4)`. The checker rejects `(3)` because
assuming `-3` merely forces `4`. It accepts `(1)` because assuming
`-1` forces both signs of variable 2. After adding `(1)`, the next
check of `(3)` reaches a conflict and succeeds.

## Reproduce the checks

The verification snapshot contains
[`26cdc14ac21d416a60877afe405defce2a94e9f7`](https://github.com/ozanerdem/sattle/commit/26cdc14ac21d416a60877afe405defce2a94e9f7).
The Rattle runs used Bazel 9.3.1 in Ubuntu 24.04 on Linux
`x86_64` with AVX2 under Lima and Rosetta. The VM had two CPUs,
10 GiB of RAM, 16 GiB of swap and an 80 GiB virtual disk. The compiler
came from the read-only volume for pinned revision
`3237c1496bb7566637d2bacf51c67d8c984d4e56`. Its SHA-256 was
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.

From the repository root in the [Linux Rattle environment](../issue-8/WALKTHROUGH.md#reuse-the-compiler-across-worktrees), run the Bazel checks.

```sh
bazel build --jobs=1 //certificate:verified
bazel test --jobs=1 //working:working_test //rup:rup_test //dimacs:dimacs_test //cnf:cnf_test //certificate:check_test --test_output=errors
bazel run --jobs=1 //examples/strategies:strategies
```

From the repository root, set `DRAT_TRIM` to the executable from the
[pinned checker build](../issue-13/WALKTHROUGH.md#build-the-pinned-checker)
and run the repository checks.

```sh
python3 scripts/check_readme.py --write
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
```

## Observed results

| Check | Result |
| --- | --- |
| Certificate proof build | Passed. Rattle checked the RUP contracts, the library theorem and its test-bearing variant. |
| Five Bazel test targets | All passed. The working harness logged 14 passing tests and the RUP harness logged four. The final invocation ran the revised RUP fixture and reused the successful results for the other four targets. |
| Strategy example | Printed `Strategy examples passed` and exited zero. |
| README generation and validation | Passed. The generated example regions required no edits. |
| Python and whitespace checks | All nine tests passed with the pinned external checker, and `git diff --check` passed. |

The first proof build exhausted the 60 GiB VM disk while writing the
core theorem. The VM disk grew to 80 GiB before the retry. Rattle also
needed the ordered-addition test to express its six clauses as a
fixed-size array so it could prove the slice bounds. The final proof
build and runtime tests passed with that fixture.

## Proof and resource limits

The checker theorem covers entailment of a decoded candidate by the
preceding decoded database. The working engine and runtime harness use
`proved = False`. Their fixture evidence covers the resolution order,
backjump, assertion, and watch retention. General proofs of resolution
and the mutable invariants belong to Level 2.

Each learning call builds a decoded copy of the preceding clauses and
runs RUP from fresh assumptions. The scan starts over after each unit
deduction, and each fact lookup scans the facts already assigned. As a
result, learned database size and the number of deductions both affect
checker cost. The reported workspace error covers allocation of the
checker facts vector. The solver and adapter use ordinary allocating
collections. Large-input runtime, memory and stack usage remain
unmeasured.
