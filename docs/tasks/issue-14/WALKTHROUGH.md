# Recover from a conflict by learning a clause

After a decision leads to a conflict, the working engine can derive a
clause, undo several decisions, and use the new clause to force an
assignment on the retained trail. This walkthrough follows that process
for a learned unit and for a clause that makes the engine jump over an
unrelated decision. [Issue #14](https://github.com/ozanerdem/sattle/issues/14)

## Learn a unit at level zero

Start with this DIMACS input. Each clause ends in `0`. A negative number
represents a negated variable.

```dimacs
p cnf 3 3
-1 2 0
-1 -2 0
1 3 0
```

Call `decide` with literal `1`, then call `propagate`. The clause
`(-1 2)` forces `2`. The next clause, `(-1 -2)`, is now false.
The trail records `(-1 2)` as the reason for assigning `2`. That reason
was unit just before the assignment, when `-1` was false and `2` was free.

Call `learn_from_conflict`. It starts from `(-1 -2)` and resolves it with
the reason for `2`. Resolution combines the two clauses and removes the
opposite literals `2` and `-2`. If `-1` were false, one clause would
require `2` and the other would require `-2`. Therefore `-1` must hold.

The resolvent has one literal from the conflict level. That literal
negates the assignment at the first unique implication point, or
first UIP. In this example the UIP is the decision itself. In a
separate fixture, deciding `1` first implies `2` and the conflict
depends on deductions from `2`. The learner derives `-2` and stops
even though `2` has a reason of its own.

Before changing the trail, the learner checks the proposed clause by
reverse unit propagation (RUP). It assumes `1` in fresh checker state
to see if the preceding database can refute the negation of `-1`.
The contradiction above suffices. The checker accepts the unit and the
engine removes the level-one trail, appends the clause and assigns
`-1` at level zero with the new clause as its reason.

| Point in the run | Decision level | Assigned literals |
| --- | --- | --- |
| After propagation reports the conflict | 1 | `1, 2` |
| After learning and assertion | 0 | `-1` |
| After the next propagation | 0 | `-1, 3` |

The assertion is already on the trail when learning returns.
A separate call to `propagate` processes that entry and forces `3`
using `(1 3)`. Variable 2 remains free. The fixture chooses `2` and
checks the resulting total assignment against the original formula.
It repeats the run with `-1` as the first decision and checks that the
second run reaches a model without a conflict.

## Jump over an unrelated decision

Use `(-3 4) (-1 -3 -4) (3 5)`. Decide `1`, `2`, and `3` in that
order, propagating after each decision. At level three, `3` forces
`4` and falsifies `(-1 -3 -4)`. Resolving on variable 4 gives the
learned clause `(-3 -1)`. Its only conflict-level literal is `-3`.
The other literal, `-1`, is false at level one. Jumping to level
one keeps `1` and removes the decisions `2` and `3` and the implication
`4`. The new clause is now unit because `-1` is false and `-3` is free.

The engine watches both literals and immediately assigns `-3` with
the new clause as its reason. Propagation then forces `5`. If the caller
undoes level one, both initial watched literals become free. The learned
clause keeps its ID. In the fixture, deciding `3` again from root makes
the watch on `-3` force `-1`, this time with the retained clause as its
reason. For clauses with more than two literals, the test also checks
that the second watch belongs to the highest retained level.

## Run the checks and inspect the contracts

Use the pinned compiler in the
[Linux Rattle environment](../../../README.md#use-docker-on-macos).

```sh
bazel test --jobs=1 //working:working_test --test_output=all
bazel build --jobs=1 //certificate:verified
```

The first command checks both traces. It compares learned clauses
against truth tables separately from assertions about levels and trails,
checks that the learned reason was unit before the assertion, and
exercises a second conflict that uses a previously learned reason.
It also confirms that a call before a reported conflict and a call on
a root conflict return errors with the engine state preserved.

The second command checks the proof for the RUP entry point. Its claim
concerns entailment of a decoded clause by the preceding decoded
database. The mutable engine's resolution order, watch maintenance,
backjump and pending propagation have fixture evidence. Root conflict
refutation logging is the next step.

1. Follow `learn_from_conflict` and `first_uip` to see which parts of the
   trail the learner reads before it changes the engine. [Working engine](../../../working/src/lib.rt)
2. Inspect `check_clause` and its ordered-addition test to see why the
   checker receives only preceding clauses. [RUP checker](../../../rup/src/lib.rt) · [RUP tests](../../../rup/src/tests.rt)
3. Compare the fixture outcomes and proof limits with the operation's
   contract. [Evidence](EVIDENCE.md) · [Engine contract](../../design.md#learn-from-a-conflict-above-root) · [Root refutation task](https://github.com/ozanerdem/sattle/issues/15)
