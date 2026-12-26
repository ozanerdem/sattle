# Increase the search interval after an unproductive pass

A call to `inprocess(attempts)` tries to add shorter clauses that follow
from the working database. When a strategy schedules a pass above root,
it must restart first. The restart discards decisions and keeps the
learned clauses and root assignments. If the pass adds no clauses, the
next search can revisit the same decisions and reach the same point.

[Issue #33](../issue-33/EVIDENCE.md) demonstrates this behavior on
`inprocessing-noop.cnf`. Its only clause is `1 2`, and it declares
three variables. With a decision slice of one, the fixed policy searches
twice, restarts and tries to remove each literal from the clause. Neither
unit clause follows from the original formula. The strategy then
repeats this sequence until its host request limit stops search.

## Schedule the next pass using the previous result

The increasing-interval policy begins with two search slices between
passes, like the fixed policy. When a pass returns zero additions, it
doubles the interval for the next pass, up to 64 slices. Any pass that
adds at least one clause resets the interval to two. After a search or
restart, the strategy checks whether the session has concluded or
exhausted its host limit before making another request.

The search-only baseline uses the same positive decision slices and
host request limit. It makes no explicit restart or inprocessing
requests. All three policies retain the solver's normal conflict
analysis and backtracking during search.

The [test-only candidate executable](../../../working/tests/session_candidate.rt)
drives the existing `SimplifyingSession` operations. The solver's
working database, proof records and public strategy interface need no
special operation for the increasing interval.

## Follow the no-addition fixture

With eight host requests, the increasing policy assigns `1` and `2`
in its first two searches. It restarts and checks two shorter clauses in
a pass that adds neither. The interval now permits four search slices
before another pass. The next three searches assign `1`, `2` and `3`,
completing the model on request seven. The fixed policy instead restarts
after the second of those searches and reaches UNKNOWN after another
unproductive pass on request eight. Search only finishes in three
requests.

On the extended SAT fixture, a productive first pass adds three clauses.
The increasing policy keeps its two-slice interval, then doubles it after
a subsequent unproductive pass. Four searches suffice to finish the
model. The fixed policy reaches its 64-request limit. On the UNSAT
fixture, both inprocessing policies conclude after a productive pass.
These examples show that the interval mitigates the repeated restarts
while leaving opportunities to add useful clauses. The search-only
policy concludes on all eight configurations, so a larger development
comparison is needed before evaluating runtime formally.

## Reproduce the comparison

Use the [pinned Linux toolchain](../../../README.md#build-and-run-sattle)
and export `DRAT_TRIM` as described in the
[external checker walkthrough](../issue-13/WALKTHROUGH.md#build-the-pinned-checker).

```sh
bazel test --jobs=1 //working:inprocessing_interval_test \
  --nocache_test_results --test_strategy=standalone \
  --test_env=DRAT_TRIM --test_timeout=1800 --test_output=all
```

The driver runs each of the three policies twice on every configuration.
The candidate goes to stdout and the request trace to stderr. Each trace
row records the requested budget, work during the call, actual pass
attempts and additions, the decision level before and after the call,
and the resulting status. The driver compares both attempts and checks
the certificates against the original formula.

For a single configuration, run each policy with an eight-request host
limit, one decision per slice and an eight-attempt pass budget.

```sh
for policy in fixed-inprocessing increasing-inprocessing no-inprocessing; do
  bazel-bin/working/session_candidate \
    working/tests/fixtures/inprocessing-noop.cnf "$policy" 8 1 8
done
```

The [evidence](EVIDENCE.md) reports the actual outcomes for the complete
matrix and the [transcript](TRACE.txt) contains the recorded attempts.
