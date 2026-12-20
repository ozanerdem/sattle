# Check an additions-only refutation

The formula in the #13 fixture contains all four binary clauses over
variables 1 and 2. To check the proposed unit clause `1`, the checker
first assigns variable 1 false. The input clauses `1 2` and `1 -2`
then force opposite values for variable 2. That conflict shows that
every model of the formula would have to satisfy `1`.

The checker then reads the proposed empty clause. It starts again with
no assignments and scans the input clauses and the accepted unit `1`.
The unit makes variable 1 true. This time `-1 2` and `-1 -2` force
opposite values for variable 2. The conflict proves that the augmented
database has no model. The accepted unit was already entailed, so the
original formula has no model either.

Compare that sequence with the circular fixture. Its clauses
`-3 4` and `3 -4` require variables 3 and 4 to have the same value.
They never force either to be true without an assignment. A proof
starting with `3` cannot use the later addition `4` to justify it.
A proof starting with `4` has the same problem in reverse. The checker
rejects both traces at the first addition.

## Run both checkers

Build the pinned toolchain using the [Docker walkthrough](../issue-8/WALKTHROUGH.md)
and the pinned external executable using the [#13 checker instructions](../issue-13/WALKTHROUGH.md#build-the-pinned-checker).
Run these commands from the Sattle checkout inside the Linux amd64 container.
Set `DRAT_TRIM` to the absolute path of the external checker.

```sh
bazel build --jobs=1 //rup:rup
bazel test --jobs=1 //rup:rup_test --test_output=all

fixtures13=docs/tasks/issue-13/fixtures
fixtures24=docs/tasks/issue-24/fixtures
python3 scripts/check_refutation.py --drat-trim "$DRAT_TRIM" \
  "$fixtures13/four-binary.cnf" "$fixtures13/four-binary.rup"
python3 scripts/check_refutation.py --drat-trim "$DRAT_TRIM" \
  "$fixtures24/circular.cnf" "$fixtures24/circular-3-first.rup"
```

The external checker should return exit 0 for the first trace and exit 1
for the circular trace. The Rattle test target runs both cases on decoded
values. The Rattle library build checks the proof that acceptance implies
unsatisfiability for every represented formula. See [verification evidence](EVIDENCE.md)
for the other fixtures and the scope of the theorem.
