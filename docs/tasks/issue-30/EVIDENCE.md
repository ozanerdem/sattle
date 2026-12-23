# Session preprocessing evidence

The [approved plan](https://github.com/ozanerdem/sattle/issues/30#issuecomment-7979325881)
starts at Sattle revision `8f8ea888f1f0e8243192bdc4a076f8e7f0941006`.
The Linux snapshot matched the 11 changed files used in verification
at implementation revision `9779180ac7c8b1cbba59ff545e02dc1082d25b1e`
by SHA-256.

## Reproduce the checks

Use the [Linux amd64 Docker environment](../issue-8/WALKTHROUGH.md#reuse-the-compiler-across-worktrees).
The guest used Bazel 9.3.1 on Ubuntu 24.04.5 LTS under Rosetta. The pinned Rattle
revision is `3237c1496bb7566637d2bacf51c67d8c984d4e56`, and the
compiler SHA-256 is
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.
Set `DRAT_TRIM` to the [standalone DRAT-trim executable](../issue-13/WALKTHROUGH.md#build-the-pinned-checker)
to include the four external Python cases. The executable used here
had SHA-256 `5e6196843591ec5e8ca49894d916dcaa60acca85d20a3257ac2ac809c0c98f1b`.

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

Numbers denote DIMACS variables. A minus sign negates a variable.

| Input | Check |
| --- | --- |
| `(1 2), (1 -2), (-1 2)` | One attempt adds `(2)` and root propagation assigns `1`. The pass concludes SAT on the last host request without a decision. The same negative-first policy with a one-decision slice also concludes SAT without preprocessing. Each model is checked against the input. |
| `(1 2), (1 -2), (-1 3), (-1 -3)` | One attempt adds `(2)` and root propagation conflicts. The pass concludes UNSAT on the last request. The standalone Sattle checker verifies `2 0` followed by `0` and independently verifies the trace from negative-first search alone. |
| `(1 2 3), (1 2 -3), (4)` | Two attempts add nothing. Three attempts add `(1 2)`. A decision of `-1` then forces `2` with the new clause as its reason. Restart retains the new clause and the original root assignment. A pass that uses the last request on this unresolved formula ends in UNKNOWN. |

The session tests compare complete snapshots around rejected calls,
including the trail, database, watches, candidates, counters and
preprocessing window. They cover zero budget, a rejected search before
preprocessing, repeated calls, calls after an accepted search above
root or after conflict analysis returns to root, calls after restart,
and calls after terminal outcomes.

## Observed results

| Check | Result |
| --- | --- |
| `//working:working_test` | Passed. The preprocessing tests observed the expected attempt and addition counts, terminal outcomes, request accounting and restart behavior. |
| `//working:proof_check_test` | Passed. The standalone checker accepted both refutations on the original input. The preprocessed case emitted `2 0` followed by `0`. |
| `//working:two_variable_certification_test` | Passed. All 512 runs across both default policies and 256 formulas matched their truth tables and passed certificate checking. |
| `//:sattle_cli_test` | Passed the existing CLI, certificate and error checks. |
| `//examples/strategies:strategies` | Printed `Strategy examples passed` with the pinned Rattle compiler. The Rust compatibility run printed the same result. |
| README, Python and whitespace | The generated regions matched, all nine Python tests passed with DRAT-trim, and `git diff --check` passed. |

## Proof boundary

The existing [RUP soundness theorem](../issue-24/WALKTHROUGH.md) applies
to accepted refutations over decoded formulas. The session and the
vivification pass run in unproved mode. The fixtures check call order,
state retention and model or certificate validity on the tested
inputs. They exercise no allocation failure.

README updated — How to write a strategy, Combine preprocessing and inprocessing, and Current status describe the strategy request and its phase. The README validator checks generated snippets, the example exercises the policy with scripted responses, and the native session fixtures exercise the working API.
