# Deferred capped inprocessing evidence

**Mode 0 (Explore).** Deferring a restart until search learns a clause
allowed the candidate to reach SAT on cap-65. It matched the increasing
policy on cap-64 and php-6-5. On php-7-6, the candidate requested a pass
after each reactivation, but none added a clause. All three policies
exhausted the request limit on that formula. Keep the candidate
experimental.

The [approved execution plan](https://github.com/ozanerdem/sattle/issues/62#issuecomment-8112623559)
starts at `d671dfeb7261d77746612cfdd639577eef7ca2ff`.
The measured harness revision is `277e6f91f07ec8af85fae43b6d1eee812ae138c1`.
The [walkthrough](WALKTHROUGH.md) explains the schedule and reproduction
commands. The [trace](TRACE.txt) records the primary runs and replays.

## Comparison settings

The inputs are the two cap controls and two pigeonhole formulas from
[#60](../issue-60/EVIDENCE.md). Every arm uses a fresh session, one
positive decision per search slice, no explicit first literal, eight
attempts per simplification pass, and the per-case host request limit.
The solver is deterministic and has no seed parameter.

| Case | Variables | Clauses | Known result | Host requests |
| --- | ---: | ---: | --- | ---: |
| cap-64 | 64 | 1 | SAT | 256 |
| cap-65 | 65 | 1 | SAT | 256 |
| php-6-5 | 30 | 81 | UNSAT | 512 |
| php-7-6 | 42 | 133 | UNSAT | 512 |

The test-only increasing policy starts at interval two, doubles on
zero additions to a maximum of 64, and resets to two after additions.
The search-only baseline makes no explicit restart or pass requests.
The deferred policy follows the increasing rule until a pass at the
64-slice interval adds nothing. It postpones further passes and
explicit restarts until a subsequent search reports `Work.learned > 0`
and the session is still searching. The postponed pass then takes
place immediately, after a restart if needed. Zero additions suspend
the policy again. Positive additions reset its interval to two.

The cases run in the table's order under increasing, search only, and
deferred policies. Each primary is immediately followed by a replay
from a fresh load. There are 12 primary and 12 replay configurations.
Each attempt has a 25-second deadline including checkers, and the
panel allows 1790 seconds with ten seconds reserved for reporting.

## Environment and commands

The isolated Ubuntu 24.04 Linux amd64 container runs through Rosetta.
It used a separate source snapshot and Bazel output base from #60.
Bazel 9.3.1 ran with one job. The pinned Rattle revision is
`3237c1496bb7566637d2bacf51c67d8c984d4e56`, executable SHA-256
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.
The external checker is DRAT-trim revision
`effa1dcce85c878236f8313133dff1a2b766cd7c`, executable SHA-256
`5e6196843591ec5e8ca49894d916dcaa60acca85d20a3257ac2ac809c0c98f1b`.
The measured snapshot's 174 tracked regular files match the host by
SHA-256 before the panel.

The machine-wide scheduler uses a shared one-core lease for builds and
regressions and an exclusive lease for the panel. Queueing time is
outside the driver's deadline. In the Linux guest, run these commands
with `DRAT_TRIM` set to the pinned checker.

```sh
python3 -B working/tests/generate_inprocessing_panel.py --check
python3 -B working/tests/test_inprocessing_larger_driver.py
python3 -B working/tests/test_inprocessing_deferred_driver.py
bazel build --jobs=1 //working:session_candidate //certificate:check
bazel test --jobs=1 //working:inprocessing_deferred_test \
  --nocache_test_results --test_strategy=standalone --test_env=DRAT_TRIM \
  --test_timeout=1800 --test_output=all
```

The validator checks the accepted request order, interval and
suspension, decision levels, budgets, work counts and terminal
status. The driver checks certificates with the standalone checker
and every UNSAT proof with the external RUP checker. It compares
candidate and trace bytes between each primary and its replay. All
completed verdicts must agree with the constructions. UNKNOWN is
accepted only at the host request limit with no certificate.

The exclusive comparison lease started after 11 minutes 47 seconds.
Bazel recorded 4.3 seconds for the panel target. Neither the per-attempt
nor the overall deadline expired. The trace omits Bazel's three-line
header and strips trailing whitespace. The raw test log has SHA-256
`309f73929c68de6694c8aff584ed0ee02061ce678a69aadec66b1119a16b1ace`.
These elapsed times document execution, with no runtime comparison.

## Certificates, replays and work counts

All 12 primaries and 12 replays finished, including eight UNKNOWN
attempts. All 12 primary/replay pairs matched both candidate and trace
bytes. The standalone checker accepted all 16 completed certificates
(10 SAT, six UNSAT). All six refutations passed the external RUP
checker. Every completed verdict matched the known formula result.
There were no failures, mismatches, timeouts or unreached attempts.

| Policy | Primary SAT | Primary UNSAT | Primary UNKNOWN | Primary attempts |
| --- | ---: | ---: | ---: | ---: |
| Increasing | 1 | 1 | 2 | 4 |
| Search only | 2 | 1 | 1 | 4 |
| Deferred | 2 | 1 | 1 | 4 |

The control policies reproduce the corresponding #60 work counts and
outcomes. All four matched triples finished. Increasing and deferred
reached the same verified verdict on two formulas. Deferred and search
only reached the same verified verdict on three. All three left
php-7-6 UNKNOWN at the request limit. Deferred reached SAT on cap-65,
where increasing exhausted its limit.

Calls are the numbers of search, explicit restart and pass requests.
Work lists decisions, propagations, conflicts, learned clauses, actual
pass attempts and additions. Replays match every primary row.

| Formula | Policy | Result | Calls (search/restart/pass) | Work (decisions/propagations/conflicts/learned/attempts/additions) |
| --- | --- | --- | --- | --- |
| cap-64 | Increasing | SAT | 126/5/5 | 126/126/0/0/10/0 |
| cap-64 | Search only | SAT | 64/0/0 | 64/64/0/0/0/0 |
| cap-64 | Deferred | SAT | 126/5/5 | 126/126/0/0/10/0 |
| cap-65 | Increasing | UNKNOWN | 242/7/7 | 242/242/0/0/14/0 |
| cap-65 | Search only | SAT | 65/0/0 | 65/65/0/0/0/0 |
| cap-65 | Deferred | SAT | 191/6/6 | 191/191/0/0/12/0 |
| php-6-5 | Increasing | UNSAT | 170/11/12 | 170/1522/149/148/96/3 |
| php-6-5 | Search only | UNSAT | 148/0/0 | 148/1365/149/148/0/0 |
| php-6-5 | Deferred | UNSAT | 170/11/12 | 170/1522/149/148/96/3 |
| php-7-6 | Increasing | UNKNOWN | 474/19/19 | 474/4735/422/422/152/2 |
| php-7-6 | Search only | UNKNOWN | 512/0/0 | 512/5451/509/509/0/0 |
| php-7-6 | Deferred | UNKNOWN | 376/68/68 | 376/3758/194/194/544/0 |

## Cap controls

On cap-64, the candidate reaches SAT at the end of its first 64-slice
interval. The preceding five passes added nothing. It follows the
same request sequence as increasing and never suspends. Search only
concludes in 64 requests, while each inprocessing policy takes 136.

On cap-65, the first capped restart is request 137. It drops decision
level 64 to zero. The pass at request 138 checks both unit clauses and
adds nothing. Under the candidate, requests 139 through 203 are searches
that learn no clauses. There is no reactivation. The last search reaches
level 65 and returns SAT. Increasing restarts twice at the cap and
reaches UNKNOWN at request 256. Search only reaches SAT in 65 requests.

## Pigeonhole formulas

On php-6-5, the candidate's first capped pass (request 138) adds two
clauses. Its scheduled interval resets to two and it never enters
suspension. Another pass at interval eight adds one clause. The deferred
and increasing policies make identical requests and reach UNSAT in 193
requests. Search only reaches UNSAT in 148 requests. All three learn 148
clauses and have 149 conflicts.

On php-7-6, the candidate's first capped pass (request 138) adds nothing.
Its first three subsequent searches (requests 139–141) report zero
learned clauses. Request 142 learns two clauses and leaves search active
at level two. The candidate restarts at request 143 and performs its
postponed pass at request 144, which adds nothing.

This suspension and reactivation sequence repeats. In total, after the
first capped pass, 62 suspensions end at a search that learns clauses
and permit a postponed restart and pass. Of those 62 periods, nine last
three search calls, 45 last four, and eight last five. The reactivating
search calls report one learned clause in 37 periods and two clauses
in 25 periods. Every reactivation is followed by an explicit restart
and a pass with zero additions. The last such learning call is request
507, followed by a restart and pass at requests 508 and 509. The final
three searches learn no clauses and the last returns UNKNOWN at
request 512. The [trace](TRACE.txt) lists these requests in order along
with each call's work and decision levels.

Increasing executed 19 passes on php-7-6, with two additions from two
productive capped passes. Deferred executed 68 passes with no additions,
spending 136 of 512 requests on explicit restarts and passes. Increasing
spent 38 requests on those operations. The candidate's 194 learned
clauses, increasing's 422 and search only's 509 are measurements of
unfinished searches. They cannot establish work to a verified refutation.

## Decision and proof boundary

The rule avoids the repeated capped restart on the constructed
conflict-free SAT control and preserves both productive passes on
php-6-5, where no suspension occurs. Reactivation on learning alone
causes frequent unproductive passes on php-7-6, and the two productive
passes seen under increasing are absent. The immediate reactivation
rule therefore does not justify formal evaluation or adoption. A
separate exploration could ask whether requiring both new learning and
a minimum number of search slices after an unsuccessful capped pass
retains more useful search between passes.

These are synthetic development inputs and operation counts. The
worker remains in unproved mode. Independent checkers establish the
validity of each concrete completed certificate. General termination,
implementation conformance to the abstract session theorem, runtime
improvement and held-out performance remain unverified.

## Regression checks

The focused interval check and both driver test files passed before
execution. The new driver tests cover the predeclared cases, repeated
empty capped passes, immediate reactivation and terminal search and
restart behavior. They reject a premature restart and search that
continues without a required pass. The reused larger-panel driver test
exercises successful attempts, partial output on timeout, checker
failure, mismatched verdict and replay, and unreached attempts.

The shared one-core scheduler lease for the native regressions started
after 11 minutes 43 seconds. Run the checks in the same guest with the
same pinned toolchain and checker.

```sh
bazel test --jobs=1 //working:inprocessing_interval_test \
  //working:inprocessing_larger_test --nocache_test_results \
  --test_strategy=standalone --test_env=DRAT_TRIM \
  --test_timeout=1800 --test_output=all
bazel test --jobs=1 //working:working_test //working:proof_check_test \
  //working:two_variable_certification_test //working:inprocessing_schedule_test \
  //:sattle_cli_test --nocache_test_results --test_strategy=standalone \
  --test_env=DRAT_TRIM --test_output=all
bazel run --jobs=1 //examples/strategies:strategies
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
```

Both manual interval and larger-panel regressions passed. All five
ordinary test targets passed, including the two-variable certification
checks. The example printed `Strategy examples passed`. The pinned
Linux environment passed all nine Python script tests and the README
check. The final documentation was checked on macOS, where the Python
script suite passed five tests and skipped four because the Linux
external checker was unavailable. The independent snapshot comparison
again found all 174 measured tracked regular files identical to the
host after both the panel and the regressions. The final whitespace
check also passed.

README updated — Combine preprocessing and inprocessing and the design's Preprocessing and inprocessing section describe the verified cap-65 outcome and the failed productivity of reactivated passes on php-7-6. Current status continues to match the implemented library strategies because the candidate exists only in the test harness. The trace and certificate checks support these claims.
