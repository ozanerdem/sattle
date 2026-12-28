# Isolate a productive simplification pass

The [previous experiment](../issue-66/EVIDENCE.md) ran two schedules on
`php-7-6`, a formula encoding the impossible placement of seven pigeons
in six holes. Both schedules obtained verified refutations in 725 host
requests, including seven passes that added clauses. Search without
explicit restarts or simplification obtained a verified refutation in
583 requests. The schedules change when the solver returns to root and
which clauses it learns or adds. To investigate the effect of a single
pass, start both alternatives at the same point in one schedule.

## Recreate the state before the pass

Use the increasing-interval schedule with a fresh session, one positive
decision per search call and eight attempts per simplification pass.
The interval starts at two search calls, doubles after a pass that adds
nothing and stops increasing at 64. Before each pass the strategy
restarts if the session is above decision level zero.

In issue #66, the first eight passes add nothing. Request 335 is an
explicit restart at the end of the next interval. The pass at request
336 adds one clause. The test-only strategies in
[`session_candidate.rt`](../../../working/tests/session_candidate.rt)
follow the same scheduling function until just before its ninth pass.

The [driver](../../../working/tests/inprocessing_single_pass_test.py)
checks each of the first 335 request records against the original
[trace](../issue-66/TRACE.txt). It also checks that the two sessions
have the same status, decision level, cumulative search work and value
for every variable. Both must be searching at level zero after the
restart has settled propagation.

## Change one request

- **Execute pass.** Invoke `inprocess(8)` at request 336 and check that
  the pass matches the earlier request, including its one addition.
- **Omit pass.** Start searching immediately at the shared boundary.

Thereafter both strategies request one positive decision per search
call until the session concludes or the request limit is reached. Each
has room for 1,712 suffix search requests. This means the execute arm
has a host limit of 2,048 and the omit arm has a limit of 2,047. The
extra pass is counted in the execute arm's total work.

The driver runs each arm twice, checks every completed certificate
against the original CNF with the standalone checker, and checks UNSAT
proofs using external DRAT-trim in RUP mode. It checks that the
candidate and request trace match byte-for-byte on replay. Each run
and its checks have a 25-second deadline within the overall
120-second experiment limit.

In the [pinned Linux environment](../../../README.md#build-and-run-sattle),
set `DRAT_TRIM` to the executable described in the
[checker walkthrough](../issue-13/WALKTHROUGH.md#build-the-pinned-checker).
Run from the repository root.

```sh
python3 -B working/tests/test_inprocessing_single_pass_driver.py
bazel test --jobs=1 //working:inprocessing_single_pass_test \
  --nocache_test_results --test_strategy=standalone --test_env=DRAT_TRIM \
  --test_timeout=140 --test_output=all
```

See [EVIDENCE.md](EVIDENCE.md) for the outcome, verification and
reproduction record and [TRACE.txt](TRACE.txt) for the raw results.

## What happened

At the shared boundary, variable 1 is false at root. The first clause
of the formula is `(1 ∨ 2 ∨ 3 ∨ 4 ∨ 5 ∨ 6)`. The simplification pass
adds `(2 ∨ 3 ∨ 4 ∨ 5 ∨ 6)`, which expresses what remains of that clause
under the root assignment. Both arms then search for 291 calls. Their
suffix traces match, and their verified refutations differ only by
that added clause. Executing the pass consumes one more request and
eight simplification attempts, with identical recorded search work.
