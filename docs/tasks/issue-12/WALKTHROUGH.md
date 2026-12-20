# Follow watched propagation through a conflict and undo

[The working solver](../../../working/src/lib.rt) uses two watched literals
in every clause of length two or more. If an assignment falsifies a
literal, propagation looks up just the clauses watching that literal.
The clause IDs still refer to the normalized working database. Moving a
watch changes where the clause is indexed and leaves its literals in
their original order.

## Load a formula and try a decision

The [conflict and undo test](../../../working/src/tests.rt) uses the
following DIMACS formula. Working clause IDs start at zero.

```text
p cnf 5 6
5 0
1 3 4 0
1 2 0
1 -2 0
1 3 0
1 -4 0
```

1. Loading the formula sets variable 5 to true at level zero, with clause
   0 as its reason. Processing that trail entry visits no watches. The
   other clauses initially watch their first two literals.
2. Decide that variable 1 is false. Propagation visits clauses watching
   literal `1`. In clause 1, it moves the watch from `1` to `4`, which
   is still unassigned.
3. While processing the same watch list, clauses 5 and 2 imply `-4` and
   `2`, respectively. Each reason was unit under the trail just before
   its implication. Clause 3 now has both literals false and is reported
   as the conflict. Clause 4 is still in the list for literal `1`.
4. Undo removes the decision and its implications. The trail again
   contains only `5`, and clause 1 still watches `3` and `4`.
   Deciding that variable 1 is true now reaches closure.

The conflict call visits four watches. It completes zero trail entries
because it stops partway through the first pending assignment. Repeating
the call before undo returns clause 3 without further work. A decision
while that conflict is pending fails without changing the trail.

## Call the working solver

`Propagator::load` takes a normalized working database and returns the
state and the root propagation result. Read the assignments, clause IDs,
and cursor through `trail()`. A successful `decide` starts a new level
with one pending assignment. Call `propagate` to reach closure or get a
conflicting clause ID. `undo_level` may also discard a pending decision
before propagation runs. At root it returns `AtRoot` and preserves the
current state.

See the [test commands and results](EVIDENCE.md) for the full-scan
comparison and the tests that check the reported reasons.
