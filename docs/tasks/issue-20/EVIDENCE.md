# Executable verification for both strategies

The [approved execution plan](https://github.com/ozanerdem/sattle/issues/20#issuecomment-7939528416)
was tested at Sattle revision
[`78c4f26766a342e2f649382feee19afb7bf11aa8`](https://github.com/ozanerdem/sattle/commit/78c4f26766a342e2f649382feee19afb7bf11aa8).
The Linux snapshot was updated from `git archive` to match that revision
before rerunning acceptance.

The run used Ubuntu 24.04.5 LTS on Linux amd64 under Rosetta with Bazel
9.3.1. Rattle was pinned at `3237c1496bb7566637d2bacf51c67d8c984d4e56`.
The compiler SHA-256 was
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.
DRAT-trim was built with `make drat-trim` from revision
`effa1dcce85c878236f8313133dff1a2b766cd7c`. GCC emitted an upstream
warning about the declaration of `getc_unlocked` and the build exited 0.

## Reproduce the checks

Use the [pinned Linux toolchain](../issue-8/WALKTHROUGH.md#reuse-the-compiler-across-worktrees)
and set `DRAT_TRIM` to the absolute path to the
[pinned checker](../issue-13/WALKTHROUGH.md#build-the-pinned-checker).

```sh
test -x "$DRAT_TRIM"
bazel test --jobs=1 --test_strategy=standalone --nocache_test_results \
  --test_env=DRAT_TRIM --test_output=all //:sattle_cli_test //certificate:check_test
bazel run --jobs=1 //examples/strategies:strategies
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
```

Bazel 9.3.1 rejected `--test_strategy=local` from the plan before running
any tests. The replacement, `--test_strategy=standalone`, can access the
external binary at `DRAT_TRIM`.

Both Bazel tests passed. The strategy example exited 0 and printed
`Strategy examples passed`. The README check, all nine Python tests
with DRAT-trim and the whitespace check passed.

## Process results

The [CLI test](../../../tests/sattle_cli_test.sh) uses a three-variable
SAT fixture, the four binary sign combinations on two variables, and a
DIMACS clause with its final `0` missing. The two strategies use a
one-decision slice for SAT and UNSAT. The stopped cases use the SAT
fixture and a one-request limit.

| Case | Expected and observed for both strategies |
| --- | --- |
| SAT | Exit 10. The independent evaluator and the standalone checker accepted the model. |
| UNSAT | Exit 20. The standalone checker accepted the candidate. The external replay exited 0 with `s VERIFIED` on the original formula. |
| Stopped | Exit 0. Stdout contained only `s UNKNOWN`. |
| Malformed input | Exit 1 with the DIMACS diagnostic and empty stdout. |

The standalone checker rejected reversed argument order, certificates
paired with a different formula, trailing evidence and truncated
evidence. The launcher exited 1 with empty stdout when its checker
rejected the candidate, was killed or was missing. The launcher also
kept stdout empty when the worker staged truncated or trailing evidence.
A checker substitute confirmed that the launcher waited for acceptance
before writing the result.

In a separate smoke test, the same shell suites passed with binaries
from the prior issue #21 build. The launcher, worker and checker source
trees in that snapshot matched the issue #20 snapshot. The independent
model evaluator accepted an assignment for a formula with a split
clause and an unused variable. It rejected versions with an omitted or
repeated variable, a falsified clause or a trailing field in both the
default Python mode and with `python3 -O`.

## Limits

The process tests cover these fixtures, exit codes and simulated
checker failures. The checker soundness proofs apply to decoded
formulas and certificates. The executable tests exercise the decoding,
serialization, checker supervision and I/O outside those proofs.

README updated — Current status links the two-strategy executable checks. The CLI and checker suites exercise the linked behavior.
