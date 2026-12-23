# Why normalization keeps the same models

Consider a formula that declares variables 1 through 3.

```text
p cnf 3 2
1 1 0
2 -2 0
```

The working database keeps `1 0` and omits the second clause. The
assignment `1 -2 -3` satisfies both formulas. Changing variable 1
to false falsifies both. Changing the unused variable 3 has no effect
on either formula, and both still take an assignment to all three
declared variables.

For the first clause, the constructor proposes `1 0` and supplies the
position of an equal retained literal for each original occurrence.
Both copies of `1` map to position 0 in the retained clause. The retained `1` maps back to the
first `1` in the original. The CNF library checks both maps. A literal
that satisfies one clause therefore also satisfies the other.

For the second clause, the constructor proposes skipping it and points
to the two occurrences of variable 2 with opposite signs. The library checks both positions,
the variable index and the signs. Every assignment satisfies at least
one of the two literals. An empty clause has no such pair, so it stays
in the database and makes both formulas unsatisfiable.

The [database check](../../../cnf/src/normalization.rt) reads the two steps
alongside the original clauses. The first step consumes the next proposed
output clause. The second consumes no output clause. The check accepts
after accounting for every input clause, output clause and step, with the
declared count still 3. The [constructor](../../../working/src/lib.rt)
builds the working database from that accepted output.

The [formula theorem](../../../cnf/proofs/Normalization.antt) takes
the relation established by the database check and proves both directions
of satisfaction for any total assignment over the declared range. The
[evidence](EVIDENCE.md) records the proof boundary and the paths tested.

After initialization, an implication must preserve every model
consistent with the preceding trail. A decision restricts that set
to models consistent with the chosen value. Learning must preserve
the database's model set by adding only entailed clauses. Undo and
restart must restore the intended trail while keeping the learned
clauses. These operations have their own proof obligations.
