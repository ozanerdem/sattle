# Capped inprocessing with delayed learning

**Mode 0 (Explore).** The first of four predeclared variants qualifies.
On `php-6-5` with 65 additional unused variables, the deferred policy
waits 69 search slices after an unproductive capped pass before learning
and requesting a postponed pass. Increasing intervals never reach a
conflict within the 512-request limit. All three policies exhaust that
limit. With 2,048 requests allowed on `php-7-6`, all three obtain verified
refutations. Search only reaches UNSAT in 583 requests, and both scheduled
policies conclude in 725. Keep the deferred policy experimental.

The [approved plan](https://github.com/ozanerdem/sattle/issues/66#issuecomment-8130130991)
starts at `05f7e44c4d8620e0f847580307caff6fe2638705`. The measured harness
revision is `2a0bcb93fedbdca903d018c8108e263bb4237d8c`. See the
[walkthrough](WALKTHROUGH.md) for the fixture generation and run commands
and the [trace](TRACE.txt) for all qualification, primary and replay logs.

## Qualification and attempted cases

The search picks the first free variable. Shifting each literal of the
six-pigeon, five-hole formula by 65 variable indices preserves its
clauses and UNSAT status, but places 65 unused variables at the beginning
of the assignment order. The driver qualifies a variant if the trace
includes a conflict and the first search learning a clause during a
suspension occurs strictly after 64 search slices.

| Padding | Variables | Clauses | Qualification status |
| ---: | ---: | ---: | --- |
| 65 | 95 | 81 | UNKNOWN, qualified at slice 69 |
| 80 | 110 | 81 | Unattempted after selection |
| 96 | 126 | 81 | Unattempted after selection |
| 128 | 158 | 81 | Unattempted after selection |

One of four possible attempts ran, and one qualified. None timed out or
failed. The first attempt obtained seven conflicts and seven learned
clauses but exhausted 512 host requests. It matched the later primary
and replay request traces for deferred 64. The generated input SHA-256
was `1ae5023d2ebfee645fad527db789cc791ba152cd6b5846bda10aa53e37bf8ef0`.
The original `php-6-5` SHA-256 was
`7e5d017392eaa29f07649ef4d2383bd8472e0979a3c17c46e48c7f9442fe9610`.

The first empty capped pass occurs at request 138. Both scheduled
policies make another 64 search calls, ending at request 202. Increasing
restarts on request 203. Deferred 64 continues searching and reports its
first conflict and learned clause at request 207, the 69th search call
since suspension. Its explicit restart is request 208, followed by a
postponed pass at request 209 that adds nothing.

| Empty cap pass request | Search slices | First learning request (slice) | Postponed pass request | Additions |
| ---: | ---: | --- | ---: | ---: |
| 138 | 69 | 207 (69) | 209 | 0 |
| 209 | 69 | 278 (69) | 280 | 0 |
| 280 | 69 | 349 (69) | 351 | 0 |
| 351 | 69 | 420 (69) | 422 | 0 |
| 422 | 69 | 491 (69) | 493 | 0 |
| 493 | 19 | None | — | — |

The final suspension reaches the host limit without learning. All five
completed reactivations were unproductive. Increasing restarts at 64
slices, before selecting any of the original formula's variables, and
records zero conflicts and learned clauses. The deferred policy learns
seven clauses despite using the same number of search, restart and pass
requests over the whole limit. Search only learns 140 clauses. These
counts describe unfinished searches.

## Matched results and verification

The selected padded case and the unmodified `php-7-6` are both synthetic
UNSAT development formulas. Their limits are 512 and 2,048 host requests,
respectively. The latter has 42 variables, 133 clauses, and SHA-256
`025c015d04a706c3f6c2156a9513958ba8ef62a6fbf613109d6efd0c858fbe02`.
All three unchanged policies run in the same order on each case with
one positive decision per search call, no explicit first literal, eight
attempts per inprocessing pass, and a fresh deterministic session. The
qualification and comparison have a joint 600-second deadline. Each of
up to four qualification attempts and 12 primary or replay attempts has
25 seconds, including certificate verification. Qualification also has
its own 120-second deadline.

All six matched primaries and their six replays ran. All three primary
refutations on `php-7-6` and their three replay refutations passed both
the standalone checker and external RUP checker. All six attempts on the
padded formula returned UNKNOWN with no certificate. All six
primary/replay pairs matched both candidate and request trace bytes.
No timeout, failure, mismatch or unreached matched attempt occurred.
Including qualification, there were 13 attempts, with six verified UNSAT
and seven UNKNOWN outcomes.

| Formula | Policy | Result | Requests (search/restart/pass) | Work (decisions/propagations/conflicts/learned/attempts/additions) | Productive passes |
| --- | --- | --- | --- | --- | ---: |
| php-6-5-pad-65 | Increasing | UNKNOWN | 512 (490/11/11) | 490/490/0/0/88/0 | 0 |
| php-6-5-pad-65 | Search only | UNKNOWN | 512 (512/0/0) | 512/1646/140/140/0/0 | 0 |
| php-6-5-pad-65 | Deferred 64 | UNKNOWN | 512 (490/11/11) | 490/608/7/7/88/0 | 0 |
| php-7-6 | Increasing | UNSAT | 725 (658/32/35) | 658/7180/583/582/278/13 | 7 |
| php-7-6 | Search only | UNSAT | 583 (583/0/0) | 583/6544/584/583/0/0 | 0 |
| php-7-6 | Deferred 64 | UNSAT | 725 (658/32/35) | 658/7180/583/582/278/13 | 7 |

On `php-7-6`, deferred 64 and increasing issue identical requests with
identical work counters. Deferred 64 resumes after 64 slices in each of
these three suspensions, because search learned on the fourth slice.

| Empty cap pass request | Search slices | First learning request (slice) | Postponed pass request | Additions |
| ---: | ---: | --- | ---: | ---: |
| 138 | 64 | 142 (4) | 204 | 0 |
| 204 | 64 | 208 (4) | 270 | 0 |
| 270 | 64 | 274 (4) | 336 | 1 |

The pass at request 336 restores the regular interval of two. Both
scheduled policies then make six further productive passes at requests
474, 612, 650, 687, 706 and 725. Their additions are 1, 1, 1, 4, 1 and 4,
respectively. The final pass derives a root conflict and returns UNSAT
with a refutation accepted by both checkers. Increasing and search only
have no suspension state on either formula.

Work to a common verified conclusion is comparable on one of two cases.
On `php-7-6`, compared with the scheduled policies, search only uses 142
fewer requests, 75 fewer decisions and 636 fewer propagations. Both
scheduled policies end with a productive pass and one fewer conflict,
but the comparison changes the whole schedule, including restarts. It
cannot identify the effect of one pass or its additions on total work.

## Decision and limits

The synthetic delay shows that requiring learning can change progress
when 64 slices pass without a conflict. It lets search reach the clauses
and learn while the increasing policy repeatedly restarts before the
first conflict. It does not produce a verified conclusion within the
matched budget. Giving `php-7-6` more requests establishes a common
verified endpoint and productive passes without evidence of lower work
under the deferred or increasing policy on this case. Search only
reaches that endpoint with fewer requests, decisions and propagations.
Keep the candidate in the test harness. A further discriminating test
would need a conflict-bearing development case where postponing a pass
changes work to a verified conclusion, or a controlled comparison that
isolates the effect of additions from the explicit restart schedule.
[Issue #68](https://github.com/ozanerdem/sattle/issues/68) records the
second test: replay through request 335 of `php-7-6`, execute or omit the
first productive pass, then continue both arms with search only.

The results come from one engineered delayed-learning case and one
extended synthetic development case. They do not establish general
termination, proof of conformance to the abstract session theorem or
runtime improvement. The concrete solver ran in unproved mode. The
independent checkers establish the validity of the concrete completed
refutations.

## Environment and reproduction

The runs used Ubuntu 24.04.5 LTS amd64 through Rosetta in the existing
Lima Docker environment, with Bazel 9.3.1 and one job. The source snapshot
and Bazel output base were isolated from issue #64. The shared Rattle
compiler at revision `3237c1496bb7566637d2bacf51c67d8c984d4e56` had
SHA-256 `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.
The external checker at revision `effa1dcce85c878236f8313133dff1a2b766cd7c`
had SHA-256 `5e6196843591ec5e8ca49894d916dcaa60acca85d20a3257ac2ac809c0c98f1b`.
Both hashes match issue #64. All 183 regular files in the measured
revision matched the host archive by SHA-256 before and after the native
runs. The compiler and checker hashes also matched after the runs.

From the repository root in the pinned Linux guest, set `DRAT_TRIM` to
the external checker. The run used `--output_base=/tmp/sattle-issue66-bazel`
as a Bazel startup option and a shared one-core scheduler lease for the
build and regression checks.

```sh
python3 -B working/tests/generate_inprocessing_panel.py --check
python3 -B working/tests/test_inprocessing_larger_driver.py
python3 -B working/tests/test_inprocessing_deferred_driver.py
python3 -B working/tests/test_inprocessing_delayed_driver.py
bazel build --jobs=1 //working:session_candidate //certificate:check \
  //examples/strategies:strategies
```

The exclusive scheduler lease ran the following target, which passed in
5.7 seconds including qualification, replays and independent checker calls.
The raw panel log SHA-256 is
`63dca18c4070202b8b01406d09d7a24c0614c54bf49dd351fb481f51ccd404c9`.
The linked trace retains test output including certificate, checker,
qualification and attempt records, stripping trailing whitespace and
Bazel headers. Recorded elapsed times document the execution bound.

```sh
bazel test --jobs=1 //working:inprocessing_delayed_test \
  --nocache_test_results --test_strategy=standalone --test_env=DRAT_TRIM \
  --test_timeout=620 --test_output=all
```

The following additional checks passed on the pinned Linux snapshot.
The minimum-interval regression finished in 7.3 seconds with all 20
primary/replay pairs matching and the same outcome counts as issue #64.
The strategy example printed `Strategy examples passed`. The Python
script suite passed all nine tests. The new Python qualification checks
cover learning before, at and after the minimum, incomplete suspensions,
postponed-pass records, productive reset and signed-literal shifting.

```sh
bazel test --jobs=1 //working:inprocessing_minimum_test \
  --nocache_test_results --test_strategy=standalone --test_env=DRAT_TRIM \
  --test_timeout=1800 --test_output=all
bazel run --jobs=1 //examples/strategies:strategies
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
```

Independent review refined the boundary test at commit
`e260696fa6a60551bfd39d79366705903ee66386`. The cases that learn by
slice 64 now end at the 64th search call, and the test validates each
trace with the existing schedule checker before summarizing it. All
three tests passed on macOS and again on pinned Linux using the original
measured harness and a separate copy of the revised test. The copied
test matched the host by SHA-256
`92808dfb05a868e6c37cbb7237b32e678dcc7eff10d362bcdd6fd824565b0e9f`.
The measured experiment driver, policies, solver, inputs and native
results are unchanged.

The macOS fixture generation check, larger-driver test, four deferred
driver tests and three new qualification tests passed. The macOS script
suite passed five tests and skipped four because the Linux checker was
unavailable. The README and whitespace checks passed on the final host
revision.

README updated — Combine preprocessing and inprocessing and the design's Preprocessing and inprocessing section now describe the qualified delayed-learning case and extended php-7-6 comparison. The test-only policies leave Current status, public APIs and example commands unchanged. The matched traces and independent certificate checks support the new claims.
