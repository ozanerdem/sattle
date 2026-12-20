# Refutation fixture results

The checker accepted the hand-written refutation of all four binary
clauses over two variables. It rejected a missing empty clause, an
unsupported addition, and an addition that passes RAT but fails RUP.

- Sattle checker, fixtures and tests at
  [`abf658777109793bed95d4ef857234f3b19534ad`](https://github.com/ozanerdem/sattle/commit/abf658777109793bed95d4ef857234f3b19534ad).
- DRAT-trim at [`effa1dcce85c878236f8313133dff1a2b766cd7c`](https://github.com/marijnheule/drat-trim/tree/effa1dcce85c878236f8313133dff1a2b766cd7c),
  built with `make drat-trim` in the upstream checkout on Darwin arm64
  using Apple Clang 21.0.0.
- [Issue #13](https://github.com/ozanerdem/sattle/issues/13),
  [approved execution plan v1](https://github.com/ozanerdem/sattle/issues/13#issuecomment-7861395839),
  and [build instructions and walkthrough](WALKTHROUGH.md).

## Commands and verdicts

Run each command from the repository root with `DRAT_TRIM` set to the
absolute path to the pinned executable.

```sh
fixtures=docs/tasks/issue-13/fixtures
python3 scripts/check_refutation.py --drat-trim "$DRAT_TRIM" \
  "$fixtures/four-binary.cnf" "$fixtures/four-binary.rup"
python3 scripts/check_refutation.py --drat-trim "$DRAT_TRIM" \
  "$fixtures/negative-unit.cnf" "$fixtures/four-binary.rup"
python3 scripts/check_refutation.py --drat-trim "$DRAT_TRIM" \
  "$fixtures/four-binary.cnf" "$fixtures/truncated.rup"
"$DRAT_TRIM" "$fixtures/extra-clause.cnf" "$fixtures/rat-only.drat" -I -f
"$DRAT_TRIM" "$fixtures/extra-clause.cnf" "$fixtures/rat-only.drat" -I -f -U
python3 scripts/check_refutation.py --drat-trim "$DRAT_TRIM" \
  "$fixtures/extra-clause.cnf" "$fixtures/rat-only.drat"
```

| Invocation | Expected | Observed |
| --- | --- | --- |
| Four binary clauses with the complete proof | Accept | Exit 0, `s VERIFIED` |
| Negative unit with the same proof | Reject the first addition | Exit 1, `RUP check failed` at proof line 1, `s NOT VERIFIED` |
| Four binary clauses with the truncated proof | Reject before invoking DRAT-trim | Exit 1, `Proof must end with an explicit empty clause` |
| Extended input with the RAT-only trace in DRAT mode | Accept | Exit 0, one RAT lemma, `s VERIFIED` |
| Same trace with `-U` | Reject the first addition | Exit 1, `RUP check failed` at proof line 1, `s NOT VERIFIED` |
| Same trace through the acceptance script | Reject the first addition | Exit 1, `RUP check failed` at proof line 1, `s NOT VERIFIED` |

## Repository checks

- `python3 scripts/check_readme.py --write` and
  `python3 scripts/check_readme.py` passed.
- `python3 -B -m unittest discover -s scripts` passed eight tests
  with Python 3.9.6 and `DRAT_TRIM` set. All three tests that invoke the
  external checker ran. The format tests also rejected a deletion and
  an addition after the empty clause.
- `git diff --check` passed.
- The [hosted workflow's Rust compatibility check](../../../.github/workflows/readme.yml)
  also passed locally. Compiling and running the example after removing
  its dialect marker printed `Strategy examples passed`.

## Docker verification against updated main

Sattle commit [`6def16964a269d7046ad08d953c6d228eba35011`](https://github.com/ozanerdem/sattle/commit/6def16964a269d7046ad08d953c6d228eba35011)
includes the Docker workflow from `main` at
[`de96a3690479c4ba061c1a141d1ff0178606f55a`](https://github.com/ozanerdem/sattle/commit/de96a3690479c4ba061c1a141d1ff0178606f55a).
The checks ran in Ubuntu 24.04 on `linux/amd64` using the
[Lima and Rosetta setup](../issue-8/WALKTHROUGH.md#start-docker-on-macos).
The [read-only volume](../issue-8/WALKTHROUGH.md#reuse-the-compiler-across-worktrees)
supplied the compiler from Rattle revision `3237c1496bb7566637d2bacf51c67d8c984d4e56`.
Its SHA-256 was `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.
Bazelisk 1.29.0 ran Bazel 9.3.1.

| Command in the container | Observed result |
| --- | --- |
| `bazel run --jobs=1 //examples/strategies:strategies` | Exit 0, `Strategy examples passed` |
| `bazel run --jobs=1 //:sattle` | Exit 0, `Hello, world!` |
| `DRAT_TRIM=/tmp/drat-trim-pr35/drat-trim python3 -B -m unittest discover -s scripts -v` | Exit 0, all eight tests passed with DRAT-trim rebuilt at the pinned revision |
| `python3 scripts/check_readme.py` | Exit 0 |
| `git diff --check de96a3690479c4ba061c1a141d1ff0178606f55a HEAD` | Exit 0 |

GCC emitted an implicit declaration warning for `getc_unlocked` in
the upstream checker. The build exited 0.

## Limits of the external checker results

These results cover the recorded fixtures and the external tool's
verdicts. Two direct checks with `-I -f -U` also showed why the script
checks the proof format and exit code. DRAT-trim reported `s VERIFIED`
with exit 0 on the truncated proof. With an input containing only an
empty clause (`p cnf 1 1` followed by `0`) and a proof containing only
`0`, DRAT-trim reported `s VERIFIED` with exit 1. The acceptance script
returned exit 1 in both cases. The
[verification plan](../../design.md#verification-plan) tracks the proof
of the Rattle checker and validation in a separate process.

README updated — Current status links the external check demonstrated by the fixture suite.
