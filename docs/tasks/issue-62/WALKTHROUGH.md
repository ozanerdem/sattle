# Wait for learning after an unproductive capped pass

The [larger development comparison](../issue-60/EVIDENCE.md) showed why
an increasing interval can still lead to repeated restarts. The strategy
searches in one-decision slices. It requests a simplification pass after
two slices, doubles the interval whenever a pass adds no clauses, and
resets it to two after a productive pass. The interval stops growing at
64 slices.

For the control containing just `1 2 0` and declaring 65 variables,
search must assign every variable to produce a model. The increasing
policy discards its decisions at the end of each 64-slice interval and
checks both potential unit clauses. Neither follows from the formula.
The policy can consequently repeat this sequence until its request
limit expires. On the larger pigeonhole formulas, however, search can
learn clauses and passes at the cap can add clauses.

## Change when the next pass occurs

The [test-only candidate](../../../working/tests/session_candidate.rt)
uses the same interval until a pass scheduled at 64 slices finishes
without adding a clause. It then suspends scheduled passes and their
explicit restarts. The candidate continues to request searches of one
positive decision each. When one of these requests reports a positive
`Work.learned` count and the session is still searching, the candidate
immediately requests the postponed pass. It restarts first if the
session is above decision level zero.

A productive postponed pass resets the interval to two. A postponed
pass that adds nothing suspends scheduling again. A terminal status
ends the strategy, including when the search that learned a clause
also ended the session. Learning reported during a restart does not
reactivate scheduling.

## Reproduce the comparison

The four tracked inputs are in
[`inprocessing-larger`](../../../working/tests/fixtures/inprocessing-larger).
The two cap controls differ only in their declared number of variables.
The two pigeonhole formulas have six pigeons and five holes, and seven
pigeons and six holes. Both are UNSAT. The control limits are 256 host
requests, and the pigeonhole limits are 512.

Use the [pinned Linux toolchain](../../../README.md#build-and-run-sattle)
and [external checker](../issue-13/WALKTHROUGH.md#build-the-pinned-checker).
From the repository root in the guest, run these commands.

```sh
python3 -B working/tests/generate_inprocessing_panel.py --check
python3 -B working/tests/test_inprocessing_deferred_driver.py
bazel test --jobs=1 //working:inprocessing_deferred_test \
  --nocache_test_results --test_strategy=standalone --test_env=DRAT_TRIM \
  --test_timeout=1800 --test_output=all
```

The [driver](../../../working/tests/inprocessing_deferred_test.py) runs
the unchanged increasing policy, search alone, and the deferred policy
in that order on each input. Each attempt gets at most 25 seconds,
including independent certificate checks. The whole comparison has a
30-minute bound. Each primary run is followed by a replay from a fresh
load. The driver checks the request trace and terminal status and
compares candidate and trace bytes on replay. It checks each completed
certificate against the original formula, including an external RUP
check for UNSAT. An UNKNOWN result at the host limit has no certificate.

For the 65-variable control, you can inspect the candidate trace
separately after building the binaries.

```sh
bazel build --jobs=1 //working:session_candidate //certificate:check
bazel-bin/working/session_candidate \
  working/tests/fixtures/inprocessing-larger/cap-65.cnf \
  deferred-inprocessing 256 1 8
```

The manual test also checks the certificate and replay. The full
comparison and its limits are in [EVIDENCE.md](EVIDENCE.md).

## What happened

On cap-64, both inprocessing policies reached SAT before requesting a
pass at the cap. On cap-65, the deferred policy made one unproductive
capped pass and then searched for 65 uninterrupted decisions. Its
model passed the checker. It made no further explicit restarts.

On php-6-5, the first capped pass added two clauses and both policies
made the same requests. Their refutations passed both checkers. On
php-7-6, search learned clauses soon after each unproductive capped
pass. For example, after the first such pass, three searches reported
zero learned clauses. The fourth learned two and triggered a restart
and another unproductive pass. The candidate reactivated 62 times,
without adding a clause. All three policies returned UNKNOWN at the
512-request limit. These outcomes suggest that learning alone is too
permissive a trigger on this input. See the [matched work counts and
trace analysis](EVIDENCE.md#certificates-replays-and-work-counts).
