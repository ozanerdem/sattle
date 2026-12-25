# Simplify at root between searches

A strategy can call `inprocess(attempts)` after its first accepted
search, when the session is still searching at decision level zero
with propagation complete. The pass checks shorter clauses using
[bounded vivification](../issue-29/WALKTHROUGH.md). Each new clause
enters the working database after the engine establishes that the
earlier clauses imply it by reverse unit propagation.

## Keep the clauses found during search

Load the following formula. The last clause assigns variable `6`
at level zero. A minus sign negates the following variable.

```dimacs
p cnf 6 5
-1 2 0
-1 -2 0
3 4 5 0
3 4 -5 0
6 0
```

Use a one-decision search slice with `+1` as the first literal. The
first two clauses force incompatible assignments to `2`. Conflict
analysis derives the unit clause `(-1)` and returns to level zero,
where that unit becomes the reason for assigning `-1`.

Make a decision of `-2`. The session is now above root. A pass at
this point would be rejected. Restarting removes that decision and
keeps both root assignments, including the implication of `-1`.

Call `inprocess(1)`. The candidate `(2)` is not implied by the formula,
so no clause is added. The next call, `inprocess(5)`, can reach the
candidate `(3 4)` by removing `5` from the third input clause. If
both `3` and `4` were false, the third and fourth clauses would force
opposite values of `5`. The engine adds `(3 4)` at clause ID `6`,
after the five input clauses and the learned unit at ID `5`.

The next pass has the same root assignments and recognizes the
shorter clause already in the database. When search resumes with a
decision of `-3`, clause `6` forces `4`. The reason for that assignment
is the clause just added during inprocessing. Earlier clause IDs and
root reasons remain available throughout.

## A pass can conclude UNSAT

The [refutation fixture](../../../working/tests/fixtures/inprocessing-conflict.cnf)
starts with the same two clauses that force `-1` and adds four clauses
that conflict when `3` is true or when it is false. Search learns `-1`,
then makes a decision of `+6` and restarts. Inprocessing checks three
candidates. The last check justifies adding `(4)`, which forces `3`
and produces a root conflict.

The session uses the accumulated clauses from search and inprocessing
to produce this refutation in derivation order.

```text
-1 0
4 0
0
```

The standalone checker reads the original input and verifies each line
against the clauses available before that line. The final empty clause
establishes UNSAT for that input. The session also checks a SAT model
when a pass assigns all declared variables without conflict.

## Request passes from a strategy

Import [`SimplifyingSession`](../../../working/src/strategy.rt) to call
`inprocess` on the strategy's session handle. The same trait provides
preprocessing through `PreprocessingSession`. A strategy requesting
a pass above root first calls `restart` and checks that the session is
still searching. Search can also return directly to root after conflict
analysis, as in the first slice above.

The returned `PreprocessWork` counts candidates and additions in the
current pass. Every accepted pass spends one host request and the
session adds its propagation and conflicts to cumulative work. If the
last request resolves the formula, the checked conclusion survives.
If it leaves the formula unresolved, the session reports UNKNOWN.
With more requests available, the strategy can search again or ask
for another pass, even after an earlier pass adds nothing.

The [verification record](EVIDENCE.md) describes the specific sequences
and how their state and evidence were checked.
