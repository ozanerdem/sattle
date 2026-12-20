# Standalone certificate checker evidence

The [approved plan](https://github.com/ozanerdem/sattle/issues/25#issuecomment-7893892253)
starts from Sattle revision `f43e7b0977b4919099bacc0708a346320a8251fa`.
The final verification used Sattle revision
`e29de9a97ac15cc062ee1d1517c9964e8fb2d557`, including the watched
propagation change merged into `main` at
`41e61f985b486a758b0992031af57d007377fb4c`. All tracked files at
that tested revision matched the Docker snapshot by SHA-256.
The toolchain uses Rattle revision `3237c1496bb7566637d2bacf51c67d8c984d4e56`.
The native checks used Bazel 9.3.1 in Ubuntu 24.04.5 LTS on Linux
amd64 under Rosetta. The compiler has SHA-256
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.

The first run passed the process and regression tests. Its proof build
ran out of disk space while writing the Rattle core theorem. The final
run used a separate Docker verifier with two virtual CPUs, 5 GiB of
configured memory, and the pinned dependency cache from issue #24.
It checked the CNF and RUP libraries against the final source snapshot.

## Reproduce the checks

Use the [Linux amd64 Docker environment](../issue-8/WALKTHROUGH.md#reuse-the-compiler-across-worktrees).
Set `DRAT_TRIM` to the [pinned checker](../issue-13/WALKTHROUGH.md#build-the-pinned-checker)
to include the external refutation comparisons in the Python suite.

```sh
bazel build --jobs=1 //certificate:verified
bazel test --jobs=1 //certificate:check_test //cnf:cnf_test //rup:rup_test \
  //dimacs:dimacs_test //dimacs:stdin_test //working:working_test --test_output=all
bazel run --jobs=1 //examples/strategies:strategies
bazel run --jobs=1 //:sattle
python3 scripts/check_readme.py --write
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
```

## Observed results

| Check | Result |
| --- | --- |
| Verified build | `//certificate:verified` exited `0`. Bazel checked both library theorems, their typing, and their test-bearing theorem variants. |
| Standalone process | 33 cases passed. The checker accepted the total model, the four-binary refutation, stdin for either input, and the zero-variable fixtures. |
| Input and certificate rejection | The process rejected both certificates on a second formula, swapped claim headers, an unsupported addition, a missing model or final empty clause, malformed DIMACS, and trailing records and bytes. |
| Operational errors | Missing files, failed directory reads, and invalid arguments returned exit `2`. All failures left stdout empty. |
| Bazel test suite | All six targets passed, including the model and RUP library tests, both DIMACS tests, and the working solver's propagation tests. |
| Documented checker invocations | The SAT file example and UNSAT stdin example both exited `0` with empty stdout. The examples use absolute paths because Bazel launches the checker in its runfiles directory. |
| Executable examples | The strategy example printed `Strategy examples passed`. The starter printed `Hello, world!`. |
| Repository checks | README synchronization and the whitespace check passed. All nine Python tests passed on macOS with DRAT-trim at revision `effa1dcce85c878236f8313133dff1a2b766cd7c`. |

## Proof boundary

`//certificate:verified` depends on the executable and the proof
outputs of `//cnf:cnf` and `//rup:rup`. The CNF theorem characterizes
acceptance of a decoded total model. The RUP theorem shows that acceptance
of a decoded refutation rules out every model of the decoded formula.
Process fixtures exercise the path from input bytes to exit status. The
trusted path includes parsing, conversion of decoded values, candidate
serialization, file and stream I/O, process exit, the Rattle frontend,
AnTT, and the execution environment.

A caller supplies the same complete DIMACS bytes used by search and
accepts a result only after observing a normal exit with code `0`.
The proofs assume sufficient native resources. The process can abort
before reporting a verdict if allocation or native stack space is
exhausted. A timeout or abnormal exit remains a validation failure.

README updated — Verification roadmap, Check a certificate, and Current status describe the implemented command and its proof boundary. The proof build and process fixtures exercise the documented checker.
