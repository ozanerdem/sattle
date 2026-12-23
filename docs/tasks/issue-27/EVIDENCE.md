# Evidence for abstract session soundness

[Execution plan v1](https://github.com/ozanerdem/sattle/issues/27#issuecomment-7979347075)
starts at Sattle revision `8f8ea888f1f0e8243192bdc4a076f8e7f0941006`.
The checked implementation revision is
`11e4678fd4346203ef1b1ae415a5ef08dcdca065`, based on `573ff83d3cccc8cb96c680f4f5beb373be925946`
with the preprocessing session merged. The repository pins Rattle revision
`3237c1496bb7566637d2bacf51c67d8c984d4e56`. The Linux verifier ran
Ubuntu 24.04.5 LTS on amd64 under Rosetta with Bazel 9.3.1. The
pinned compiler had SHA-256
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.
The external checker had SHA-256
`5e6196843591ec5e8ca49894d916dcaa60acca85d20a3257ac2ac809c0c98f1b`.

## Reproduce the checks

Use the [Linux amd64 setup](../issue-8/WALKTHROUGH.md#reuse-the-compiler-across-worktrees)
with the pinned compiler. Export `DRAT_TRIM` as the absolute path to the
[pinned external checker](../issue-13/WALKTHROUGH.md#build-the-pinned-checker).
Use Bazel's standalone test strategy so the CLI test can invoke that
external executable. [CLI test evidence](../issue-20/EVIDENCE.md)

```sh
bazel build --jobs=1 //session_contract:session_contract
bazel test --jobs=1 //working:working_test //working:proof_check_test //:sattle_cli_test \
  --nocache_test_results --test_strategy=standalone --test_output=errors --test_env=DRAT_TRIM
bazel run --jobs=1 //examples/strategies:strategies
python3 scripts/check_readme.py --write
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
```

## Observed results

| Check | Observed result |
| --- | --- |
| Session proof | The Bazel target exited 0. It checked the finite-trace theorem, phase and restart examples, and zero-budget examples. A closed load of the empty formula can retain its checked model at zero budget. |
| Working session | `working_test` passed, including the mixed request replays, restart after learning, stop and budget exhaustion. |
| Refutation and CLI | `proof_check_test` and `sattle_cli_test` passed. The CLI fixtures checked models and replayed refutations with the pinned external checker. |
| Strategy example | Printed `Strategy examples passed` after the rebase. |
| Repository checks | README synchronization and all nine Python tests with DRAT-trim passed. The whitespace check passed in the worktree. |

The proof build reused previously verified Rattle dependencies in an
isolated output directory. All six proof-target files matched the
worktree in both Linux verification copies. The rebase incorporated
the preprocessing implementation from #30 before the final checks.

## Negative check

In a disposable copy of the proof source, replace the
`cnf.SatisfiesFormula original model` premise of
`Settles.checked_model` with `Unit {0}`. Keep the theorem and its proof
unchanged. The pinned compiler exited 1 in `settled_answer`, where it
expected satisfaction of the original formula and found an inhabitant of
`Unit {0}`. It also rejected the checked model witness in the empty-formula
example because the mutated constructor expected `Unit {0}`. Restoring
the premise made the proof pass.

## Proof boundary

The theorem applies to finite traces over the original decoded formula
and its declared variable range. It uses model equivalence at load,
which is the conclusion of the [normalization proof](../issue-26/WALKTHROUGH.md).
The proof derives model equivalence after each sequence of justified
additions. It requires old clauses to remain available, in their
original order, and each addition to be justified using the preceding
database. The simplification contracts also require the
phase, closure, reason retention, and attempt bounds stated in the
[session contract](../../../session_contract/proofs/Session.antt).

The checker obligations supply soundness of each accepted RUP addition
and of a final accepted refutation. The SAT obligation is satisfaction
by the total assignment exposed at the boundary. The [certification
proofs](../../design.md#level-1--check-each-answer-against-the-original-formula)
cover decoded values. Connecting those checks to every relevant
concrete session transition remains an obligation.

The engine must establish the trail and reason invariants, watch and
cursor consistency, propagation closure, and preservation across
learning, backtracking, restart, and simplification. It must enforce
the guards and preserve the entire session on invalid requests. The
host must keep the original input and publish the evidence the checker
accepted. Package builds, runtime fixtures, and the abstract proof
exercise these boundaries at different levels. The proof makes no
claim about resource use or termination of an arbitrary policy.

README updated — Verification roadmap and Current status describe the abstract theorem and the concrete engine obligations. The proved target and the replay checks cover those claims at their stated boundaries.
