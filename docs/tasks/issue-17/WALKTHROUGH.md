# Restart or stop a working solver session

Use `restart()` to resume from level zero with what the solver has
learned. Use `stop()` to end an unfinished session with `Status::Unknown`.
Both methods act on the same session used for `search()` and inspection.

## Restart after learning

The [session tests](../../../working/src/session/tests.rt) load a formula
whose unit clause forces variable 1 true, then whose clause `(-1 2)`
forces variable 2 true. Both assignments are at level zero, before any
decision.

1. A positive search with a limit of one decision tries variable 3.
   The clauses `(-3 4)` and `(-3 -4)` require opposite values for
   variable 4. The solver learns `(-3)` and assigns it at level zero.
2. A second positive search tries variables 4 and 5. The clauses
   `(-4 -5 6)` and `(-4 -5 -6)` conflict under those decisions.
   The solver learns `(-5 -4)`, returns to the decision on variable 4,
   and uses the new clause to imply `-5`. One more positive search
   decides variable 6 at the next level.
3. `restart()` drops those two levels. The trail keeps `1, 2, -3` and
   the clause ID that explains each assignment. Both learned clauses
   stay in the database in derivation order. Propagation is already
   closed on the retained trail, so the call reports zero new work.

The next negative search can choose variable 4 again. The session checks
the final model against the original formula. A variant adds all four
binary clauses over variables 7 and 8. That run ends in a level-zero
conflict and replays its refutation against the original clauses. The
two additions learned before restart still appear first, followed by
the last learned unit and the empty clause.

## Stop or reject a request

`stop()` accepts any searching session, including one at level zero.
It sets the status to UNKNOWN, adds no work, and keeps the trail and
learned clauses in the session. Read the current
level and counts with `inspect()` or look up an assignment with
`value()`. UNKNOWN makes no claim about whether the formula has a model.

A restart while searching at level zero returns `RestartAtRoot`.
Once the session reaches SAT, UNSAT, UNKNOWN or Failed, all three
mutating methods return `NotSearching`. Each rejection preserves
the full session, including any checked model or proof.

See the [session contract](../../design.md#session-methods-and-ownership)
and [verification record](EVIDENCE.md).
[Issue #17](https://github.com/ozanerdem/sattle/issues/17)
