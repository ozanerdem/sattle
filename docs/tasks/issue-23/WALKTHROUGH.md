# Check the shared CNF semantics

Consider a formula that declares two variables and has one clause
containing only the positive literal for variable 1.

```text
p cnf 2 1
1 0
```

A total assignment gives both variables a Boolean value. This formula
requires variable 1 to be true and accepts either value for variable 2.
The [AnTT example](../../../cnf/proofs/Examples.antt) checks both assignments
against the same formula. The declaration determines the assignment
domain even when a variable never occurs in a clause.

The [semantics](../../../cnf/specs/Lib.antt) define clause satisfaction
as the existence of a satisfied literal. An empty clause has no such
literal. Formula satisfaction requires every member clause to hold, so a
formula that contains an empty clause is false under every assignment.
A formula with no member clauses satisfies the requirement for every
assignment. The proofs cover every declared count, including zero.

After decoding a literal from input, [`decode_literal`](../../../cnf/src/lib.rt)
checks that its magnitude is in the declared range. For a count of 2,
`-2` succeeds with variable 2 and negative polarity. `-3` and `0`
are outside the range. The magnitude of `i64::MIN` is one greater than
`i64::MAX`, the largest supported count. Computing that magnitude
as an unsigned integer allows the converter to reject it without
overflow.

After [bootstrapping the pinned compiler](../issue-8/WALKTHROUGH.md),
run these from the repository root in the amd64 Linux environment.

```sh
bazel build --jobs=1 //cnf:cnf
bazel test --jobs=1 //cnf:cnf_test --test_output=all
```

The build checks the conversion contract, the two empty cases, and the
example with an unused variable. The runtime harness exercises the
numeric boundaries. [Verification evidence](EVIDENCE.md) records the
inputs and the deliberate failure that checks the proof gate.
