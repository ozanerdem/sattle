# Root conflict refutation checks

The working engine produces a refutation after propagation reports a
conflict at decision level zero. It replays the learned additions and a
final empty clause against the original formula before returning the
trace. [Issue #15](https://github.com/ozanerdem/sattle/issues/15) ·
[Approved plan v1](https://github.com/ozanerdem/sattle/issues/15#issuecomment-7904354681) ·
[Walkthrough](WALKTHROUGH.md)

README updated — Current status describes the engine's ordered proof and replay against the original formula. The working and standalone checker tests verify both claims.

## Fixture results

Each trace line ends in `0`. A line containing only `0` adds the empty
clause. The integration test supplies the same input file to the fixture
driver and to the standalone checker.

| Fixture | Engine trace and standalone checker result |
| --- | --- |
| Input with one empty clause | Loading reports a conflict. The trace is `0`. Checker exits 0. |
| Input with contradictory units `1` and `-1` | Loading reports a conflict. The trace is `0`. Checker exits 0. |
| Four binary clauses over variables 1 and 2 | Deciding `1` triggers learning of `-1`. Propagating that unit reports a root conflict. The trace is `-1 0` followed by `0`. Checker exits 0. |
| Same binary input with the learned unit removed from the trace | Checker exits 1 and prints `certificate rejected`. |
| Same binary input with the decision omitted in the driver | Driver exits 1 with `could not produce refutation` and leaves stdout empty. |

The engine tests also exercise the original DIMACS formula with a
repeated literal and a tautological clause. In the test with two
backjumps, decisions `1` and `2` produce additions `-2 -1 0`, `-1 0`,
and `0` in that order. Assuming `1` in the original formula forces no
assignment, so the second addition uses the first to force `-2` and
reach a contradiction. The tests also exercise finalization before
propagation, above root, and against a satisfiable input. The last case
rejects replay and a retry with the original formula succeeds twice.

## Reproduce the checks

The verification snapshot matches implementation commit
[`6b372989e51e743745872f6d8e0d0f1a86f35d7d`](https://github.com/ozanerdem/sattle/commit/6b372989e51e743745872f6d8e0d0f1a86f35d7d).
The guest source files matched the worktree's SHA-256 digests.

Use the [pinned Linux toolchain](../issue-8/WALKTHROUGH.md#reuse-the-compiler-across-worktrees)
and the [pinned DRAT-trim build](../issue-13/WALKTHROUGH.md#build-the-pinned-checker).
The verification environment was Ubuntu 24.04 on Linux `x86_64` with
Rosetta in a Lima VM. Bazel 9.3.1 ran with one job on a VM with two CPUs,
10 GiB of RAM, and 16 GiB of swap. The compiler was from Rattle revision
`3237c1496bb7566637d2bacf51c67d8c984d4e56` with SHA-256
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.
DRAT-trim was built at `effa1dcce85c878236f8313133dff1a2b766cd7c`.

Run the Bazel and Python commands from the repository root in the guest.
Set `DRAT_TRIM` to the path of the built executable. Run the Git check
from the host worktree.

```sh
bazel build --jobs=1 //certificate:verified
bazel test --jobs=1 //working:working_test //working:proof_check_test //rup:rup_test //dimacs:dimacs_test //cnf:cnf_test //certificate:check_test --test_output=errors
bazel run --jobs=1 //examples/strategies:strategies
bazel run --jobs=1 //working:proof_fixture -- "$PWD/working/tests/fixtures/four-binary.cnf" 1 > /tmp/sattle-issue-15-four-binary.rup
python3 scripts/check_refutation.py --drat-trim "$DRAT_TRIM" working/tests/fixtures/four-binary.cnf /tmp/sattle-issue-15-four-binary.rup
python3 scripts/check_readme.py --write
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
```

| Check | Result |
| --- | --- |
| Certificate proof build | Passed. Rattle checked the CNF and RUP library contracts, theorems, and typing. AnTT queued some internal jobs while checking the core library under memory pressure. |
| Six Bazel test targets | Passed, including the working engine and the separate-process proof test. |
| Strategy example | Printed `Strategy examples passed` and exited 0. |
| External replay | The fixture driver emitted `-1 0` and `0`. DRAT-trim reported `s VERIFIED` and exited 0. |
| Repository checks | README generation and validation passed without snippet changes. All nine Python tests passed with the pinned checker. The diff passed the whitespace check. |

## Limits

The standalone checker runs in a separate process using the same RUP
library. DRAT-trim gives a second implementation's verdict for the
four-clause trace. The Rattle theorem establishes soundness of accepted
decoded refutations. The engine, conversion and fixture driver run in
unproved mode. The finalizer allocates space for the decoded formula,
trace and slice views. It reserves one slot for each learned clause and
one for the empty clause before filling the trace. The checker allocates
partial assignments. The finalizer reports allocation errors. The fixture runs
exercise call-order and replay errors. Forced allocation failure and
native stack use on larger inputs remain untested.
