# Shorten a clause before search

The working engine can add a shorter clause at decision level zero if
unit propagation proves that the earlier clauses imply it. This pass is
called clause vivification. Consider two input clauses over three variables.

```text
(a ∨ b ∨ c)
(a ∨ b ∨ ¬c)
```

The engine visits the literals in the first clause in stored order.
Removing a leaves (b ∨ c). Assume b and c are false to test that clause.
The first input clause forces a to be true and the second is already
satisfied. Propagation finishes without a conflict, so the engine keeps
the database as it was. Removing b also yields a candidate the engine
cannot justify.

The third candidate is (a ∨ b). Under the assumptions that a and b are
false, the first input clause forces c and the second forces ¬c. This is
a reverse unit propagation (RUP) check. The conflict under those
assumptions establishes that the earlier clauses imply (a ∨ b).

With a budget of two attempts the pass returns before testing (a ∨ b).
With a budget of three it appends (a ∨ b) and installs watches on a and b.
A later decision that sets a to false makes the new clause force b. The
clause ID stored as b's reason also identifies the addition in proof
order. Restarting search retains the clause and its watches.

Candidates that match an existing clause by literal content consume no
attempts. The temporary assumptions used by the RUP check never enter
the live trail. The engine finishes any propagation triggered by an
addition even when it has used its last attempt. An accepted unit can
therefore produce a root conflict before the pass returns.

The [task evidence](EVIDENCE.md) lists the fixtures, commands and proof
boundaries. The [strategy request](https://github.com/ozanerdem/sattle/issues/30)
that will expose preprocessing is tracked separately.
