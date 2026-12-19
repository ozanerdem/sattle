# Check a refutation against its original DIMACS input

The [four-clause input](fixtures/four-binary.cnf) rules out all four
assignments to variables 1 and 2. Its [refutation](fixtures/four-binary.rup)
first adds the unit clause `1 0`, then adds the empty clause `0`.

To check the first addition, assume variable 1 is false. The first two
input clauses then require opposite values for variable 2. This is
reverse unit propagation (RUP). After adding `1 0`, propagating it makes
the other two input clauses require opposite values for variable 2.
That conflict justifies the empty clause.

## Build the pinned checker

Run these commands from Sattle's root with Git, Make and a C compiler
available. Build the checker in a temporary directory.

```sh
checker_root=$(mktemp -d)
git clone https://github.com/marijnheule/drat-trim.git "$checker_root/drat-trim"
git -C "$checker_root/drat-trim" checkout --detach effa1dcce85c878236f8313133dff1a2b766cd7c
make -C "$checker_root/drat-trim" drat-trim
export DRAT_TRIM="$checker_root/drat-trim/drat-trim"
```

## Check the proof

```sh
fixtures=docs/tasks/issue-13/fixtures
python3 scripts/check_refutation.py --drat-trim "$DRAT_TRIM" \
  "$fixtures/four-binary.cnf" "$fixtures/four-binary.rup"
```

The script expects one addition per nonblank line, with decimal literals
terminated by `0`. A line with only `0` adds the empty clause and ends
the proof. Checking this format first matters because DRAT-trim can
discover a contradiction before an explicit empty clause appears.

The script invokes `drat-trim FORMULA PROOF -I -f -U` on the original
input and proof. These flags select text input, forward checking and
RUP-only additions. Success requires both exit code 0 and the
`s VERIFIED` verdict.

## Run the negative cases

```sh
python3 -B -m unittest discover -s scripts
```

- The [truncated proof](fixtures/truncated.rup) has only `1 0` and fails
  the explicit empty-clause requirement. The script also rejects
  deletions and additions that follow an empty clause.
- The same two-line proof fails against the [negative unit input](fixtures/negative-unit.cnf).
  Setting variable 1 false satisfies the input, so assuming that value
  does not justify the first addition `1 0`.
- The [RAT-only trace](fixtures/rat-only.drat) starts by adding `3 0` to
  the [extended input](fixtures/extra-clause.cnf). Assuming variable 3
  false forces variable 4 true without a conflict, so the step fails RUP.
  The step satisfies the broader resolution asymmetric tautology (RAT)
  rule because no previous clause contains `-3`. DRAT-trim accepts this
  trace with `-I -f` and rejects it when `-U` is added.

The Rattle checker in [issue #24](https://github.com/ozanerdem/sattle/issues/24)
can reuse these input and proof files. The [recorded results](EVIDENCE.md)
cover the external tool on these fixtures. See the design for the
[soundness obligations](../../design.md#verification-plan).
