# Seeded strategy-call replay evidence

The [approved execution plan](https://github.com/ozanerdem/sattle/issues/22#issuecomment-7939537290)
starts from Sattle revision `642737eb8d16d5c7c540195e2300fbd67505905b`.
The native run tested the implementation at
`a9ddf4583fdf76ae691e0be8e5953f5cbf5bd413` in Ubuntu 24.04.5 LTS for
Linux amd64 under Rosetta with Bazel 9.3.1. It used the pinned Rattle
revision `3237c1496bb7566637d2bacf51c67d8c984d4e56` with compiler SHA-256
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.

The test module uses the SAT and UNSAT formulas from the existing
restart tests. The interruption cases start with eight unassigned
variables so one decision leaves the formula unfinished.

## Reproduce the checks

Use the [pinned Rattle compiler in Docker](../issue-8/WALKTHROUGH.md#reuse-the-compiler-across-worktrees).
For the Python checks that compare against DRAT-trim, set `DRAT_TRIM`
to the [pinned executable](../issue-13/WALKTHROUGH.md#build-the-pinned-checker).

```sh
bazel test --jobs=1 --nocache_test_results --test_output=all //working:working_test \
  //working:proof_check_test //working:two_variable_certification_test
bazel run --jobs=1 //examples/strategies:strategies
python3 scripts/check_readme.py --write
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
```

## Results

The three Bazel targets passed. The working target passed all 36 tests.
The existing certification matrix agreed with the truth table and
passed standalone certificate checking for all 512 runs. The proof
fixture target passed its acceptance and rejection cases. The strategy
executable printed `Strategy examples passed`.

README synchronization and `git diff --check` passed. All nine Python
tests passed on macOS with DRAT-trim at revision
`effa1dcce85c878236f8313133dff1a2b766cd7c`.

The four seeds (0, 1, 22 and 42) exercise both test strategies on the
two restart formulas. The 16 completed runs returned eight SAT and
eight UNSAT answers that agreed with the truth table. The SAT models
satisfied the original clauses. Each UNSAT refutation matched the
sequence checked by reverse unit propagation against the original
formula.

Eight interruption runs used an eight-variable formula with no clauses.
Four stopped by request and four exhausted a one-request host budget.
They returned UNKNOWN without a certificate and still answered
inspection calls. Restart above level zero, restart at root, signed
overrides, invalid search arguments and rejected mutations after
termination each have explicit assertions. The restart test also checks
a search that returns zero conflicts with a cumulative count of one.

The injected mismatch reproduced on the original three-clause formula
with seven calls and the reduced one-clause formula with two calls.
Both traces report false at `value(1)` where the fresh session returns
true. The [walkthrough comparison](WALKTHROUGH.md#reduce-the-injected-mismatch)
matched both saved CNFs and both saved traces byte for byte with the
output from the native test.

README updated — Current status links the replay tests and states the reduction demonstrated by the working-session fixture.

## Limits

The checks exercise bounded schedules on the listed formulas. The
truth tables check the verdict for each completed fixture. The
boundary checks compare session observations, work and trail state
at the recorded calls. The reduction stops when no further single
clause or call can be deleted while preserving the mismatch.
General strategy-independent correctness and globally minimal
reductions remain outside this evidence.
