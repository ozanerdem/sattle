# Compare when two strategies simplify

A strategy that schedules inprocessing chooses when to invoke the root
vivification pass. The pass tries shorter clauses and adds only clauses
justified by reverse unit propagation. The working session owns the
clause database and checks each request. Both policies use the same
[`SimplifyingSession`](../../../working/src/strategy.rt) interface.

- `fixed_inprocessing` requests a pass after every two search slices.
- `conflict_inprocessing` requests a pass when a search slice reports at
  least one conflict.

Both take the same positive decision slice and pass attempt budget.
They start with search, without a preprocessing pass. If a scheduled
pass finds the session above decision level zero, the strategy requests
`restart()` first. A restart preserves learned clauses and root
assignments, but consumes one host request. The strategy checks status
again before `inprocess()` because a restart can spend the final request.
A pass that adds nothing still consumes one request. Both policies keep
scheduling passes while the session remains searching.

## Follow a pass that adds nothing

The formula in [inprocessing-noop.cnf](../../../working/tests/fixtures/inprocessing-noop.cnf)
contains one clause, `1 2`, and declares three variables. Both strategies
start with one positive decision per slice, eight attempts per pass and
a limit of eight host requests. The fixed strategy assigns `1` and `2`
in its first two searches. It restarts, then tries removing each of the
clause's two literals. Neither resulting unit clause follows from the
original formula. Search starts again at level zero and repeats those
requests until it reaches the host limit. The conflict-triggered policy
never sees a conflict and can assign all three variables without a pass.

The same formula with a three-request limit illustrates a restart using
the final request. The fixed policy must return after the restart. The
conflict-triggered policy concludes SAT after its third search.

## Reproduce both schedules

Run the paired test using the [pinned Linux Rattle environment](../../../README.md#build-and-run-sattle).
Set `DRAT_TRIM` to the executable described in the
[external checker walkthrough](../issue-13/WALKTHROUGH.md#build-the-pinned-checker).

```sh
bazel test --jobs=1 //working:inprocessing_schedule_test \
  --nocache_test_results --test_strategy=standalone \
  --test_env=DRAT_TRIM --test_output=all
```

The test-only `session_candidate` executable writes the candidate to
stdout and a trace to stderr. For example, after building the test,
run each schedule directly on the no-addition fixture.

```sh
for policy in fixed-inprocessing conflict-inprocessing; do
  bazel-bin/working/session_candidate \
    working/tests/fixtures/inprocessing-noop.cnf "$policy" 8 1 8
done
```

Each trace row lists the call, its requested budget, the decisions,
propagations, conflicts and learned clauses during the call, the actual
pass attempts and additions, the decision level before and after the
call, and the resulting status. The budget is zero on a restart.
Pass attempts and additions are zero for search and restart. The order
of rows determines how the host budget was spent.

The [evidence](EVIDENCE.md) records each matched comparison, including
request-limit exhaustion and certificates checked against the original
formula. Work counts describe the requests on these fixtures. Runtime
measurements and schedule tuning remain open.
