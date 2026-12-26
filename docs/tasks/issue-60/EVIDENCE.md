# Larger-formula inprocessing evidence

**Mode 0 (Explore).** Increasing intervals preserved some useful
simplification after an interval increase and reduced some search work.
It concluded seven of eight larger development cases, as did search
only. The fixed strategy concluded one. Search only used fewer host
requests on every case where increasing intervals reached a
certificate-verified conclusion. The 65-variable control also
demonstrated repeated restarts at the cap.

The [approved execution plan](https://github.com/ozanerdem/sattle/issues/60#issuecomment-8086417424)
starts at `9f2554914c566e6432aabf69c4973a9ee8b03f3d`.
The inputs and runner used in the experiment are in
`9b9747b49e1400ef34c6e3056055c96fee574660`. The recorded
[trace](TRACE.txt) contains both attempts for each case and policy.

## Inputs and settings

The [#58 experiment](../issue-58/EVIDENCE.md) supplied all three
test-only policies. Each starts from a fresh load of the same CNF and
uses one positive decision per search slice, with no explicit first
literal. The fixed policy schedules a pass after two slices. The
increasing policy doubles the interval after an unproductive pass up
to 64, and returns to two after a productive pass. Each pass permits
eight attempts. The search-only baseline makes no explicit restart or
simplification requests. The solver is deterministic and has no seed
parameter.

The plan declared these development cases and two cap controls before
execution. Every case is a tracked DIMACS file in
[`inprocessing-larger`](../../../working/tests/fixtures/inprocessing-larger).
The [generator](../../../working/tests/generate_inprocessing_panel.py)
preserves clause order. Its `--check` command reproduced the exact
input bytes with Python 3.9.6 on macOS and 3.12.3 in the guest.
The cases were selected by construction and no cases were replaced.

| Case | Variables | Clauses | Known result | Host requests | Seed |
| --- | ---: | ---: | --- | ---: | ---: |
| blocks-6 | 24 | 36 | SAT | 512 | — |
| planted-24 | 24 | 96 | SAT | 512 | 6024 |
| planted-40 | 40 | 160 | SAT | 512 | 6040 |
| php-5-5 | 25 | 55 | SAT | 512 | — |
| php-4-3 | 12 | 22 | UNSAT | 512 | — |
| php-5-4 | 20 | 45 | UNSAT | 512 | — |
| php-6-5 | 30 | 81 | UNSAT | 512 | — |
| php-7-6 | 42 | 133 | UNSAT | 512 | — |
| cap-64 | 64 | 1 | SAT | 256 | — |
| cap-65 | 65 | 1 | SAT | 256 | — |

For blocks-6, six disjoint copies of `inprocessing-sat.cnf` are
shifted by four variable indices per copy. Each copy has a satisfying
assignment with its local variables 1 false and 2, 3, 4 true. Planted
cases use a fresh Python `random.Random` with the recorded seed to
draw three distinct sorted variable indices and one sign for each.
All-negative and duplicate clauses are rejected, preserving the order
of accepted clauses. The all-positive assignment satisfies them.

In `php-p-h`, variable `i*h+j+1` assigns zero-based pigeon `i`
to hole `j`. Each pigeon has a clause requiring at least one hole,
and every pair of pigeons has a negative binary clause for each hole.
A diagonal assignment witnesses SAT for 5 pigeons and 5 holes.
The remaining formulas have more pigeons than holes and are UNSAT by
the pigeonhole principle. The control formulas contain only
`1 2 0`, satisfied by the all-positive assignment.

## Reproduce the experiment

Use the [pinned Linux amd64 environment](../issue-8/WALKTHROUGH.md#reuse-the-compiler-across-worktrees)
and [external checker](../issue-13/WALKTHROUGH.md#build-the-pinned-checker).
The Ubuntu 24.04 guest uses Rosetta and a separate source snapshot and
Bazel output base from #58. The pinned compiler revision is
`3237c1496bb7566637d2bacf51c67d8c984d4e56`, with executable SHA-256
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.
The external checker is DRAT-trim revision
`effa1dcce85c878236f8313133dff1a2b766cd7c`, executable SHA-256
`5e6196843591ec5e8ca49894d916dcaa60acca85d20a3257ac2ac809c0c98f1b`.
Bazel 9.3.1 ran with one job. All 169 tracked regular files in the
experiment revision matched the guest before the panel, after the panel
and after the regressions. The ordered
SHA-256 manifest has hash
`119c69a737258977ddb58ebb713c4ca1c1136361ae94210e75a779aad14e01fc`.

The native build acquired a one-core shared scheduler lease after
1 minute 35 seconds. The panel acquired an exclusive lease after
3 minutes 26 seconds. The lease was held only while the test ran.
Neither queue delay consumed the driver's execution limit.

```sh
python3 -B working/tests/generate_inprocessing_panel.py --check
bazel build --jobs=1 //working:session_candidate //certificate:check
bazel test --jobs=1 //working:inprocessing_larger_test \
  --nocache_test_results --test_strategy=standalone --test_env=DRAT_TRIM \
  --test_timeout=1800 --test_output=all
```

The policies ran in fixed, increasing, search-only order for each case.
Each primary was immediately followed by a replay. The driver allocated
25 seconds for each attempt including its checkers, subject to a
30-minute overall time limit with 10 seconds reserved for reporting.
Bazel recorded 9.3 seconds for the complete test target. No attempt
reached either elapsed cutoff. The trace records elapsed durations for
each attempt and status separately. These durations are diagnostic,
with no runtime comparison claimed. The trace omits Bazel's three-line
log header and strips trailing whitespace. The raw test log had SHA-256
`c55f21c7c1b9801e2cbb67823c2d133946cd77c8278eb4423c524ea70ea6b29d`.

## Independent checks and matched outcomes

The focused interval doubling, cap and reset check passed before the
comparison. All 30 primary attempts and 30 replays started and finished.
All 30 primary/replay pairs had identical candidate and request trace
bytes. The standalone checker accepted all 36 completed certificates
(22 SAT, 14 UNSAT, including replays). All 14 refutations also passed
the external RUP check against their original CNF. Completed verdicts
matched the known constructions. The 24 remaining attempts returned
UNKNOWN at their exact host request limits with no certificate. No
attempt failed, timed out or remained unreached.

| Panel | Policy | SAT | UNSAT | UNKNOWN | Attempts |
| --- | --- | ---: | ---: | ---: | ---: |
| Development | Fixed | 0 | 1 | 7 | 8 |
| Development | Increasing | 4 | 3 | 1 | 8 |
| Development | Search only | 4 | 3 | 1 | 8 |
| Cap controls | Fixed | 0 | 0 | 2 | 2 |
| Cap controls | Increasing | 1 | 0 | 1 | 2 |
| Cap controls | Search only | 2 | 0 | 0 | 2 |

All ten matched triples of primary attempts finished, including UNKNOWN.
Among the eight development cases, increasing and search only reached
the same verified verdict on seven and both exhausted the request
limit on one. Fixed and increasing both concluded on one development
case (`php-4-3`), as did fixed and search only. That is also the only
triple with three verified conclusions. On the two controls, increasing
and search only both reached SAT on cap-64. Search only reached SAT
alone on cap-65. The fixed policy concluded neither.

## Work counts

The following table covers all 30 primary runs. Calls list search,
explicit restart and pass counts. Work lists decisions, propagations,
conflicts, learned clauses, actual pass attempts and additions in that
order. A pass request can perform up to eight attempts. The replay
counts match every primary row. The full trace records each requested
budget, work delta, decision level before and after the call, actual
pass attempts and additions, and resulting status.

| Case | Policy | Result | Calls (search/restart/pass) | Work (decisions/propagations/conflicts/learned/attempts/additions) |
| --- | --- | --- | --- | --- |
| blocks-6 | Fixed | Unknown | 258/126/128 | 258/522/3/3/1024/7 |
| blocks-6 | Increasing | Sat | 20/3/5 | 20/46/5/5/40/7 |
| blocks-6 | Search only | Sat | 27/0/0 | 27/54/6/6/0/0 |
| planted-24 | Fixed | Unknown | 256/128/128 | 256/256/0/0/1024/4 |
| planted-24 | Increasing | Sat | 27/5/5 | 27/57/0/0/40/4 |
| planted-24 | Search only | Sat | 9/0/0 | 9/24/0/0/0/0 |
| planted-40 | Fixed | Unknown | 256/128/128 | 256/384/0/0/1024/0 |
| planted-40 | Increasing | Sat | 30/3/3 | 30/74/0/0/24/0 |
| planted-40 | Search only | Sat | 16/0/0 | 16/40/0/0/0/0 |
| php-5-5 | Fixed | Unknown | 256/128/128 | 256/1280/0/0/1024/0 |
| php-5-5 | Increasing | Sat | 53/4/4 | 53/345/39/39/32/0 |
| php-5-5 | Search only | Sat | 43/0/0 | 43/290/39/39/0/0 |
| php-4-3 | Fixed | Unsat | 7/2/3 | 7/45/6/5/24/5 |
| php-4-3 | Increasing | Unsat | 7/2/2 | 7/43/6/5/16/5 |
| php-4-3 | Search only | Unsat | 8/0/0 | 8/48/9/8/0/0 |
| php-5-4 | Fixed | Unknown | 256/128/128 | 256/1280/0/0/1024/0 |
| php-5-4 | Increasing | Unsat | 45/6/7 | 45/307/36/35/56/8 |
| php-5-4 | Search only | Unsat | 36/0/0 | 36/259/37/36/0/0 |
| php-6-5 | Fixed | Unknown | 256/128/128 | 256/1536/0/0/1024/0 |
| php-6-5 | Increasing | Unsat | 170/11/12 | 170/1522/149/148/96/3 |
| php-6-5 | Search only | Unsat | 148/0/0 | 148/1365/149/148/0/0 |
| php-7-6 | Fixed | Unknown | 256/128/128 | 256/1792/0/0/1024/0 |
| php-7-6 | Increasing | Unknown | 474/19/19 | 474/4735/422/422/152/2 |
| php-7-6 | Search only | Unknown | 512/0/0 | 512/5451/509/509/0/0 |
| cap-64 | Fixed | Unknown | 128/64/64 | 128/128/0/0/128/0 |
| cap-64 | Increasing | Sat | 126/5/5 | 126/126/0/0/10/0 |
| cap-64 | Search only | Sat | 64/0/0 | 64/64/0/0/0/0 |
| cap-65 | Fixed | Unknown | 128/64/64 | 128/128/0/0/128/0 |
| cap-65 | Increasing | Unknown | 242/7/7 | 242/242/0/0/14/0 |
| cap-65 | Search only | Sat | 65/0/0 | 65/65/0/0/0/0 |

## Productive passes after intervals increase

The increasing policy had productive passes on six development inputs.
On blocks-6 and planted-24, all additions came at the initial
two-slice interval. On the four UNSAT pigeonhole inputs, seven passes
were productive at an expanded interval. Each reported addition reset
the next interval to two, and search continued. The traces also
showed three productive passes scheduled at the 64-slice cap.

The table gives the actual sequences for the increasing policy.
The number before parentheses is the completed search slice interval,
and the parenthesized number is the addition count if positive.
Each development pass used eight attempts, and each cap control pass
used two. The last column gives the number of search slices since the
last completed pass. A final search sequence may conclude or exhaust
the host limit before another pass is needed.

| Case | Completed pass intervals (additions) | Last search slices |
| --- | --- | ---: |
| blocks-6 | 2(4), 2(2), 2(1), 2, 4 | 8 |
| planted-24 | 2(2), 2(2), 2, 4, 8 | 9 |
| planted-40 | 2, 4, 8 | 16 |
| php-5-5 | 2, 4, 8, 16 | 23 |
| php-4-3 | 2, 4(5) | 1 |
| php-5-4 | 2, 4, 8, 16(1), 2, 4, 8(7) | 1 |
| php-6-5 | 2, 4, 8, 16, 32, 64(2), 2, 4, 8(1), 2, 4, 8 | 16 |
| php-7-6 | 2, 4, 8, 16, 32, 64, 64, 64, 64(1), 2, 4, 8, 16, 32, 64(1), 2, 4, 8, 16 | 0 |
| cap-64 | 2, 4, 8, 16, 32 | 64 |
| cap-65 | 2, 4, 8, 16, 32, 64, 64 | 52 |

On blocks-6, increasing used seven fewer decisions, eight fewer
propagations and one fewer conflict and learned clause than search
only. Both reached SAT. Increasing used 28 host requests versus 27
for search only, and performed 40 pass attempts. Fixed also added
seven clauses, then exhausted its limit with 128 passes.

On php-4-3, all three policies reached UNSAT. Increasing added five
clauses after its interval grew to four. It had six conflicts and five
learned clauses, matching fixed and improving on nine conflicts and
eight learned clauses for search only. It used one fewer host request,
two fewer propagations and eight fewer pass attempts than fixed, but
three more host requests than search only. On php-5-4, increasing had
one fewer conflict and learned clause than search only, with nine more
decisions and 22 more host requests. On php-6-5, the policies both had
149 conflicts and 148 learned clauses. Increasing made 22 more
decisions, took 45 more host requests and performed 96 pass attempts.

On php-7-6, increasing had fewer conflicts and learned clauses within
the fixed 512-request budget, but both increasing and search only
exhausted the limit. Increasing also spent 38 of those requests
restarting or requesting a pass. A reduction in conflicts on two
unfinished searches cannot establish less work to conclusion or
better progress toward a refutation. Fixed exhausted the limit with
zero conflicts on each of php-5-4, php-6-5 and php-7-6.

The planted cases and php-5-5 concluded under increasing and search
only. Increasing took more decisions and propagations on each.
The latter two inputs had no productive pass under either inprocessing
policy. On none of the seven development configurations with a
matched verified conclusion did increasing use fewer host requests
than search only. It also never concluded on a case where search
only exhausted its limit.

## Cap boundary

The 64-variable control reached SAT with increasing intervals after
five explicit restarts and five unproductive passes. It completed all
64 decisions in its last search interval before a sixth restart could
be scheduled. The five earlier intervals used 62 decisions in total,
so reaching SAT took 126 search calls and 136 host requests.

The 65-variable control remained open at the end of each 64-slice
interval. It twice restarted from decision level 64 to zero and made
an unproductive pass checking both potential unit clauses. The
sequence of completed intervals was 2, 4, 8, 16, 32, 64, 64. It then
searched 52 more slices and returned UNKNOWN at decision level 52 on
request 256. Both controls had zero conflicts, learned clauses and
pass additions under every policy. Fixed restarted at decision level
two 64 times on each control and exhausted its limit. Search only
reached SAT after 64 and 65 search calls respectively.

These traces demonstrate repeated capped restarts when this formula
requires more than 64 uninterrupted one-decision slices. The larger
php-7-6 input also reached the cap repeatedly, but it added a clause
on its fourth capped pass and reset the interval. This happened again
after a later increase to 64. The php-6-5 trace had a productive first
capped pass. These additions illustrate how the working database can
change while the search interval is capped.

## Decision and proof boundary

Keep the increasing policy experimental. The panel demonstrates
productive passes after interval increases, including at the cap.
The operation counts show reduced search work on some matched
conclusions, while host requests increase against search only and
the dedicated control exposes a repeated restart cycle. A formal
runtime comparison of this unchanged policy is premature. A [separate bounded investigation](https://github.com/ozanerdem/sattle/issues/62)
will consider deferring further capped restarts after an unproductive
pass until search learns a clause, with particular attention to the
cap control and the productive pigeonhole passes.

These are synthetic development formulas and operation counts.
No claim follows about runtime speedup, general termination or
performance on held-out instances. The engine and test-only strategies
run in unproved mode. The independent checkers establish validity
of the concrete certificates on these inputs. Implementation
conformance to the abstract session theorem remains open.

## Regression checks

The shared scheduler lease for the native regressions started after
5 minutes 4 seconds of queueing. The following checks ran in the same
isolated Linux source snapshot, with the same compiler and
`DRAT_TRIM` exported to the pinned checker.

```sh
bazel test --jobs=1 //working:working_test //working:proof_check_test \
  //working:two_variable_certification_test //working:inprocessing_schedule_test \
  //:sattle_cli_test --nocache_test_results --test_strategy=standalone \
  --test_env=DRAT_TRIM --test_output=all
bazel test --jobs=1 //working:inprocessing_interval_test \
  --nocache_test_results --test_strategy=standalone --test_env=DRAT_TRIM \
  --test_timeout=1800 --test_output=all
bazel test --jobs=1 //working:all --build_tests_only \
  --test_env=DRAT_TRIM= --nocache_test_results --test_strategy=standalone \
  --test_output=errors
bazel run --jobs=1 //examples/strategies:strategies
python3 -B working/tests/test_inprocessing_larger_driver.py
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
```

The five native regression targets passed, including all 57 working
tests and 512 two-variable certification runs. The original small-panel
regression passed all 24 primary and 24 replay runs (16 SAT, three
UNSAT and five UNKNOWN per group), matching the #58 outcomes. The
wildcard command selected exactly four ordinary working tests with
`DRAT_TRIM` empty, and all passed. Neither manual interval target ran
under the wildcard. The strategy example printed `Strategy examples passed`.
The driver tests
use fake executables to exercise timeout and partial streams, checker
failure, mismatched known verdict, replay mismatch and unreached
attempts. They also replace the exhaustive truth-table helper with a
failing function during these checks.

The driver test and all nine Python script tests passed in Linux.
The generator check, driver test, final README check and whitespace
check also passed on macOS. On macOS the script suite passed five
tests and skipped four external-checker tests because the Linux
executable was unavailable there. The guest README check used the
experiment revision; the final documentation was checked on the host.

README updated — Combine preprocessing and inprocessing and the design's Preprocessing and inprocessing section describe the observed larger comparison and cap control, using the matched traces and checker outcomes as evidence. Current status continues to describe the implemented library strategies. The comparison uses test-only policies and adds no solver capability.
