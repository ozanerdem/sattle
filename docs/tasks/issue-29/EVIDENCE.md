# Root vivification evidence

The [approved plan](https://github.com/ozanerdem/sattle/issues/29#issuecomment-7974266638)
starts from Sattle revision `522780bf46a0c2ed1c76330570497be919722368`.
The tested implementation and fixtures match Sattle revision
`5e1b0023df375529613e0250f3f5dce37bc0b57c`. The guest snapshot matched
the worktree's `working/` files by SHA-256.

The Bazel checks used Bazel 9.3.1 in Ubuntu 24.04.5 on Linux amd64
under Rosetta. Rattle revision `3237c1496bb7566637d2bacf51c67d8c984d4e56`
provided the compiler, whose SHA-256 was
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.

## Reproduce the checks

Use the [Linux amd64 Docker environment](../issue-8/WALKTHROUGH.md#reuse-the-compiler-across-worktrees).
Run the Python suite with `DRAT_TRIM` set to the
[pinned DRAT-trim executable](../issue-13/WALKTHROUGH.md#build-the-pinned-checker)
to include its four external checker cases.

```sh
bazel test --jobs=1 //working:working_test //working:proof_check_test \
  //working:two_variable_certification_test //:sattle_cli_test --test_output=errors
bazel run --jobs=1 //examples/strategies:strategies
python3 scripts/check_readme.py --write
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
```

## Fixtures

Numbers denote DIMACS variables. A minus sign negates the variable.

| Input clauses | Expected result |
| --- | --- |
| `(1 2 3), (1 2 -3), (4)` | A budget of two records two unsuccessful checks. With a budget of three, the third check adds `(1 2)`. A subsequent decision of `-1` forces `2` with the new clause as its reason. Undo retains the original root reason for `4`. |
| `(1 2 3), (2 1 -3), (2 1)` | The pass skips the existing `(2 1)` in either literal order, makes six checks and adds no clauses. With the last input clause removed, it adds `(1 2)` once and makes five checks. |
| `(1 2 3 4), (1 2 3 -4), (-1)` | After four checks the new `(1 2 3)` watches `2` and `3` because `1` was already false. A later decision of `-2` forces `3` with that clause as its reason. |
| `(1 2), (1 -2), (-1 3), (4)` | The second and last check adds the unit `(1)`. Propagation also assigns `3` before the pass reports the exhausted budget. |
| `(1 2 3), (1 2 -3), (-1)` | The third check adds `(1 2)`. Because `1` is already false, the new binary clause forces `2` at root before the pass returns. |
| `(1 2), (1 -2), (-1 3), (-1 -3)` | The first check adds `(2)`. Root propagation conflicts and the producer emits `2 0` followed by `0`. The standalone certificate checker must accept this trace. |
| `(1 2), (1 -2)` | A zero budget or a call above root is rejected. After conflict learning jumps to root, the pending implication must be propagated before vivification is allowed. |

The [engine tests](../../../working/src/tests.rt) compare the original
and augmented formulas for every assignment on the addition fixtures.
They replay each addition under its negated literals using a full clause
scan over the original clauses and the earlier additions. The
[process test](../../../working/tests/proof_check_test.sh) also checks
the complete refutation against the original DIMACS input.

## Observed results

| Check | Result |
| --- | --- |
| `//working:working_test` | Passed. The fixtures matched the expected attempt counts, preserved the original clauses and root reasons, propagated through new watches, and replayed the RUP additions in order. |
| `//working:proof_check_test` | Passed. The producer emitted `2 0` then `0` for the new root-conflict fixture, and the standalone checker accepted the refutation. |
| `//working:two_variable_certification_test` | Passed. Both strategies agreed with the truth table and produced accepted certificates for all 256 two-variable formulas. |
| `//:sattle_cli_test` | Passed. The existing CLI result, certificate and error cases passed. |
| `//examples/strategies:strategies` | Printed `Strategy examples passed`. |
| README, Python and whitespace | The README synchronization and diff checks passed. All nine Python tests passed with DRAT-trim at revision `effa1dcce85c878236f8313133dff1a2b766cd7c`. |

## Proof boundary

The existing [RUP soundness theorem](../issue-24/WALKTHROUGH.md) applies
to accepted refutations over decoded formulas. The engine fixtures check
proof order, propagation, state retention and model preservation for the
tested inputs. The working engine runs in unproved mode.

README updated — Current status and Combine preprocessing and inprocessing document the internal engine pass and the planned strategy methods. The engine fixtures exercise the pass, while the existing CLI regression tests and strategy example exercise their documented behavior.
