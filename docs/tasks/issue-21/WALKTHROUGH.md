# Check both strategies on every two-variable fixture

The test includes a formula with no clauses and two declared variables.
Every assignment satisfies it, so each strategy must return a model
that gives values for both variables. It also includes the formula with
all four binary clauses. Each binary clause rules out one assignment,
so together they rule out all four. Each strategy must return a
refutation for that formula.

The [matrix driver](../../../working/tests/two_variable_certification_test.py)
generates every subset of the four unit clauses and the four binary clauses.
Each bit in the subset number selects one clause, in this order.

| Bit | Signed literals |
| --- | --- |
| 0 | `1` |
| 1 | `-1` |
| 2 | `2` |
| 3 | `-2` |
| 4 | `1 2` |
| 5 | `1 -2` |
| 6 | `-1 2` |
| 7 | `-1 -2` |

For each formula, the driver evaluates the clauses at all four Boolean
assignments. The [Rattle producer](../../../working/tests/session_candidate.rt)
loads the generated DIMACS into a fresh session for each policy. Both
policies start with a slice of one decision and have up to 64 search
or restart requests. The producer writes the session's verdict and
candidate. The driver compares the verdict with the truth table and
passes the candidate and original DIMACS to the
[standalone checker](../../../README.md#check-a-certificate).

From the repository root in the [bootstrapped Docker environment](../issue-8/WALKTHROUGH.md#bootstrap-rattle-inside-the-container),
run the target with Python 3 on the test path.

```sh
bazel test --jobs=1 --test_output=all //working:two_variable_certification_test
```

The test requires all 512 runs to agree with the truth table and pass
certificate checking. Any UNKNOWN adds to the incomplete count and
fails the test. A failure lists the subset bits, policy, DIMACS and
candidate or diagnostic so the run can be reproduced. See the
[evidence](EVIDENCE.md) for the results and scope.
