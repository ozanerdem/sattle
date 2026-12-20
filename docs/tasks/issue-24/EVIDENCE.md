# Additions-only RUP verification

The initial full Bazel run used Sattle revision
`8afa45e4ffa202a5183be962c40f75efc29cd957`, rebased onto
`021ac61a6042fbeb0524eda1f4e0f21418b2fb1a`.
It uses Rattle revision `3237c1496bb7566637d2bacf51c67d8c984d4e56`
and DRAT-trim revision `effa1dcce85c878236f8313133dff1a2b766cd7c`.
The Linux amd64 Ubuntu 24.04 container used Bazel 9.3.1 and reported
compiler SHA-256
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.
The README, fixtures, checker and proof files matched the host snapshot
by SHA-256. See the [approved plan](https://github.com/ozanerdem/sattle/issues/24#issuecomment-7880219938)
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

## Observed results

| Check | Result |
| --- | --- |
| RUP proof build | Bazel checked the RUP theorem and typing, the test-bearing theorem, and the dependency proofs. Exit 0. |
| Native runtime tests | All three RUP tests and both CNF tests passed. |
| Starter and strategy example | Printed `Hello, world!` and `Strategy examples passed` and exited 0. |
| Pinned external checker and README | All nine Python tests passed with DRAT-trim enabled. The README generated-region check passed. |

## Refutation fixture results

The Python suite passed all nine tests on macOS and in the Linux amd64
verifier with the pinned DRAT-trim source. GCC emitted an implicit
declaration warning for `getc_unlocked` and produced the checker.
In forward RUP mode the checker accepted the original proof
and the supported order. It rejected both circular orders, the reversed
order and the unsupported addition at the first proof line. The format
check rejected the truncated proof before invoking DRAT-trim. The
separate DRAT-mode run on the reversed order returned exit 0 and
`s VERIFIED`, with one RAT lemma.

| Fixture | Rattle verdict | External result |
| --- | --- | --- |
| Four binary clauses with `four-binary.rup` | Accept | Exit 0 |
| Extended formula with `supported-order.rup` | Accept | Exit 0 |
| Extended formula with `rat-only.drat` | Reject | Exit 1 in RUP mode |
| Circular formula with either first unit | Reject | Exit 1 |
| Four binary clauses with `truncated.rup` | Reject | Exit 1 |
| Negative unit with `four-binary.rup` | Reject | Exit 1 |

## Negative verification check

In a disposable copy, replace the checker's soundness postcondition
with a claim that acceptance guarantees a satisfying assignment for
the represented formula. Keep the same representation of the formula
and the same checker implementation. The four-binary fixture is a
counterexample. The runtime test accepts its trace. The proof target
checks [the four-binary example](../../../rup/proofs/Examples.antt).
Its `rejects_model_claim` theorem selects a falsified clause for each
assignment of the two variables, so a model-existence claim on the
encoded fixture leads to a contradiction.

The disposable copy defines `SatisfiableCnf` with the same decoding
relation and a satisfying assignment as its conclusion. It instantiates
`rejects_model_claim` at that type in `counterexample_to_mutated_contract`.
Both variants use `bazel build --jobs=1 //rup:rup`. The build with the
false postcondition exited 1. The checker proof established
`RefutesCnf` where the changed contract required `SatisfiableCnf`.
The proof build succeeded after restoring the soundness postcondition.

## Proof boundary

The target theorem concerns acceptance of decoded slices and the
corresponding shared CNF semantics. The theorem ranges over all total
assignments to the declared variables. It leaves parsing, serialization,
process supervision and publication to the standalone checker. The
package declares no project-local axioms. The trusted base includes the
pinned Rattle frontend, AnTT and the execution environment. Rattle's
`#[total]` proof establishes termination and panic freedom subject to the
toolchain's resource model, including sufficient native stack space.
Clause inspection can use stack proportional to clause length when it
scans unassigned literals. If native stack space runs out, the process
can abort before returning a verdict. `WorkspaceExhausted` reports a
failed allocation for partial assignments. The planned standalone
checker covers abnormal exits as validation errors. [Rattle's resource model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md) · [Issue #25](https://github.com/ozanerdem/sattle/issues/25)

The fixture results cover the recorded inputs. The soundness theorem
applies to every represented decoded formula for which the checker
accepts the trace.

README updated — Verification roadmap and Current status describe the decoded refutation checker and retain standalone validation as planned. The proved library build, RUP runtime tests and generated-region check passed.
