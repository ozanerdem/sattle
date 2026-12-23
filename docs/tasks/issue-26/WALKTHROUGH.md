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

For the first clause, the constructor supplies the position of an equal
retained literal for each original occurrence. Both copies of `1` map
to position 0 in the retained clause. The retained `1` maps back to the
first `1` in the original. The CNF library checks both maps. A literal
that satisfies one clause therefore also satisfies the other.

For the second clause, the constructor points to the two occurrences
of variable 2 with opposite signs. The library checks both positions,
the variable index and the signs. Every assignment satisfies at least
one of the two literals. An empty clause has no such pair, so it stays
in the database and makes both formulas unsatisfiable.

The [formula theorem](../../../cnf/proofs/Normalization.antt) combines
these two arguments for any number of clauses. It uses the same range
for the input and output and proves both directions of satisfaction.
The [constructor](../../../working/src/lib.rt) applies the checks before
it retains or omits each clause. The [evidence](EVIDENCE.md) records
which claims the proof establishes and which paths the tests exercise.

After initialization, an implication must preserve every model
consistent with the preceding trail. A decision restricts that set
to models consistent with the chosen value. Learning must preserve
the database's model set by adding only entailed clauses. Undo and
restart must restore the intended trail while keeping the learned
clauses. These operations have their own proof obligations.
