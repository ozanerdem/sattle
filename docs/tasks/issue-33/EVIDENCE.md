# Inprocessing schedule evidence

The [approved plan](https://github.com/ozanerdem/sattle/issues/33#issuecomment-8080272308)
starts at `308e126a8c43d5b824f2a574a5f25a2a4819802e`. The implementation,
fixtures, walkthrough and recorded trace are in
`505b0587663880051750b5be89c1f603b040c8d4`.

## Reproduce the checks

Use the [Linux amd64 Docker environment](../issue-8/WALKTHROUGH.md#reuse-the-compiler-across-worktrees).
For this run, Bazel 9.3.1 used the Rattle compiler from the previous
inprocessing verification in an isolated Ubuntu 24.04 guest snapshot
under Rosetta. The pinned Rattle source revision is
`3237c1496bb7566637d2bacf51c67d8c984d4e56`. The SHA-256 of the compiler
was `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.
The 149 tracked files other than the Rattle submodule matched the guest
snapshot by SHA-256 before and after the final run. The ordered manifest had SHA-256
`c09d85550f119f596b6546b52efa98ef4f2aa546d9160a57fe60151fc793bf0c`.

Set `DRAT_TRIM` to the [pinned executable](../issue-13/WALKTHROUGH.md#build-the-pinned-checker).
The executable had SHA-256
`5e6196843591ec5e8ca49894d916dcaa60acca85d20a3257ac2ac809c0c98f1b`.

```sh
bazel test --jobs=1 //working:working_test //working:proof_check_test \
  //working:two_variable_certification_test //working:inprocessing_schedule_test \
  //:sattle_cli_test --nocache_test_results --test_strategy=standalone \
  --test_env=DRAT_TRIM --test_output=all
bazel run --jobs=1 //examples/strategies:strategies
python3 scripts/check_readme.py --write
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
```

## Verification results

| Check | Result |
| --- | --- |
| `//working:working_test` | Passed all 57 native tests, including the two new real-session strategy tests. |
| `//working:inprocessing_schedule_test` | Passed all six pairs and deterministic replays. Its transcript matched the recorded trace. |
| `//working:proof_check_test` | Passed, including the mixed search and inprocessing refutation. |
| `//working:two_variable_certification_test` | Passed all 512 runs against truth tables and the standalone checker. Both existing policies produced 95 SAT, 161 UNSAT and zero UNKNOWN results. |
| `//:sattle_cli_test` | Passed with independent DRAT-trim replay enabled. |
| `//examples/strategies:strategies` | Printed `Strategy examples passed` with the pinned Rattle compiler and the local Rust-compatible copy. |
| README, Python and whitespace | Generated regions matched, all nine Python tests passed with DRAT-trim, and `git diff --check` passed. |

After this run, the policy documentation and README were updated to
explain the need for a finite host request limit when using the fixed
schedule. No executable statements changed in that documentation edit.

## Matched comparison

**Mode 0 (Explore).** The experiment checks whether the two strategies
can express different inprocessing schedules with the same session
methods. The test runs each policy twice from a fresh load of the same
input and compares both the trace and the emitted certificate byte for
byte. The deterministic engine uses positive decisions with no explicit
first literal. There is no random seed parameter. The fixture settings
were chosen before the paired runs. All cases use eight attempts per
pass and the fixed policy triggers every two completed search slices.
Both policies charge one host request each for search, restart and a pass.

All four inputs are under [working/tests/fixtures](../../../working/tests/fixtures).
The [full request transcript](TRACE.txt) records the deltas in decisions,
propagations, conflicts and learned clauses, actual pass attempts and
additions, before/after levels and resulting status. The table gives the
terminal status and number of requests by type for each arm.

| Input | Host limit | Decisions per slice | Fixed: searches / restarts / passes | Conflict-triggered: searches / restarts / passes |
| --- | ---: | ---: | --- | --- |
| `inprocessing-sat.cnf` | 64 | 1 | SAT, 2 / 0 / 0 | SAT, 1 / 0 / 1 |
| `inprocessing-conflict.cnf` | 64 | 1 | UNSAT, 2 / 1 / 1 | UNSAT, 1 / 0 / 1 |
| `inprocessing-sat.cnf` | 2 | 1 | SAT, 2 / 0 / 0 | SAT, 1 / 0 / 1 |
| `inprocessing-noop.cnf` | 8 | 1 | UNKNOWN, 4 / 2 / 2 | SAT, 3 / 0 / 0 |
| `inprocessing-noop.cnf` | 3 | 1 | UNKNOWN, 2 / 1 / 0 | SAT, 3 / 0 / 0 |
| `inprocessing-above-root.cnf` | 64 | 2 | SAT, 4 / 1 / 1 | SAT, 3 / 1 / 1 |

All 12 primary runs and their 12 replays returned the expected status.
Four of the six pairs reached a conclusion in both arms. The fixed arm
produced three SAT models, one refutation and two UNKNOWN results. The
conflict-triggered arm produced five SAT models and one refutation.
The standalone checker accepted all ten completed primary certificates.
Both primary refutations passed the pinned DRAT-trim wrapper. The test
also compared the verdicts with exhaustive truth tables. Replayed
certificates were byte-identical to the checked primary certificates.
UNKNOWN output contained only the verdict line.

The no-addition fixture shows that both passes in the eight-request fixed
run checked two candidates and added none. After the first pass, another
search began. With a three-request limit, the restart ended the run before
the policy could request a pass. For the SAT fixture with limit two, the
conflict-triggered pass checked eight candidates, added three clauses and
completed the model on the last call. The fixed policy's second search
also completed a model on the last call. In the above-root conflict
fixture, both policies restarted and performed an unproductive pass before
resuming search. The different work counts describe observed request
behavior on these fixtures. Runtime and general performance are unmeasured.

## Proof boundary

The working engine and strategies run in unproved mode. The abstract
session theorem assumes the engine implements its transition and
certificate contracts. These fixtures verify concrete transitions and
conclusions on the chosen inputs; a proof of the implementation's
conformance to the abstract rules remains future work.

README updated — How to write a strategy, Combine preprocessing and inprocessing, and Current status describe both schedules and the paired evidence. The generated snippet validator, native scripted examples and real-session tests verify the description.
