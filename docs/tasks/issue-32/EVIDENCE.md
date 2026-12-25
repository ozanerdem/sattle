# Root inprocessing evidence

The [approved execution plan](https://github.com/ozanerdem/sattle/issues/32#issuecomment-8048211549)
starts from revision `31d99a23d4097c512d69d3e058312c048167fa63`.
The implementation and walkthrough are in revision
`13af41879e70db07b8d2db6c207f4d1df637428f`. Before the verification run,
SHA-256 comparison matched all 142 tracked files other than the Rattle
submodule between that revision and the isolated Linux snapshot. The
SHA-256 of the ordered source manifest was
`9f6a6d607ca27ff5cfc9bc623e4ac5fe80e41ebaed155f4e2095ae05f1f036e2`.

## Reproduce the checks

Use the [Linux amd64 Docker environment](../issue-8/WALKTHROUGH.md#reuse-the-compiler-across-worktrees).
The guest used Bazel 9.3.1 on Ubuntu 24.04.5 LTS under Rosetta. The pinned
Rattle revision is `3237c1496bb7566637d2bacf51c67d8c984d4e56` and the
compiler SHA-256 was
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.
Set `DRAT_TRIM` to the [pinned standalone DRAT-trim executable](../issue-13/WALKTHROUGH.md#build-the-pinned-checker).
The executable used for verification had SHA-256
`5e6196843591ec5e8ca49894d916dcaa60acca85d20a3257ac2ac809c0c98f1b`.

```sh
bazel build --jobs=1 //session_contract:session_contract
bazel test --jobs=1 //working:working_test //working:proof_check_test \
  //working:two_variable_certification_test //:sattle_cli_test \
  --nocache_test_results --test_strategy=standalone --test_env=DRAT_TRIM --test_output=errors
bazel run --jobs=1 //examples/strategies:strategies
python3 scripts/check_readme.py --write
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
```

The runtime commands used a separate Bazel output base for this source
snapshot, and the same 142 source hashes matched again after the run.
The initial uncached abstract proof build was interrupted
when the shared guest approached its disk capacity. The proof target
has no changed inputs since #27. All 24 proof-target source and
configuration files matched the previous proof checkout by SHA-256
before the cached build, and a recursive comparison of the Rattle
source trees found no differences. The SHA-256 of that ordered
proof-input manifest was
`b73fb05f6524deae7d9a9eaec2a5039a6e51fead644d1f20a48b581fc14546ff`.
Bazel completed the proof target on that checkout with 77 action cache
hits. Run the last whitespace check in a Git checkout of the revision.

After building the test fixtures, also replay the mixed refutation
with the external checker.

```sh
bazel-bin/working/proof_fixture working/tests/fixtures/inprocessing-conflict.cnf inprocess > mixed.rup
python3 scripts/check_refutation.py --drat-trim "$DRAT_TRIM" \
  working/tests/fixtures/inprocessing-conflict.cnf mixed.rup
```

## Fixtures and observed outcomes

These clauses use DIMACS signed variables, with a minus sign negating
its variable. Each search request listed below has a decision limit of
one unless stated otherwise.

| Input and requests | Observed result |
| --- | --- |
| `(1 2 3), (1 2 -3), (4)`. Reject inprocessing before search, after a rejected zero-decision search, and after `preprocess(2)`. Search with negative polarity, reject inprocessing above root, restart, reject a zero-attempt request, then inprocess with three attempts. | Every rejection preserved the complete session snapshot. The accepted pass added `(1 2)` and consumed exactly one host request. Preprocessing remained unavailable. |
| `(1 2), (1 -2), (-1 2), (-1 -2)` with three declared variables. Search on `+3` and restart. Privately drive a conflicting `+1` decision through learning, then propagation. | The session rejected a pass while the learned root literal was pending, then rejected it again with a root conflict. Both snapshots were unchanged. These intermediate states are normally settled before any public request returns. |
| `(-1 2), (-1 -2), (3 4 5), (3 4 -5), (6)`. Search on `+1`, search on `-2`, restart, then inprocess with budgets 1, 5 and 100. Search on `-3` and finish with a six-decision slice using negative polarity. | The first pass added nothing, the second added `(3 4)` at ID 6, and the third added nothing. Earlier clauses, their watch positions and root reasons survived. The new binary clause forced `4` when search decided `-3`. The final model passed checking against the original input. |
| `(-1 2), (-1 -2), (1 2), (3 4), (3 -4), (-3 4)` with a two-request host limit. Search on `+1`, then `inprocess(4)` at root. | The final request checked four candidates and added two units. It processed two more trail entries and reported SAT with a checked model. Decision, learned-clause and conflict totals did not change during the pass. |
| [Six-variable refutation fixture](../../../working/tests/fixtures/inprocessing-conflict.cnf), with a four-request limit. Search on `+1`, search on `+6`, restart, then `inprocess(3)`. | The pass checked three candidates and added `4`. It reached a root conflict, reported UNSAT and retained the proof `-1 0`, `4 0`, `0` in that order. The session replayed the proof against the original input. |
| The five-clause fixture above, with a two-request limit. Search on `+1`, then `inprocess(1)`. | The pass made one attempt and no additions, spent the last request and returned UNKNOWN. The snapshot was otherwise unchanged, including the absence of a certificate. |

The tests also exercise rejections after each terminal status, verify
that each non-unit clause has two distinct watch positions and exactly
one matching watch per position, and check trail reasons against the
assignments that preceded them. The strategy callback fixture uses the
public borrow of the session to search, restart, inprocess and resume to
SAT. The existing preprocessing, learning and restart tests still pass.

## Verification results

| Check | Result |
| --- | --- |
| `//session_contract:session_contract` | Passed on the matched proof inputs using the prior proved dependency cache. The interrupted uncached attempt is described above. |
| `//working:working_test` | All 55 tests passed, including the seven new session and strategy cases. |
| `//working:proof_check_test` | Passed. The standalone Sattle checker accepted the mixed refutation against its original input, and the test compared the exact proof order. The external DRAT-trim wrapper independently reported `VERIFIED` for the same trace. |
| `//working:two_variable_certification_test` | All 512 runs agreed with truth tables and passed standalone certificate checking. Each policy produced 95 SAT, 161 UNSAT and zero UNKNOWN results. |
| `//:sattle_cli_test` | Passed with the external replay enabled. The two policies produced checked models and their UNSAT results passed both the standalone Sattle checker and DRAT-trim. |
| `//examples/strategies:strategies` | Printed `Strategy examples passed` with the pinned Rattle compiler. The Rust compatibility run printed the same result. |
| README, Python and whitespace | The generated regions matched, all nine Python tests passed with DRAT-trim, and `git diff --check` passed. |

## Proof boundary

The [abstract session theorem](../issue-27/WALKTHROUGH.md) includes
inprocessing under its engine and certificate obligations. The working
session and vivification pass execute in unproved mode. The fixtures
check concrete state transitions and the validity of the resulting
candidate models or refutations on these inputs. They exercise no
allocation failure. A proof that the concrete engine implements the
abstract transition rules remains future work.

README updated — How to write a strategy, Combine preprocessing and inprocessing, and Current status describe the root-only request after search, repeated passes and the implemented capability. The README snippet validator, scripted strategy example and native strategy callback check the description and interface.
