# Increasing-interval inprocessing evidence

The [approved execution plan](https://github.com/ozanerdem/sattle/issues/58#issuecomment-8082666338)
starts at `70dbadd3baf5263de5ed9edd98f0916492a45283`. The experiment
harness and extended SAT fixture are in
`db6af84715d907e71b02584449849be48d64ba87`.

## Reproduce the comparison

**Mode 0 (Explore).** The question is whether increasing the search
interval after a pass adds nothing lets search make progress while
retaining opportunities to simplify. The candidate begins at two slices,
doubles the interval up to 64 after zero additions and uses two again
after a productive pass. Compare it with the fixed strategy from #33 and
a search-only strategy. Every arm uses positive decisions, no explicit
first literal and a fresh load of the same input. The engine is
deterministic and has no seed parameter. The two inprocessing policies
both use eight attempts per pass.

The four source fixtures and six original configurations come from
[issue #33](../issue-33/EVIDENCE.md). The comparison also includes the
no-addition fixture with a limit of 64 requests and the
[extended SAT fixture](../../../working/tests/fixtures/inprocessing-sat-extended.cnf),
which changes the declared variable count in `inprocessing-sat.cnf`
from four to eight while retaining its clauses. The additional variables
give the strategies more opportunities to request a pass before
completing a total model. The fixtures are development inputs.

Use the [pinned Linux amd64 environment](../issue-8/WALKTHROUGH.md#reuse-the-compiler-across-worktrees)
and the [external checker](../issue-13/WALKTHROUGH.md#build-the-pinned-checker).
The isolated Ubuntu 24.04 guest snapshot reuses the compiler from issue
#33 under Rosetta. The pinned Rattle revision is
`3237c1496bb7566637d2bacf51c67d8c984d4e56`. Its executable SHA-256 is
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.
The pinned DRAT-trim executable's SHA-256 is
`5e6196843591ec5e8ca49894d916dcaa60acca85d20a3257ac2ac809c0c98f1b`.
All 152 tracked regular files at the experiment revision matched the
Linux snapshot before the run. The ordered SHA-256 manifest has hash
`24a6a4fc2306a1d0cfb603fc542ab8255a5556f84d5193fddf03fd9a27be8348`.

The one-core shared scheduler lease was starved for 21 minutes by
subsequent exclusive leases and cancelled before the guest command
started. The retry used the host scheduler's exclusive lease with Bazel
`--jobs=1`. The research compares deterministic work counts.

```sh
bazel build --jobs=1 //working:session_candidate //certificate:check
bazel test --jobs=1 //working:working_test //working:proof_check_test \
  //working:two_variable_certification_test //working:inprocessing_schedule_test \
  //:sattle_cli_test --nocache_test_results --test_strategy=standalone \
  --test_env=DRAT_TRIM --test_output=all
bazel test --jobs=1 //working:inprocessing_interval_test \
  --nocache_test_results --test_strategy=standalone --test_env=DRAT_TRIM \
  --test_timeout=1800 --test_output=all
bazel run --jobs=1 //examples/strategies:strategies
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
```

Bazel 9.3.1 ran the native checks. The experiment completed in the
30-minute bound. Its source manifest matched the guest again after the
checks. The linked test transcript omits Bazel's three-line log header
and strips trailing whitespace from output lines. The unmodified native
log had SHA-256
`df3deaebf362e214c3f28151a6eddf96dba2408d92e9c5ec79f1f18c36cbb0ec`.

## Verification results

| Check | Result |
| --- | --- |
| `//working:session_candidate`, `//certificate:check` | Native build passed. |
| `//working:working_test` | All 57 native tests passed. |
| `//working:proof_check_test` | Passed. |
| `//working:two_variable_certification_test` | All 512 runs matched truth tables and certificate checks. Both prior policies produced 95 SAT, 161 UNSAT and zero UNKNOWN results. |
| `//working:inprocessing_schedule_test` | All six matched pairs and replays passed, including certificate checks. |
| `//:sattle_cli_test` | Passed with independent DRAT-trim replay enabled. |
| `//working:inprocessing_interval_test` | Passed the focused doubling, cap and reset check, plus all eight matched configurations and deterministic replays. |
| `//examples/strategies:strategies` | Printed `Strategy examples passed`. |
| README, Python and whitespace | Native README check passed, all nine Python tests passed, and `git diff --check` passed. On the final documentation edit, the macOS README and Python checks passed with four external-checker tests skipped because the Linux DRAT-trim executable is unavailable on the host. |

## Verify the review fixes

Independent correctness and maintainability review found that the new
experiment would be selected by wildcard Bazel test patterns even when
`DRAT_TRIM` was unavailable. It also identified the success exit after a
partial experiment. Revision `c8ad5ea819ef2e988455eaed11f26f453717b7b0`
marks the research target `manual` and raises a timeout error after
reporting partial and unreached runs. The matrix, fixture settings and
policy implementations are unchanged.

An isolated test of the Python driver used a temporary executable that
returns success for `--check-increasing-interval`, prints partial stdout
and stderr for a solver invocation, and sleeps for ten seconds. The
execution budget was overridden to two seconds. The driver killed the
process group, retained both output streams, listed one timed-out
primary and the remaining 47 attempts as unreached, and raised
`TimeoutError` after printing the counts. The check ran with
`python3 -B` on the macOS host and used no native solver or checker.

Repeat the native wildcard and explicit experiment checks inside the
same isolated Linux environment, with the review revision's files. Use
the same scheduler lease and pinned `DRAT_TRIM` as above.

```sh
bazel test --jobs=1 //working:all --build_tests_only \
  --test_env=DRAT_TRIM= --nocache_test_results --test_strategy=standalone \
  --test_output=errors
bazel test --jobs=1 //working:inprocessing_interval_test \
  --nocache_test_results --test_strategy=standalone --test_env=DRAT_TRIM \
  --test_timeout=1800 --test_output=all
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
```

All four wildcard-selected working tests passed with `DRAT_TRIM` empty.
The explicit interval target then passed all 24 primary and 24 replay
runs with independent certificate checks enabled. Every candidate,
trace, checker exit and summary matched the first run. The only
differences in text output were DRAT-trim's diagnostic verification
times. The [review transcript](REVIEW-TRACE.txt) records this second
comparison, and the raw native log had SHA-256
`e4f13daf606aecba27d3b07dbc33f763f55e7df57297a3553c4e35e475564e90`.
Both the README check and nine Python tests passed. All 155 tracked
regular files at the review revision matched the guest before and after
the rerun. Their ordered SHA-256 manifest had hash
`b7e0bc4c7106c1eea94759d4298d0adb8a2cfedefd5b94c046cf2ad45b129634`.

## Matched results

The [full transcript](TRACE.txt) contains all 24 primary runs and 24
replays, their raw candidates, request traces, exit codes and checker
outputs. All six fixed primary traces using #33's configurations matched
its [recorded trace](../issue-33/TRACE.txt) row for row. The primary and
replay certificate and trace bytes matched for all 24 configuration-policy combinations. In each group of 24, 16 returned SAT, three returned UNSAT
and five returned UNKNOWN at their host request limit. No runs failed or timed out, and every planned run started. The standalone checker independently
accepted all 38 completed certificates, including replays, and all six
refutations passed the pinned external RUP check. Every completed verdict
agreed with an exhaustive truth table.

| Policy | Primary SAT | Primary UNSAT | Primary UNKNOWN | Primary total |
| --- | ---: | ---: | ---: | ---: |
| Fixed | 3 | 1 | 4 | 8 |
| Increasing | 6 | 1 | 1 | 8 |
| Search only | 7 | 1 | 0 | 8 |

The per-run table below uses abbreviated filenames from
`working/tests/fixtures/inprocessing-*.cnf`. `Calls` lists search,
explicit restart and pass counts in that order. `Work` lists decisions,
propagations, conflicts, learned clauses, actual pass attempts and
additions. Pass attempts and additions are zero for the search-only
policy. The `Calls` column counts host requests. Each pass can
perform multiple attempts within one request. The columns are separate
measurements with different meanings.

| Fixture | Limit | Slice | Policy | Result | Calls | Work |
| --- | ---: | ---: | --- | --- | --- | --- |
| `sat.cnf` | 64 | 1 | Fixed | SAT | 2/0/0 | 2/4/1/1/0/0 |
| `sat.cnf` | 64 | 1 | Increasing | SAT | 2/0/0 | 2/4/1/1/0/0 |
| `sat.cnf` | 64 | 1 | Search only | SAT | 2/0/0 | 2/4/1/1/0/0 |
| `conflict.cnf` | 64 | 1 | Fixed | UNSAT | 2/1/1 | 2/3/2/1/3/1 |
| `conflict.cnf` | 64 | 1 | Increasing | UNSAT | 2/1/1 | 2/3/2/1/3/1 |
| `conflict.cnf` | 64 | 1 | Search only | UNSAT | 3/0/0 | 3/2/3/2/0/0 |
| `noop.cnf` | 64 | 1 | Fixed | UNKNOWN | 32/16/16 | 32/32/0/0/32/0 |
| `noop.cnf` | 64 | 1 | Increasing | SAT | 5/1/1 | 5/5/0/0/2/0 |
| `noop.cnf` | 64 | 1 | Search only | SAT | 3/0/0 | 3/3/0/0/0/0 |
| `above-root.cnf` | 64 | 2 | Fixed | SAT | 4/1/1 | 8/9/1/1/6/0 |
| `above-root.cnf` | 64 | 2 | Increasing | SAT | 4/1/1 | 8/9/1/1/6/0 |
| `above-root.cnf` | 64 | 2 | Search only | SAT | 3/0/0 | 5/5/1/1/0/0 |
| `sat.cnf` | 2 | 1 | Fixed | SAT | 2/0/0 | 2/4/1/1/0/0 |
| `sat.cnf` | 2 | 1 | Increasing | SAT | 2/0/0 | 2/4/1/1/0/0 |
| `sat.cnf` | 2 | 1 | Search only | SAT | 2/0/0 | 2/4/1/1/0/0 |
| `noop.cnf` | 8 | 1 | Fixed | UNKNOWN | 4/2/2 | 4/4/0/0/4/0 |
| `noop.cnf` | 8 | 1 | Increasing | SAT | 5/1/1 | 5/5/0/0/2/0 |
| `noop.cnf` | 8 | 1 | Search only | SAT | 3/0/0 | 3/3/0/0/0/0 |
| `noop.cnf` | 3 | 1 | Fixed | UNKNOWN | 2/1/0 | 2/2/0/0/0/0 |
| `noop.cnf` | 3 | 1 | Increasing | UNKNOWN | 2/1/0 | 2/2/0/0/0/0 |
| `noop.cnf` | 3 | 1 | Search only | SAT | 3/0/0 | 3/3/0/0/0/0 |
| `sat-extended.cnf` | 64 | 1 | Fixed | UNKNOWN | 32/16/16 | 32/36/1/1/128/3 |
| `sat-extended.cnf` | 64 | 1 | Increasing | SAT | 8/2/2 | 8/12/1/1/16/3 |
| `sat-extended.cnf` | 64 | 1 | Search only | SAT | 6/0/0 | 6/8/1/1/0/0 |

## What the comparison establishes

On the no-addition fixture, the fixed policy restarted twice in eight
requests and sixteen times in 64. Both runs returned UNKNOWN. The
increasing policy restarted once and checked two candidates in an
unproductive pass. It then doubled the interval to four, made three
more decisions and reached SAT on its seventh request under both limits.
Search only reached SAT in three requests. At a limit of three, both
inprocessing policies spent their final request restarting before any
pass could occur. Search only reached SAT on its final request.

On the original SAT fixture, all three policies reached SAT after two
searches. Neither inprocessing policy requested a pass. On the extended
SAT fixture, both inprocessing policies added three clauses during the
first pass. The increasing policy then requested a second pass after
another two search slices. That pass added nothing, so the policy
increased the interval to four and completed the model after four
further searches. The fixed policy kept restarting, checked 128
candidates over 16 passes and exhausted its 64 requests with UNKNOWN.
Search only completed SAT after six searches. Both inprocessing policies
also retained a productive pass on the UNSAT fixture. Each added one
clause and concluded UNSAT on the pass. Search only learned an extra
clause and concluded UNSAT after three searches.

Four configurations reached a conclusion in all three arms. Increasing
intervals and search only each concluded on three more configurations,
and search only also concluded on the three-request no-addition case.
Every completed verdict agreed with the other completed verdicts on its
configuration. Increasing intervals eliminated the repeated restart cycle on the
no-addition fixture at limits eight and 64 and on the extended SAT
fixture at limit 64. The
above-root fixture had the same traces for both inprocessing policies.
The candidate reached the doubled interval in the extended SAT fixture,
but the tiny formulas did not exercise the 64-slice cap. The focused
interval check covered doubling through the cap, staying at the cap,
and returning to two after a productive pass. No real trace contained
a productive pass after an earlier interval increase.

## Decision and proof boundary

Retain the candidate for future investigation. It addresses the
specific restart pathology and still finds productive passes. A formal
runtime evaluation is premature. Search only concluded every case and
used at most as many host requests as increasing intervals on all eight.
These are small development formulas with mixed operation costs. A
subsequent exploratory comparison on larger inputs where simplification
has room to affect conflicts and learned clauses could establish whether
there is a candidate worth evaluating formally. A separate no-addition
control with 65 declared variables and clause `1 2` could test whether
repeated restarts persist when the interval reaches its cap. The current data
cannot establish runtime speedup, broad performance or termination.

The working engine and research strategies run in unproved mode. The
abstract session theorem assumes that the engine implements its
transition and certificate contracts. The independent checks verify
concrete certificates and the trace checks exercise the policies on
these inputs. Implementation conformance remains open.

README updated — Combine preprocessing and inprocessing links to the observed increasing-interval result and distinguishes it from the existing library strategies. The generated snippet check and independently checked native traces verify the description. The design's Preprocessing and inprocessing section records the same bounded finding.
