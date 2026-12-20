# Check a model against the original formula

This formula declares two variables and has one clause that requires
variable 1 to be true.

```text
p cnf 2 1
1 0
```

Pass signed integers to `OriginalFormula::check_model` after decoding the
DIMACS input. A positive entry assigns true and a negative entry assigns
false. For this formula, `[1, -2]` and `[1, 2]` both pass. The header
declares variable 2, so `[1]` fails even though it satisfies the only
clause. The candidate takes no DIMACS terminator. Repeating the same signed
entry leaves its value unchanged, while `[1, 2, -2]` gives variable 2
conflicting values.

The [DIMACS method](../../../dimacs/src/lib.rt) passes the original clause
list as signed integers to the [CNF library](../../../cnf/src/model.rt).
The library checks the range of every candidate entry, confirms that each
declared variable has exactly one sign, and checks that every original
clause contains an entry that the candidate makes true. It checks a
formula with zero clauses by validating the candidate alone. The empty
candidate therefore passes for `p cnf 0 0`. An empty clause has no literal
that can make it true, so a formula containing one always fails.

The call borrows the formula and candidate for its duration. It can run
immediately after decoding and returns a Boolean without keeping state
between calls.

The [model theorem](../../../cnf/proofs/Model.antt) connects this check to
the [shared definition of satisfaction](../../../cnf/specs/Lib.antt).
The [evidence](EVIDENCE.md) gives the proof build, parser integration
checks and truth-table fixtures. [Issue #10](https://github.com/ozanerdem/sattle/issues/10)
