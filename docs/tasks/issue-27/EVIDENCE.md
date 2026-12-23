# Evidence for abstract session soundness

[Execution plan v1](https://github.com/ozanerdem/sattle/issues/27#issuecomment-7979347075)
starts at Sattle revision `8f8ea888f1f0e8243192bdc4a076f8e7f0941006`.
The repository pins Rattle revision
`3237c1496bb7566637d2bacf51c67d8c984d4e56`.

## Reproduce the checks

Use the [Linux amd64 setup](../issue-8/WALKTHROUGH.md#reuse-the-compiler-across-worktrees)
with the pinned compiler. Export `DRAT_TRIM` as the absolute path to the
[pinned external checker](../issue-13/WALKTHROUGH.md#build-the-pinned-checker).
Use Bazel's standalone test strategy so the CLI test can invoke that
external executable. [CLI test evidence](../issue-20/EVIDENCE.md)

```sh
bazel build --jobs=1 //session_contract:session_contract
bazel test --jobs=1 //working:working_test //working:proof_check_test //:sattle_cli_test \
  --test_strategy=standalone --test_output=errors --test_env=DRAT_TRIM
bazel run --jobs=1 //examples/strategies:strategies
python3 scripts/check_readme.py --write
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
```

## Negative check

In a disposable copy of the proof source, replace the
`cnf.SatisfiesFormula original model` premise of
`Finishes.checked_model` with `Unit`. Keep the theorem and its proof
unchanged. The proof build should fail when `finished_answer` tries
to establish that the reported model satisfies the original formula.
Restore the premise and rerun the proof build.

## Proof boundary

The theorem applies to finite traces over the original decoded formula
and its declared variable range. It uses model equivalence at load,
which is the conclusion of the [normalization proof](../issue-26/WALKTHROUGH.md).
The proof derives model equivalence after each sequence of justified
additions. It requires old clauses to remain available, in their
original order, and each addition to be justified using the preceding
database. The proposed simplification requests also require the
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
