# Replay a sequence of strategy calls

The session tests save each method call with its arguments, response and
the session view after the call. The view reports status, decision level,
assignment count and cumulative work. A second session starts from the same
DIMACS input and request limit and runs the recorded calls in order. Replay
uses the saved arguments directly, so it can reproduce the sequence without
asking the strategy or the seed generator to choose another call.

For example, one test searches first with `+3` and learns `-3` at level zero.
The next search chooses `+4`, leaves the session above level zero and returns
zero conflicts. The test strategy keeps searching because the second call
had no conflict. The cumulative count is still one. A third search with
`+5` causes a conflict and leaves search above level zero, so this time the
strategy calls `restart()`. After restart, a search with negative override
`-4` observes variable 4 assigned false, even though its fallback polarity
is positive.

The tests compare completed SAT and UNSAT verdicts with truth tables and
check their certificates. A test that stops early expects UNKNOWN and
can still read the assignments and counters. It also checks that search,
restart and stop return `NotSearching` and leave the session intact.

## Reduce the injected mismatch

The test harness changes one recorded response. After a search chooses
`+3`, the clause `-3 1` forces variable 1 to true. The recording reports
false on `value(1)`. Replay on a fresh session returns true and detects
the mismatch. The five declared variables stay in range throughout
reduction, so surviving calls keep their original arguments.

| Fixture | Clauses | Calls | Saved inputs |
| --- | ---: | ---: | --- |
| Original | 3 | 7 | [CNF](fixtures/original.cnf), [trace](fixtures/original.trace) |
| Reduced | 1 | 2 | [CNF](fixtures/reduced.cnf), [trace](fixtures/reduced.trace) |

The reducer tries removing one clause or one call at a time. Each trial
records and replays the remaining calls. It keeps a deletion only when
the trace still reports false at `value(1)` and replay returns true.
Removing `-3 1`, the signed search call or the value lookup prevents that
mismatch. The fixtures use the negative-first test schedule, slice 1 and
seed 22. The seed chooses an extra value lookup in the original trace.

Run the working test target from the repository root after
[bootstrapping Rattle](../../../README.md#build-and-run-sattle).
The test prints both CNFs and traces after verifying that they reproduce
the mismatch. Compare the printed versions with the four saved files.

```sh
log=$(mktemp)
bazel test --jobs=1 --nocache_test_results --test_output=all //working:working_test \
  > "$log" 2>&1 && python3 - "$log" <<'PY'
from pathlib import Path
import sys

log = Path(sys.argv[1]).read_text()
markers = ("Original CNF", "Original trace", "Reduced CNF", "Reduced trace", "End replay fixture")
names = ("original.cnf", "original.trace", "reduced.cnf", "reduced.trace")
for start, end, name in zip(markers, markers[1:], names):
    emitted = log.split(start + "\n", 1)[1].split(end + "\n", 1)[0]
    assert emitted == (Path("docs/tasks/issue-22/fixtures") / name).read_text(), name
    print(f"{name} matches")
PY
```

See [test evidence](EVIDENCE.md) for the inputs, checks and limits.
