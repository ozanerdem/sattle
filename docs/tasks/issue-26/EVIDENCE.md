# Normalization proof evidence

The checks used Sattle revision `8dd15924f04d14d9439926835d73fba139b9a291`
from [approved plan v1](https://github.com/ozanerdem/sattle/issues/26#issuecomment-7974254546).
The 18 files changed by that revision matched both verifier snapshots
by SHA-256 after the negative check. Both verifiers ran Ubuntu 24.04.5 LTS on amd64
under Rosetta with two virtual CPUs. The proof VM used 5 GiB of memory
and 6 GiB of swap. The runtime VM used 10 GiB of memory. Both used
Bazel 9.3.1 and the compiler for Rattle revision
`3237c1496bb7566637d2bacf51c67d8c984d4e56`.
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
bazel build --jobs=1 //certificate:verified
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
| Standalone certificate proof | Exit 0. The certificate target checked the CNF and RUP proofs with the shared literal interface. |
| Clause and database checks | The CNF tests accepted repeated literals and complementary pairs. They rejected wrong positions or literals, missing or surplus steps and clauses, a changed count, and an attempt to skip an empty clause. |
| Working database and CLI | All four Bazel test targets passed. The constructor fixtures agree on all 25 assignments across four formulas. They also check unchanged input bytes, retained clause order and IDs after skipping a tautology with a trailing literal, and the declared range. The process tests exercise both strategies. |
| Strategy example | Printed `Strategy examples passed`. |
| Repository checks | README synchronization, all nine Python tests with DRAT-trim, and the whitespace check passed. |

## Make the proof fail

In a disposable copy, change the `Skip` arm in `check_normalization` to
test `!clause.is_empty() && !check_tautology(clause, first, second)`.
The mutated database check would accept a step that skips the empty
clause. Run `bazel build --jobs=1 //cnf:cnf`. The build exited 1 because
the loop could no longer establish the normalization relation for the
whole output. After restoring the original guard, the proof build
exited 0 again.

## Proof boundary

[The executable check](../../../cnf/src/normalization.rt) proves that
the complete input and output have the same declared count and satisfy
the normalization relation. It consumes every input clause and every
proposed step, matching each retained clause to the next output clause.
Two literal position arrays establish membership in both directions for
a retained clause. Two positions with opposite signs of one variable
justify a skipped clause.
[`normalization-preserves-models`](../../../cnf/proofs/Normalization.antt)
interprets the resulting clause lists as decoded formulas and proves both
directions of satisfaction for every total assignment over the unchanged
declared range. An empty clause always remains false, and a variable
absent from the clauses can take either value. The proof adds no axioms.

The proof starts with decoded, in-range clauses. The tests exercise the
constructor that proposes the output and supplies positions using a hash
map. It passes borrowed views of the original and proposed databases to
the check and installs the checked output. The original and proposed
databases share the same literal type, so the check can inspect the two
positions in a skipped clause without traversing its tail. The Rattle
frontend, AnTT, the execution environment and sufficient native resources
sit inside the trusted boundary. Later trail
updates, propagation, learning, undo and restart have separate proof
obligations.

README updated — Verification roadmap and Current status describe the whole-database proof and the constructor that uses it. The native proof build and database fixtures check those claims.
