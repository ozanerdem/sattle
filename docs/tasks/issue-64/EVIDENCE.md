# Minimum search interval before resuming capped simplification

**Mode 0 (Explore).** Both minimum intervals preserve the verified SAT
result on `cap-65` and the productive passes and refutation on
`php-6-5`. On `php-7-6`, the 16-slice candidate reactivated 13 times,
and the 64-slice candidate three times, compared with 62 under
immediate reactivation. Both regained productive passes. All five
policies exhausted the 512-request limit on that formula. Keep the
candidates experimental.

The [approved plan](https://github.com/ozanerdem/sattle/issues/64#issuecomment-8129653555)
starts at `4b28a99f7fb8a47139291c3d7d95a91ff6b9f0b9`.
The measured harness revision is `0bcf576cfa3972a03860b9de72b12b94d3c7d27b`.
The [walkthrough](WALKTHROUGH.md) explains the rule and reproduction
commands. The [trace](TRACE.txt) contains the primary and replay records.

## Comparison settings

The five policies run in this order on each formula: increasing, search
only, immediate reactivation, minimum 16 slices and minimum 64 slices.
The inputs and host limits match the [issue #62 panel](../issue-62/EVIDENCE.md).
Each policy uses a fresh session, one positive decision per search call,
no explicit first literal, and eight attempts per simplification pass.
The solver is deterministic and has no seed parameter.

| Case | Variables | Clauses | Known result | Host requests |
| --- | ---: | ---: | --- | ---: |
| cap-64 | 64 | 1 | SAT | 256 |
| cap-65 | 65 | 1 | SAT | 256 |
| php-6-5 | 30 | 81 | UNSAT | 512 |
| php-7-6 | 42 | 133 | UNSAT | 512 |

Increasing starts with an interval of two slices, doubles after a pass
adds nothing up to 64 slices, and resets to two after a productive pass.
Immediate reactivation follows that rule until an unproductive pass at
the cap, then waits until a search learns a clause before resuming
scheduled restarts and passes. The two new candidates also require at
least 16 or 64 search calls after the unproductive capped pass. They
remember learning from any search since suspension began and reactivate
at the first still-searching call where both conditions hold. Each
empty postponed pass clears both conditions. A productive pass resets
the interval to two. Search only makes no explicit restart or pass
requests.

Each primary has a replay following it, starting from a fresh load.
Each attempt has a 25-second deadline including checkers. The panel has
a 1790-second deadline, with ten seconds reserved for reporting. This
makes 20 primary and 20 replay configurations.

## Environment and commands

The runs used Ubuntu 24.04.5 LTS Linux amd64 through Rosetta in the
existing Lima Docker VM. The source snapshot and Bazel output base were
separate from issue #62. The shared Rattle toolchain files had the same
compiler SHA-256 as #62 (`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`),
for the pinned revision `3237c1496bb7566637d2bacf51c67d8c984d4e56`.
The reused external DRAT-trim executable for revision
`effa1dcce85c878236f8313133dff1a2b766cd7c` had SHA-256
`5e6196843591ec5e8ca49894d916dcaa60acca85d20a3257ac2ac809c0c98f1b`,
also matching #62. All 178 measured regular files matched the host by
SHA-256 before the build and panel. Bazel 9.3.1 ran with one job.
The machine-wide scheduler granted a shared one-core lease for the
build and regressions and an exclusive lease for the panel.

In the Linux guest with `DRAT_TRIM` set to the external checker, run
these commands from the repository root. This run used an isolated
Bazel output base (`--output_base=/tmp/sattle-issue64-bazel`).

```sh
python3 -B working/tests/generate_inprocessing_panel.py --check
python3 -B working/tests/test_inprocessing_larger_driver.py
python3 -B working/tests/test_inprocessing_deferred_driver.py
bazel build --jobs=1 //working:session_candidate //certificate:check
bazel test --jobs=1 //working:inprocessing_minimum_test \
  --nocache_test_results --test_strategy=standalone --test_env=DRAT_TRIM \
  --test_timeout=1800 --test_output=all
```

The panel target passed in 7.3 seconds, including replays and checker
calls. The trace preserves candidate output, request traces, verifier
results and attempt summaries, stripping trailing whitespace and Bazel
headers. The raw panel log SHA-256 is
`ef306bbac4b59162e19ebb19ee6fb1d4994d4064ff9b99a8db247501329387e5`.
The elapsed times document bounded execution.

## Certificates, replays and work counts

All 20 primaries and 20 replays finished. Of these 40 attempts, 28
returned a conclusion (18 SAT and ten UNSAT), all of which the
standalone checker accepted. The external RUP checker also accepted
all ten UNSAT proofs. The remaining 12 attempts reached UNKNOWN at the
host request limit with no certificate. All 20 primary/replay pairs
matched both candidate and trace bytes. No failure, mismatch, timeout
or unreached attempt occurred.

| Policy | Primary SAT | Primary UNSAT | Primary UNKNOWN | Primary attempts |
| --- | ---: | ---: | ---: | ---: |
| Increasing | 1 | 1 | 2 | 4 |
| Search only | 2 | 1 | 1 | 4 |
| Immediate | 2 | 1 | 1 | 4 |
| Minimum 16 | 2 | 1 | 1 | 4 |
| Minimum 64 | 2 | 1 | 1 | 4 |

All 24 request traces for the three controls, including their replays,
match the corresponding traces from [issue #62](../issue-62/TRACE.txt).
Both candidates share verified conclusions with search only on three of
the four cases and with increasing on two of four. Each policy leaves
`php-7-6` UNKNOWN. Search only used fewer requests on every case where
another policy reached a verified conclusion.

The following table lists calls in the order search, explicit restart,
and pass. Work lists decisions, propagations, conflicts, learned clauses,
actual pass attempts, and additions. Productive passes are passes with
at least one addition. Replays match all 20 rows.

| Formula | Policy | Result | Calls (search/restart/pass) | Work (decisions/propagations/conflicts/learned/attempts/additions) | Productive passes |
| --- | --- | --- | --- | --- | ---: |
| cap-64 | Increasing | SAT | 126/5/5 | 126/126/0/0/10/0 | 0 |
| cap-64 | Search only | SAT | 64/0/0 | 64/64/0/0/0/0 | 0 |
| cap-64 | Immediate | SAT | 126/5/5 | 126/126/0/0/10/0 | 0 |
| cap-64 | Minimum 16 | SAT | 126/5/5 | 126/126/0/0/10/0 | 0 |
| cap-64 | Minimum 64 | SAT | 126/5/5 | 126/126/0/0/10/0 | 0 |
| cap-65 | Increasing | UNKNOWN | 242/7/7 | 242/242/0/0/14/0 | 0 |
| cap-65 | Search only | SAT | 65/0/0 | 65/65/0/0/0/0 | 0 |
| cap-65 | Immediate | SAT | 191/6/6 | 191/191/0/0/12/0 | 0 |
| cap-65 | Minimum 16 | SAT | 191/6/6 | 191/191/0/0/12/0 | 0 |
| cap-65 | Minimum 64 | SAT | 191/6/6 | 191/191/0/0/12/0 | 0 |
| php-6-5 | Increasing | UNSAT | 170/11/12 | 170/1522/149/148/96/3 | 2 |
| php-6-5 | Search only | UNSAT | 148/0/0 | 148/1365/149/148/0/0 | 0 |
| php-6-5 | Immediate | UNSAT | 170/11/12 | 170/1522/149/148/96/3 | 2 |
| php-6-5 | Minimum 16 | UNSAT | 170/11/12 | 170/1522/149/148/96/3 | 2 |
| php-6-5 | Minimum 64 | UNSAT | 170/11/12 | 170/1522/149/148/96/3 | 2 |
| php-7-6 | Increasing | UNKNOWN | 474/19/19 | 474/4735/422/422/152/2 | 2 |
| php-7-6 | Search only | UNKNOWN | 512/0/0 | 512/5451/509/509/0/0 | 0 |
| php-7-6 | Immediate | UNKNOWN | 376/68/68 | 376/3758/194/194/544/0 | 0 |
| php-7-6 | Minimum 16 | UNKNOWN | 462/25/25 | 462/4657/390/390/200/1 | 1 |
| php-7-6 | Minimum 64 | UNKNOWN | 474/19/19 | 474/4735/422/422/152/2 | 2 |

## Cap controls and php-6-5

On `cap-64`, all four inprocessing policies reach SAT at the end of
their first 64-slice interval before a capped pass. Each spends 136
requests. Search only reaches SAT in 64 requests.

On `cap-65`, the three deferred policies suspend at request 138 after
their first capped pass adds nothing. Each subsequently makes 65 search
calls without learning a clause. All three reach SAT at request 203
with no reactivations. Increasing repeatedly restarts at the cap and
exhausts 256 requests. Search only reaches SAT in 65 requests.

On `php-6-5`, the first capped pass adds two clauses and resets the
interval to two. A later pass at interval eight adds another clause.
All four inprocessing policies make identical requests and reach UNSAT
in 193 requests, with two productive passes out of 12. They never
enter suspension, so there are no reactivations on this case. Search
only reaches UNSAT in 148 requests. All five learn 148 clauses and
have 149 conflicts.

## Reactivation on php-7-6

The table counts only reactivations of a suspended strategy followed
by a completed postponed pass. On this case every reactivation led to
such a pass before the host limit. Normal scheduled passes are included
in the total productive-pass counts above.

| Policy | Reactivations by search calls since suspension | Productive reactivations | Additions from reactivation | Explicit restart + pass requests (of 512) |
| --- | --- | --- | ---: | ---: |
| Immediate | 3: 9, 4: 45, 5: 8 (62 total) | 0/62 | 0 | 136 |
| Minimum 16 | 16: 13 (13 total) | 1/13 | 1 | 50 |
| Minimum 64 | 64: 3 (3 total) | 1/3 | 1 | 38 |

Increasing and search only have no suspension state. Increasing spends
38 of 512 requests on explicit restarts and passes, and search only
spends zero.

All deferred policies enter suspension at request 138 after an empty
capped pass. For the 16-slice policy, the first search in each of its
13 completed suspensions to learn a clause occurs on slice three,
four or five. The minimum delays every reactivation to slice 16.
The eleventh postponed pass, at request 336, adds one clause. This
resets the interval to two. The next scheduled capped pass at request
474 adds nothing, followed by two further unproductive reactivations.
The final two searching calls end at the host limit.

For the 64-slice policy, learning occurs on search slice four in each
of its three suspensions. It waits until slice 64, then restarts and
requests passes at 204, 270 and 336. The third pass adds one clause.
After the reset, the next scheduled capped pass, at request 474, adds
one more. Both productive passes occur at the same requests as under
increasing. The 64-slice candidate and increasing make the same
requests with identical work counts on this formula. Both leave the
formula UNKNOWN at the host limit.

The minimums allow more search calls under the same host budget. The
16-slice candidate learns 390 clauses and the 64-slice candidate learns
422, compared with 194 under immediate reactivation. Search only learns
509. These counts come from unfinished searches. They measure neither
work to a refutation nor runtime improvement.

## Decision and proof boundary

Requiring learning and a minimum interval prevents the rapid repeated
unproductive reactivation observed in the preceding experiment on
`php-7-6`. The 64-slice candidate reproduces the increasing policy on
this formula and preserves the cap-65 result of the deferred policy.
The 16-slice candidate is between immediate reactivation and increasing
in completed search work and number of productive passes. Neither
candidate increases completed refutations on the panel. Further
exploration could use formulas where the 64-slice policy waits beyond
64 slices for learning, and where productive simplification changes a
completed conclusion or its request count. The current evidence does
not establish a preference for library adoption or formal timing.

The four formulas are synthetic development cases. The solver remains
in unproved mode. Independent checkers establish the validity of the
concrete completed certificates. General termination, engine conformance
to the abstract session theorem, runtime improvement and held-out
performance remain unverified.

## Regression checks

The predeclared fixture generation check, larger-driver test and
four deferred-driver tests passed on macOS and in the pinned Linux
guest. The extended validator tests cover learning before, at and after
the minimum, expiry without learning, terminal searches and restarts,
reset after a productive pass, and clearing the learning condition and
counter after an empty postponed pass. They reject premature restarts
and search that continues after both conditions become true.

The following checks also passed in the same guest using the shared
one-core scheduler lease and pinned external checker.

```sh
bazel test --jobs=1 //working:inprocessing_interval_test \
  //working:inprocessing_larger_test //working:inprocessing_deferred_test \
  --nocache_test_results --test_strategy=standalone --test_env=DRAT_TRIM \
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

All three manual regression targets and all five ordinary test targets
passed, including two-variable certification. The strategy example
printed `Strategy examples passed`. The Linux Python script suite
passed all nine tests. After the native regressions, all 178 measured
files still matched the measured host snapshot by SHA-256, and both
checker and compiler hashes remained identical. The README check and
final whitespace check passed on the host. The macOS script suite
passed five tests and skipped four because the Linux external checker
was unavailable.

README updated — Combine preprocessing and inprocessing and the design's Preprocessing and inprocessing section describe both candidates' verified cap-65 outcome and recovered productive passes on php-7-6. Current status continues to describe the implemented library strategies because the candidates are confined to the test harness. The matched trace and certificate checks support the new claims.
