# Rattle toolchain smoke check evidence

The compatibility checks passed on Darwin arm64 with `rustc 1.88.0`
(`6b00bc388`, 2025-06-23). The checks ran on the smoke fixture in this
revision, based on Sattle commit `110401c9fdfffb832b5afb00e6e81ac9acd1e6b8`.
The Rattle gitlink is `3237c1496bb7566637d2bacf51c67d8c984d4e56`.

## Observed results

With a fresh temporary directory in `tmp`, run these commands from the
repository root. The temporary Rust sources omit the Rattle dialect
markers and proof annotations.

```sh
tmp=$(mktemp -d)
tail -n +2 examples/strategies/src/main.rt > "$tmp/strategy.rs"
rustc --edition 2021 "$tmp/strategy.rs" -o "$tmp/strategy"
"$tmp/strategy"

sed '/^#\[total\]$/d; /^    ensures /d' toolchain/smoke/src/lib.rt > "$tmp/smoke.rs"
rustc --edition 2021 --test "$tmp/smoke.rs" -o "$tmp/smoke_test"
"$tmp/smoke_test"

rustc --edition 2021 --crate-type lib "$tmp/smoke.rs" -o "$tmp/libsmoke.rlib"
tail -n +2 src/main.rt > "$tmp/starter.rs"
rustc --edition 2021 --extern smoke="$tmp/libsmoke.rlib" "$tmp/starter.rs" -o "$tmp/starter"
"$tmp/starter"
```

The strategy example printed `Strategy examples passed`. The smoke test
reported one pass, and the starter printed `Hello, world!`. All exited 0.
In a temporary copy of `smoke.rs`, changing the second assertion to
`assert!(echo_bool(false));` and recompiling the test produced
`assertion failed: echo_bool(false)` and exit 101. The source fixture
retains the passing assertion.

`python3 scripts/check_readme.py` and `git diff --check` exited 0.
`python3 -B -m unittest discover -s scripts` passed all three tests.
The marked example regions did not change.

## Native results pending

The required x86-64 Linux AVX2 environment with the bootstrapped Rattle
compiler was unavailable. The optional native CI job is disabled and
the repository has no registered self-hosted runner. The
[walkthrough](WALKTHROUGH.md) lists the native commands, expected results
and both deliberate failure checks. The Rust runs cover the shared
syntax and runtime behavior of the fixtures.

The library's Bazel rule declares no additional proof axioms and uses
Rattle's core proof tactic. A native build is needed to record the
verifier output and any reported axioms. The contract covers the return
value and totality of the fixture function. The starter and the runtime
smoke harness use unproved builds.

README updated — Verification roadmap, the strategy example command, Build the starter and Current status describe the smoke targets and the pending native checks. The README check and Rust compatibility runs passed.
