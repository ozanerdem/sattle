# How the assignment trail undoes a decision

Sattle keeps the decoded input for checking answers. The working database
keeps the same declared variable range and makes its own copy of the
clauses. A clause `1 1 0` becomes the unit clause `1 0`, and a clause
`2 -2 0` can be skipped because it is always true. An empty clause stays
in the database because it is always false. Each retained clause gets a
zero-based ID in input order.

The trail records assigned literals in order. Each entry carries its
decision level and, for an implication, the ID of the clause that forced
it. The caller establishes that the reason clause was unit under the
preceding assignments. The trail checks that the ID exists in its database
and that the literal names an unassigned variable in the declared range.

## Undo two nested decisions

The [runtime fixture](../../../working/src/tests.rt) uses these clauses.

```dimacs
p cnf 5 3
1 0
-2 3 0
-4 5 0
```

The test records `1` at level zero with clause `0` as its reason. It
then decides `2` at level one, making clause `1` unit and forcing `3`.
Deciding `4` at level two makes clause `2` unit and forces `5`. The
fixture supplies those implications directly.

The propagation cursor is the zero-based index of the next entry to
process. The caller advances it after processing that entry. A decision
requires the cursor to be at the end of the trail. Undo can run with an
entry still pending.

| State | Trail in order | Next index | Next literal |
| --- | --- | --- | --- |
| After processing `4` | `1, 2, 3, 4, 5` | 4 | `5` |
| After undoing level two | `1, 2, 3` | 3 | None |
| After undoing level one | `1` | 1 | None |

Each undo removes the decision and its implications. It also clears their
assignment lookups and moves the cursor back to the end of the retained
prefix if it was farther along. Clause IDs remain valid, so the root
entry still points to clause `0`. An attempt to undo at level zero
returns an error and leaves the trail intact. A future restart can use
repeated undo to return to that root prefix.

See the [verification evidence](EVIDENCE.md) for the fixture checks and
their limits.
