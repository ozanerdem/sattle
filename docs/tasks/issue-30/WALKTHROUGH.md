# Request preprocessing before search

A strategy can ask Sattle to try shorter clauses once before its first
search. It supplies a budget for candidate clauses and receives two
counts. `attempts` counts candidates checked for implication.
`additions` counts shorter clauses the engine could justify and add.
The solver settles assignments forced by those clauses before the call
returns, so the strategy can inspect the assignments and decide whether
it still needs to search.

## When one attempt supplies a model

Load this formula, where a minus sign negates the following variable.

```dimacs
p cnf 2 3
1 2 0
1 -2 0
-1 2 0
```

Call `preprocess(1)` before calling `search`. The pass tries removing
`1` from the first clause. To test the candidate `(2)`, it assumes
`-2`. Under that assumption the first clause forces `1` and the last
clause forces `-1`. That conflict justifies adding `(2)` by reverse
unit propagation.

The new unit forces `2` at level zero. With `2` true, the second
clause forces `1`. The pass returns one attempt and one addition.
Both variables are assigned, and the session checks the model against
the original three clauses before reporting SAT. A policy that checks
the status before each search request makes no decisions in this run.

## When the policy needs to search

On `(1 2 3), (1 2 -3), (4)`, the third attempt adds `(1 2)`
and the session remains searching. If search tries `-1`, the added
clause forces `2`. Restart drops both assignments from that decision
level and keeps the added clause and the original root assignment
`4`. Future search can use the added clause again.

Call `Session::preprocess` directly or import
[`PreprocessingSession`](../../../working/src/strategy.rt) to make
the request through the handle passed to a strategy. The pass requires
a positive budget and an unfinished session at level zero. An accepted
pass or search closes the preprocessing window. A restart does not
reopen it. Rejected requests leave the session and its request allowance
intact.

An accepted pass consumes one host request. If that was the last
request, the session reports UNKNOWN only if the pass leaves the
formula unresolved. A total model or replayed root refutation takes
precedence.

The [verification record](EVIDENCE.md) shows how the same policy ran
with and without preprocessing and how each result was checked.
