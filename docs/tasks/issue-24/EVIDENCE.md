# Additions-only RUP verification

The full Bazel run uses Sattle revision
`8afa45e4ffa202a5183be962c40f75efc29cd957`, rebased onto
`021ac61a6042fbeb0524eda1f4e0f21418b2fb1a`.
It uses Rattle revision `3237c1496bb7566637d2bacf51c67d8c984d4e56`
and DRAT-trim revision `effa1dcce85c878236f8313133dff1a2b766cd7c`.
The Linux amd64 container reported compiler SHA-256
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

## External fixture results

The Python suite passed all nine tests on macOS and in the Linux amd64
verifier with the pinned DRAT-trim source. GCC emitted an implicit
declaration warning for `getc_unlocked` and produced the checker.
In forward RUP mode the checker accepted the original proof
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

## Negative verification check

In a disposable copy, replace the checker's soundness postcondition
with a claim that acceptance guarantees a satisfying assignment for
the represented formula. Keep the same representation of the formula
and the same checker implementation. The four-binary fixture is a
counterexample. The checker accepts its trace, and each assignment of
the two variables falsifies one of the four clauses.

The build command for both versions is
`bazel build --jobs=1 //rup:rup`. Expect the false postcondition to fail
at the proof of `check`. Restore the soundness postcondition and build
again.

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

The pinned Rattle proof and runtime checks are pending. The external
fixture results cover the recorded inputs.

README updated — Verification roadmap and Current status describe the decoded refutation checker and retain standalone validation as planned. The proof and runtime targets above are the checks for those claims.
