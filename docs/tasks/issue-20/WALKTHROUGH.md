# Verify an answer from the Sattle executable

The four-clause UNSAT fixture contains every pair of signs of variables 1
and 2. Each possible assignment falsifies one of those clauses. The CLI
must exit 20 and publish a refutation when either strategy runs on this
input. The test strips the `s UNSATISFIABLE` status line and sends the
remaining proof and original formula to the
[independent replay script](../issue-13/WALKTHROUGH.md#check-the-proof).
That script requires a proof ending in the empty clause and an accepting
verdict from DRAT-trim in reverse unit propagation (RUP) mode.

For SAT, the test reads the model from stdout and requires exactly one
signed literal for every variable declared in the original formula. It
then checks that each original clause contains a literal the model makes
true. The standalone checker also receives the full output for both SAT
and UNSAT.

On the same SAT fixture, a request limit of one stops the search. The
test requires exit 0 with only `s UNKNOWN` on stdout. Malformed DIMACS must
return exit 1 with an error on stderr and empty stdout. In a private
copy of the executable's dependencies, the test also substitutes a
checker that rejects the evidence or terminates before accepting it. In
both cases the launcher must exit 1 with empty stdout.

## Run the tests

After [bootstrapping Rattle](../../../README.md#build-and-run-sattle),
[build the pinned DRAT-trim executable](../issue-13/WALKTHROUGH.md#build-the-pinned-checker).
Set `DRAT_TRIM` to its absolute path and run these commands in the Linux
build environment from the Sattle repository root.

```sh
test -x "$DRAT_TRIM"
bazel test --jobs=1 --test_strategy=standalone --nocache_test_results \
  --test_env=DRAT_TRIM --test_output=all //:sattle_cli_test //certificate:check_test
```

Look for two `s VERIFIED` verdicts in the CLI test log, one per strategy.
When `DRAT_TRIM` is unset, the CLI test reports that external replay was
skipped and still runs the independent model evaluator and the standalone
checker. The [evidence](EVIDENCE.md) records the verified cases and
the limits of the result. See [issue #20](https://github.com/ozanerdem/sattle/issues/20)
for the acceptance criteria.
