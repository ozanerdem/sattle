# Normalization proof evidence

The checks used Sattle revision `ee1870f09932e597589d51221ca0b3f597d53a0f`
from [approved plan v1](https://github.com/ozanerdem/sattle/issues/26#issuecomment-7974254546).
After the negative check, the 13 files changed at that revision matched
the Linux snapshot by SHA-256.
The Linux verifier ran Ubuntu 24.04.5 LTS on amd64 under Rosetta, with
two virtual CPUs, 5 GiB of memory, and 6 GiB of swap. It used Bazel 9.3.1
and the compiler for Rattle revision `3237c1496bb7566637d2bacf51c67d8c984d4e56`.
The compiler's SHA-256 was
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.
The first build was killed while checking the toolchain's core theorem.
The build completed after swap was enabled.

## Reproduce the checks

Use the [Linux amd64 setup](../issue-8/WALKTHROUGH.md#reuse-the-compiler-across-worktrees).
Set `DRAT_TRIM` to the [external checker](../issue-13/WALKTHROUGH.md#build-the-pinned-checker)
and export it. The cached checker used here had SHA-256
`5e6196843591ec5e8ca49894d916dcaa60acca85d20a3257ac2ac809c0c98f1b`.

```sh
bazel build --jobs=1 //cnf:cnf
bazel test --jobs=1 //cnf:cnf_test //dimacs:dimacs_test //working:working_test \
  //:sattle_cli_test --test_output=errors --test_env=DRAT_TRIM
bazel run --jobs=1 //examples/strategies:strategies
python3 scripts/check_readme.py --write
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
```

| Check | Observed result |
| --- | --- |
| CNF proof build | Exit 0. Bazel checked both the normal and test-bearing CNF theorems. |
| Clause checks | The CNF tests accepted repeated literals and complementary pairs. They rejected missing witnesses, out-of-bounds positions, unequal literals, a complementary pair with different variables, and an attempt to skip the empty clause. |
| Working database and CLI | All four Bazel test targets passed. The constructor fixtures agree on all 25 assignments across four formulas. They also check retained clause order and IDs, unchanged input bytes and the declared range. The process tests exercise both strategies. |
| Strategy example | Printed `Strategy examples passed`. |
| Repository checks | README synchronization, all nine Python tests with DRAT-trim, and the whitespace check passed. |

## Make the proof fail

In a disposable copy, add `if original.is_empty() { return true; }` at
the start of `check_tautology`. In the same copy, have `normalize_clause`
assert `cnf::check_tautology(&[], 0, 0)` and return `None` for an empty
input clause. Run `bazel build --jobs=1 //cnf:cnf`.
The build exited 1 at the `returns-then-is_empty` proof goal. The checker
could not establish that an empty clause contains complementary literals.
After both files were restored, the proof build exited 0 again.

## Proof boundary

[The clause checks](../../../cnf/src/normalization.rt) prove literal
membership in both directions for a retained clause, or the presence of
opposite signs of one variable for a skipped clause.
[`normalization-preserves-models`](../../../cnf/proofs/Normalization.antt)
composes those facts over the formula. The theorem states both directions
of satisfaction for every total assignment over the unchanged declared
range. An empty clause always remains false, and a variable absent from
the clauses can take either value. The proof adds no axioms.

The proof starts with decoded, in-range clauses. The tests exercise the
constructor that converts literal fields, supplies witnesses using a
hash map, copies the variable count and builds the database after the
checks succeed. The Rattle frontend, AnTT, the execution environment and
sufficient native resources sit inside the trusted boundary. Later trail
updates, propagation, learning, undo and restart have separate proof
obligations.

README updated — Verification roadmap and Current status describe the verified clause checks and the tested constructor. The native proof build and database fixtures check those claims.
