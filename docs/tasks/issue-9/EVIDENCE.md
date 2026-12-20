# DIMACS parser verification

[Issue #9](https://github.com/ozanerdem/sattle/issues/9) adds a decoder and
a loader that retain the original bytes for replay. The
[walkthrough](WALKTHROUGH.md) maps an input to the decoded clauses.

README updated — Current status records DIMACS parsing and original input retention. The parser and stdin tests verify those claims. Model checking remains pending.

## Commands

Run the Bazel commands from the repository root in the
[Linux Rattle environment](../../../README.md#use-docker-on-macos).
Verification used source commit `d3ac7a9762262d47e54a36aec1c7ea50349e8fca`,
Bazel 9.3.1 and the Rattle submodule revision
`3237c1496bb7566637d2bacf51c67d8c984d4e56`. An Ubuntu 24.04.5 amd64
container ran in a two-CPU, 10 GiB Lima VM on Apple Silicon with Rosetta.
The container exposed AVX2. The compiler copied from the read-only
toolchain volume matched its SHA-256 checksum.

```sh
bazel test --jobs=1 //dimacs:dimacs_test //dimacs:stdin_test --test_output=all
bazel run --jobs=1 //:sattle
bazel run --jobs=1 //examples/strategies:strategies
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts
git diff --check
```

The parser tests in [tests.rt](../../../dimacs/src/tests.rt) compare
complete decoded clauses and verify the returned error for each malformed
fixture. They test signed numeric endpoints, count overflow, range
violations, an out-of-order clause and both zero-variable cases. The
[stdin test](../../../dimacs/tests/stdin_test.sh) compares replayed bytes
against the input fixture twice and checks that a failed read produces
no replay output.

## Results

| Check | Observed result |
| --- | --- |
| Both DIMACS Bazel test targets | Passed. The parser reported six passing tests. The replay test matched the original bytes for file and stdin input and passed its read-error assertions. |
| Sattle starter | Exit 0 and `Hello, world!`. |
| Strategy example | Exit 0 and `Strategy examples passed`. |
| README consistency | Exit 0. |
| Python test suite | Five tests passed. Three existing external-refutation tests were skipped because `DRAT_TRIM` was unset. Those tests require the [pinned DRAT-trim executable](../issue-13/WALKTHROUGH.md). |
| Git diff whitespace | Exit 0. |

## Limits

Runtime tests exercise the listed inputs. The parser and loader run with
proofs disabled. The checks cover decoding and replay of the original
input. Model checking and the standalone certificate checker have separate
acceptance tests.
