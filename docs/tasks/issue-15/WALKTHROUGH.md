# Check a refutation emitted after learning

The four-clause fixture contains every binary clause over variables 1 and 2.
At level zero, none of the clauses forces an assignment. Let the engine
decide that variable 1 is true. The clauses `-1 2` and `-1 -2` now force
opposite values for variable 2. The engine learns the unit `-1`, returns
to level zero, and assigns variable 1 false. The clauses `1 2` and `1 -2`
then force opposite values for variable 2 at level zero.

`Propagator::refute_root_conflict` returns the learned unit followed by
the empty clause. The fixture driver writes each addition on its own
line, with `0` ending the clause.

```text
-1 0
0
```

The checker assumes variable 1 true to test the addition `-1`. When unit
propagation reaches the first conflict, it accepts `-1`. To check the
empty clause, it starts again with no assumptions. The accepted unit
`-1` forces variable 1 false and unit propagation reaches the second
conflict. If you remove the first line, the checker starts with four
binary clauses and can force no assignment. It rejects the empty clause.

## Run the fixture

Use the [pinned Rattle environment](../issue-8/WALKTHROUGH.md#reuse-the-compiler-across-worktrees)
and set `DRAT_TRIM` to the [pinned external checker](../issue-13/WALKTHROUGH.md#build-the-pinned-checker).
From the repository root, emit a trace and check it against the same
DIMACS file.

```sh
fixture="$PWD/working/tests/fixtures/four-binary.cnf"
proof=$(mktemp)
bazel run --jobs=1 //working:proof_fixture -- "$fixture" 1 > "$proof"
python3 scripts/check_refutation.py --drat-trim "$DRAT_TRIM" "$fixture" "$proof"
```

The checker should print `s VERIFIED` and exit zero. The fixture driver
accepts the optional decision `1` to run this learning sequence. The
integration test also runs the driver without a decision on inputs
that conflict at load and passes all three traces to the standalone
checker. See the [verification evidence](EVIDENCE.md) for results and
the scope of the checker proof.
