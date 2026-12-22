# Verify the one-formula solver CLI

[Issue #19](https://github.com/ozanerdem/sattle/issues/19) ·
[Approved execution plan v1](https://github.com/ozanerdem/sattle/issues/19#issuecomment-7937415082) ·
[Walkthrough](WALKTHROUGH.md)

README updated — Verification roadmap, the stdin example, build and run instructions, and Current status describe the CLI and its checker. The CLI fixture checks both example models, the flags, and the documented exit codes.

## Fixtures

The [CLI test](../../../tests/sattle_cli_test.sh) uses three formulas.
The worked example has clauses `(-1 2) (-1 -2) (1 3)`. With a
one-decision slice, the negative strategy should produce
`v -1 3 -2 0` and the positive-restart strategy should produce
`v -1 3 2 0`. Both should exit 10. The four binary clauses over two
variables should produce a RUP refutation and exit 20. A one-variable
unit clause should produce `v 1 0` and exit 10 even at a zero request
limit. The checker replays each emitted certificate.

On the worked example, a limit of zero or one request should produce
only `s UNKNOWN` and exit 0. Errors should exit 1. The test exercises
malformed and missing input, invalid flags and limits, missing and
mismatched evidence, a truncated certificate, checker rejection and
failure, and output redirected to `/dev/full` or a pipe with no reader. A checker substitute
compares the input bytes, including comments and whitespace, and checks
that stdout is still empty before it returns acceptance. The test
checks that each invocation removes its staging directory.

## Reproduce the checks

The CLI implementation revision is
[`59019a2ccff7095ec26ad0ca9766d0bda07bd3d9`](https://github.com/ozanerdem/sattle/commit/59019a2ccff7095ec26ad0ca9766d0bda07bd3d9).
Use Bazel 9.3.1 and the [pinned Rattle compiler](../issue-8/WALKTHROUGH.md#reuse-the-compiler-across-worktrees)
at `3237c1496bb7566637d2bacf51c67d8c984d4e56` in an amd64 Linux
container. The closed-pipe test uses `python3` from `PATH`. Save the [worked example](../../../README.md#how-the-first-decision-can-cause-a-conflict)
as `example.cnf`. Set `DRAT_TRIM` to the [pinned checker](../issue-13/WALKTHROUGH.md#build-the-pinned-checker)
at `effa1dcce85c878236f8313133dff1a2b766cd7c` to run the Python
refutation tests. Run from the repository root.

```sh
bazel test --jobs=1 //:sattle_cli_test //working:working_test \
  //working:proof_check_test //certificate:check_test \
  //dimacs:dimacs_test //dimacs:stdin_test --test_output=errors
bazel run --jobs=1 //examples/strategies:strategies
bazel run --jobs=1 //:sattle -- --strategy negative --slice 1 < example.cnf
bazel run --jobs=1 //:sattle -- --strategy positive-restart --slice 1 < example.cnf
bazel-bin/sattle example.cnf
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
```

The end-to-end checks exercise the recorded fixtures in unproved build
mode. The [checker proof](../issue-24/EVIDENCE.md) applies to decoded
formulas and RUP traces. The CLI, decoding, serialization, process
supervision, and I/O are outside that proof.

## Observed results

All nine Python tests passed in the Linux container with the pinned
DRAT-trim checker. The README snippet check, whitespace check and Bazel
analysis of `//:sattle` and `//:sattle_cli_test` passed. The Linux
copies of the CLI sources, test and target definitions matched the
implementation revision by SHA-256.

A launcher smoke test used the native standalone checker from the
same integration revision and a scripted worker. The launcher published
an accepted model with exit 10, returned exit 1 with empty stdout for a
rejected model, a mismatched claim and missing evidence, and returned
exit 1 when writing to `/dev/full`. Each run removed its staging
directory.

All six Bazel test targets passed at
[`a579096ab561c9ec4f53d26438ac147de522ba4e`](https://github.com/ozanerdem/sattle/commit/a579096ab561c9ec4f53d26438ac147de522ba4e).
The strategy example printed `Strategy examples passed`. Both README commands
returned exit 10 and the checker accepted the emitted models. The direct
`bazel-bin/sattle example.cnf` invocation also returned exit 10.

The reviewed revision adds the closed-pipe regression. With the patched
launcher and the native worker and checker, SAT and UNKNOWN both returned
exit 1 with the output failure diagnostic when stdout had no reader.
The corrected launcher and the regression were then staged for a repeat
of the full suite.
