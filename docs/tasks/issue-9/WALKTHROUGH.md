# Parse a DIMACS formula and retain its input

Pass the input to `dimacs::load` using a reader positioned at the start
of the formula. The loader reads to EOF and returns the decoded formula
with the bytes it read. If the bytes are already in memory, pass the
owned byte buffer to `dimacs::decode`.

```text
c four declared variables
p cnf 4 3
1 1
-1 0 2 -3 0 0
```

The header declares four variables and three clauses. The first zero ends
the clause `(1, 1, -1)`, even though its literals span two lines. The
next zero ends `(2, -3)`, and the last zero ends an empty clause. Variable 4
belongs to the declared range even though it appears in no clause. The
formula stores both copies of literal 1 and keeps the first clause even
though it contains both signs of variable 1.

Calling `bytes()` on the result returns the input as read, including
the comment, spaces and line endings. The same byte sequence can be
passed to a separate checker. The stdin test reads a fixture from a file,
then pipes it over stdin and compares both returned byte sequences with
the fixture.

Deleting the last zero produces two completed clauses instead of the
declared three and yields `ParseError::ClauseCountMismatch`. If clause
data arrives before the header, the decoder reports
`ParseError::ClauseBeforeHeader` because it has no declared range for the
literal indices. The loader returns a read or parse error without a
formula. The loader and decoder have no persistent state, so a second call
starts with its own input.

See the [decoder tests](../../../dimacs/src/tests.rt) for the two
zero-variable cases and the [evidence](EVIDENCE.md) for the verification
commands and results.
