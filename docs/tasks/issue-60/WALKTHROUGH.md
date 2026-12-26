# Compare increasing intervals on larger formulas

In [issue #58](../issue-58/EVIDENCE.md), increasing the number of search
slices between inprocessing passes let search complete two small SAT
formulas where a policy with a fixed interval repeatedly restarted.
Search alone concluded all eight configurations. The experiment also
left two questions open. Can the passes add clauses that reduce search
work on larger formulas? What happens when the search interval stops
growing?

The three policies use the same solver and request limit. Each search
slice permits one positive decision. The fixed policy schedules a pass
every two slices. The increasing policy doubles the interval after a
pass adds no clauses, up to 64 slices, and returns to two after a pass
adds a clause. Both policies restart before a scheduled pass if the
decision level is above zero. Each pass permits eight attempts. Search
only makes no explicit restart or simplification requests.

## Select the development inputs

The [panel generator](../../../working/tests/generate_inprocessing_panel.py)
produces eight CNFs with known verdicts and two boundary controls. It
includes a formula made of six disjoint copies of the small SAT fixture
from #58, two formulas satisfied by a planted assignment, and five
pigeonhole formulas. Each pigeonhole formula requires every pigeon to
occupy at least one hole and prevents two pigeons from sharing a hole.

The eight development cases use 512 host requests per policy. The
boundary controls use 256 and differ only in their declared variable
count.

```text
p cnf 64 1
1 2 0
```

```text
p cnf 65 1
1 2 0
```

The single clause permits many models but neither of its unit
subclauses follows from it. A pass cannot shorten the clause by
reverse unit propagation. A complete model must assign every declared
variable, including those absent from the clause.

## Reproduce the comparison

The [test-only driver](../../../working/tests/inprocessing_larger_test.py)
runs each policy on each formula and then repeats it from a fresh load.
The solver emits the candidate to stdout and its request trace to
stderr. The driver compares both streams on the replay. It checks the
model or refutation against the original input with the standalone
checker, and checks every UNSAT refutation again using the external
RUP checker. The constructions supply known verdicts without enumerating
assignments.

Use the [pinned Linux toolchain](../../../README.md#build-and-run-sattle)
and [external checker](../issue-13/WALKTHROUGH.md#build-the-pinned-checker).
From the repository root, check that the generated inputs match the
tracked fixtures and run the explicit manual target.

```sh
python3 -B working/tests/generate_inprocessing_panel.py --check
bazel test --jobs=1 //working:inprocessing_larger_test \
  --nocache_test_results --test_strategy=standalone \
  --test_env=DRAT_TRIM --test_timeout=1800 --test_output=all
```

Each primary or replay attempt has a 25-second deadline that includes
its certificate checks. The driver stops initiating attempts when its
global deadline expires and records any incomplete attempts. A host
request limit can yield UNKNOWN even when the attempt finishes within
the wall-clock deadline.

For one control, run all three policies directly after building the
candidate and checker.

```sh
bazel build --jobs=1 //working:session_candidate //certificate:check
for policy in fixed-inprocessing increasing-inprocessing no-inprocessing; do
  bazel-bin/working/session_candidate \
    working/tests/fixtures/inprocessing-larger/cap-65.cnf "$policy" 256 1 8
done
```

The direct invocation prints the candidate and trace. The manual test
adds independent verification, replay, and the full panel report.

## What happened as the interval reached 64

On both controls, each pass tried to add the two unit subclauses and
added neither. Each restart discarded the decisions. With 64 declared
variables, the increasing policy completed its model during the first
64-slice interval. Its final search returned SAT at decision level
64, so the policy made no further restart or pass requests.

The 65-variable control needed one more decision. At level 64, the
session was still searching, so the policy restarted and repeated the
unproductive pass. The interval stayed at 64. This sequence happened
twice, after which another 52 search slices exhausted the 256 host
requests with UNKNOWN. Search only completed both controls.

The larger inputs also exercised productive passes at expanded
intervals. On the six-pigeon, five-hole formula, a pass scheduled
after 64 slices added two clauses. The next interval returned to two.
The increasing policy eventually reached UNSAT and verified its
refutation. Search only reached UNSAT with the same number of conflicts
and learned clauses, using fewer decisions and host requests.

On the four-pigeon, three-hole formula, a productive pass after an
interval of four preceded a verified refutation with fewer conflicts
and learned clauses than search only. The increasing policy used
three more host requests. In total, increasing and search only
concluded seven of the eight development cases. Fixed concluded one.

Keep the increasing policy experimental. The [evidence](EVIDENCE.md)
records the work counts for all three policies, and the [trace](TRACE.txt)
shows how each policy spent its request budget.
