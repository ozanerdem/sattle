# Isolate the final productive simplification pass

In [issue #66](../issue-66/EVIDENCE.md), the increasing-interval
strategy obtains a refutation of `php-7-6`, the CNF encoding seven
pigeons in six holes. Its 725th request is an inprocessing pass that
adds four clauses, propagates 15 assignments and reaches a root
conflict. [Issue #68](../issue-68/EVIDENCE.md) found that executing the
first productive pass left the subsequent search work unchanged.
Here the question is whether the pass that concludes UNSAT saves work
compared with searching from the same state.

## Recreate the state before the final pass

The [test-only strategy](../../../working/tests/session_candidate.rt)
starts with one positive decision per search call. It requests up to
eight simplification attempts after every two search calls, doubles
the interval after an empty pass up to 64, and restores the interval
of two after a pass adds a clause. Before each pass, it restarts if
above decision level zero.

Both alternatives follow this schedule until just before its 35th
pass. The first 724 requests must match the increasing-interval
primary run from [issue #66](../issue-66/TRACE.txt), including all
34 preceding passes. Request 724 is a search call that backjumps to
level zero and finishes propagation. The
[driver](../../../working/tests/inprocessing_single_pass_test.py)
also checks the status, search availability, decision level,
cumulative search work, assigned count and value of every variable
at this boundary.

## Change one request and verify both conclusions

- **Execute pass.** Invoke `inprocess(8)` at request 725. Its work and
  terminal UNSAT status must match the source record.
- **Omit pass.** Continue searching immediately from the shared root
  state.

Any searching alternative continues with one positive decision per
search call and no further explicit restarts or simplification
requests. Each has room for 1,323 such calls, so the host limits are
2,048 and 2,047 for the execute and omit arms. The extra pass is
included in the execute arm's work.

Each arm runs twice from a fresh session. The driver checks every
completed certificate against the original CNF with the standalone
checker, and checks UNSAT refutations with external DRAT-trim in RUP
mode. The candidate and trace must match byte-for-byte on replay.
Each attempt, including checks, has a 25-second deadline within the
joint 120-second experiment limit.

In the [pinned Linux environment](../../../README.md#build-and-run-sattle),
set `DRAT_TRIM` to the executable described in the
[checker walkthrough](../issue-13/WALKTHROUGH.md#build-the-pinned-checker).
Run from the repository root.

```sh
python3 -B working/tests/test_inprocessing_single_pass_driver.py
bazel test --jobs=1 //working:inprocessing_terminal_pass_test \
  --nocache_test_results --test_strategy=standalone --test_env=DRAT_TRIM \
  --test_timeout=140 --test_output=all
```

See [EVIDENCE.md](EVIDENCE.md) for the measured work, independent
checks and interpretation, and [TRACE.txt](TRACE.txt) for the raw
results.

## What happened

The 724-request prefix leaves 24 variables assigned at root. For
example, variable 11 is true and variables 7, 8, 9, 10 and 12 are
false. The selected pass adds four clauses, including
`7 8 9 11 12 0`, and settles its implications until it finds a
root conflict. When the strategy skips this pass, the next search
call also obtains a refutation. The two alternatives both spend
one additional host request. The pass substitutes six RUP checks
and four additions for one additional decision and some search
propagation and conflict analysis.
