# Give search more time before resuming capped simplification

The [previous exploration](../issue-62/EVIDENCE.md) let search proceed
without scheduled restarts or simplification after a pass at the 64-slice
cap added nothing. It resumed scheduling as soon as a search call learned
a clause. On the seven-pigeon, six-hole formula `php-7-6`, only three to
five search calls separated 62 reactivations, and every postponed pass
added nothing.

## Require both search slices and learning

The [test-only candidate](../../../working/tests/session_candidate.rt)
uses the same increasing interval until a pass at 64 slices adds nothing.
It then suspends further scheduled passes and explicit restarts. During
suspension, it counts search calls and remembers whether any reported
`Work.learned > 0`.

For example, with a minimum of 16 slices, learning on the fourth search
call satisfies the learning condition. The strategy continues searching
until the sixteenth call. If no call has learned a clause by then, it
continues until the first one that does. Once both conditions hold and
the session is still searching, it requests a postponed pass, restarting
first if the session is above decision level zero. Terminal status ends
the strategy, including after the restart. An empty postponed pass starts
a new suspension with the counter and learning condition cleared. A
productive pass restores the regular interval of two slices.

The two candidate minimums are 16 and 64 search calls. The immediate
reactivation rule from issue #62 is equivalent to a minimum of one call.
The increasing policy doubles its interval after an empty pass, up to
64 slices, and never suspends. The search-only control makes no scheduled
restart or simplification requests.

## Run the matched comparison

Reuse the [four tracked formulas](../../../working/tests/fixtures/inprocessing-larger)
from issue #62. Both cap controls contain a single clause `1 2 0`, with
64 or 65 declared variables. The two pigeonhole formulas have six
pigeons and five holes, and seven pigeons and six holes. The controls are
SAT and the pigeonhole formulas are UNSAT.

Use the [pinned Linux toolchain](../../../README.md#build-and-run-sattle)
and [external checker](../issue-13/WALKTHROUGH.md#build-the-pinned-checker).
From the repository root in the Linux guest, with `DRAT_TRIM` set to the
checker executable, run the following commands.

```sh
python3 -B working/tests/generate_inprocessing_panel.py --check
python3 -B working/tests/test_inprocessing_deferred_driver.py
bazel test --jobs=1 //working:inprocessing_minimum_test \
  --nocache_test_results --test_strategy=standalone --test_env=DRAT_TRIM \
  --test_timeout=1800 --test_output=all
```

The [panel driver](../../../working/tests/inprocessing_minimum_test.py)
runs the increasing, search-only, immediate-reactivation, 16-slice and
64-slice policies in order on each formula. The controls allow 256 host
requests and the pigeonhole formulas allow 512. Every policy searches
one positive decision at a time. Each pass has a budget of eight
attempts. The driver grants each primary or replay 25 seconds, including
certificate checks, with a 1790-second panel deadline. Each primary is
followed by a replay starting from a fresh load.

To inspect a candidate's requests separately, build the binaries and run
it on a tracked formula.

```sh
bazel build --jobs=1 //working:session_candidate //certificate:check
bazel-bin/working/session_candidate \
  working/tests/fixtures/inprocessing-larger/php-7-6.cnf \
  deferred-16-inprocessing 512 1 8
```

The panel validates the request sequence and work counters, checks each
completed model or refutation against the original formula, and compares
candidate and trace bytes between primary and replay. An UNKNOWN result
at the request limit has no certificate. See [EVIDENCE.md](EVIDENCE.md)
for the matched results and [TRACE.txt](TRACE.txt) for the request traces.

## What happened

Both minimums reach SAT on the 65-variable control after one empty
capped pass and 65 additional search calls. They preserve the two
productive passes and verified refutation on `php-6-5`.

On `php-7-6`, the 16-slice policy reactivates 13 times and obtains one
productive pass. The 64-slice policy reactivates three times and obtains
one productive postponed pass and one productive regular pass. Its
requests and work counts match the increasing policy on this formula.
All five policies reach UNKNOWN at the host request limit. The
[work counts and reactivation records](EVIDENCE.md#reactivation-on-php-7-6)
show how the minimums reduce repeated unproductive passes.
