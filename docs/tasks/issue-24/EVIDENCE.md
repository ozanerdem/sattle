# Additions-only RUP verification

The work is based on Sattle revision
`c6d8ed1d76846ac667f572f23fd7770dcf670e6d`.
It uses Rattle revision `3237c1496bb7566637d2bacf51c67d8c984d4e56`
and DRAT-trim revision `effa1dcce85c878236f8313133dff1a2b766cd7c`.
See the [approved plan](https://github.com/ozanerdem/sattle/issues/24#issuecomment-7880219938)
and the [walkthrough](WALKTHROUGH.md).

## Reproduce the checks

Use the [Linux amd64 Docker setup](../issue-8/WALKTHROUGH.md#start-docker-on-macos)
and set `DRAT_TRIM` to the pinned external executable's absolute path.

```sh
bazel build --jobs=1 //rup:rup
bazel test --jobs=1 //rup:rup_test //cnf:cnf_test --test_output=all
bazel run --jobs=1 //:sattle
bazel run --jobs=1 //examples/strategies:strategies
python3 scripts/check_readme.py
python3 -B -m unittest discover -s scripts -v
git diff --check
git diff --check origin/main HEAD
```

## External fixture results

The Python suite passed all nine tests on macOS with the pinned
DRAT-trim binary. In forward RUP mode it accepted the original proof
and the supported order. It rejected both circular orders, the reversed
order and the unsupported addition at the first proof line. The format
check rejected the truncated proof before invoking DRAT-trim. The
separate DRAT-mode run on the reversed order returned exit 0 and
`s VERIFIED`, with one RAT lemma.

| Fixture | Expected Rattle verdict | External result |
| --- | --- | --- |
| Four binary clauses with `four-binary.rup` | Accept | Exit 0 |
| Extended formula with `supported-order.rup` | Accept | Exit 0 |
| Extended formula with `rat-only.drat` | Reject | Exit 1 in RUP mode |
| Circular formula with either first unit | Reject | Exit 1 |
| Four binary clauses with `truncated.rup` | Reject | Exit 1 |
| Negative unit with `four-binary.rup` | Reject | Exit 1 |

## Proof boundary

The target theorem concerns acceptance of decoded slices and the
corresponding shared CNF semantics. The theorem ranges over all total
assignments to the declared variables. It leaves parsing, serialization,
process supervision and publication to the standalone checker. The
configuration uses the pinned Rattle frontend, AnTT and execution
environment. The totality contract follows the toolchain's resource
model. The implementation reports a failed workspace allocation
separately from proof rejection.

The pinned Rattle proof and runtime checks are pending. The external
fixture results cover the recorded inputs.

README updated — Verification roadmap and Current status describe the decoded refutation checker and retain standalone validation as planned. The proof and runtime targets above are the checks for those claims.
