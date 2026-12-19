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

## Docker on macOS

On an Apple M5 Mac with 16 GB of physical RAM, Lima 2.3.0 ran Docker
Engine 29.10.2 in a VM configured with two CPUs, 10 GiB of RAM and 16 GiB
of swap. The Ubuntu 24.04 `linux/amd64` container reported `x86_64` and
executed a 256-bit integer `vpxor` instruction through Rosetta. The
container fetched Sattle commit `e97fc91b871bc86711934436c39ebae6e068063a`
and the pinned Rattle revision above. The bootstrap started with
`JOBS=1 CARGO_BUILD_JOBS=1`. It took roughly nine hours on this Mac.
Stages 4 and 5 matched byte for byte. The compiler SHA-256 was
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.
Linux cgroup counters recorded peaks of 8.96 GiB of memory and 1.45 GiB
of swap in the container across bootstrap and verification.

| Command in Docker | Observed result |
| --- | --- |
| `bazel build --jobs=1 //toolchain/smoke:smoke` | Exit 0. Bazel checked the theorem of the library and of its test-bearing variant. |
| `bazel test --jobs=1 //toolchain/smoke:smoke_test --test_output=all` | Exit 0. `returns_each_boolean` passed. |
| `bazel run --jobs=1 //:sattle` | Exit 0. Printed `Hello, world!`. |
| `bazel run --jobs=1 //examples/strategies:strategies` | Exit 0. Printed `Strategy examples passed`. |
| README checker, Python tests and `git diff --check` | Exit 0. All three Python tests passed. |

Changing the postcondition to `result ≡ true` made the theorem build exit 1.
The verifier reported that the return goal fails for `value = false`.
Changing the runtime assertion to expect true from `echo_bool(false)`
made the test exit 3 and report that `returns_each_boolean` panicked.
After each edit was restored, the respective check passed again.

The library's Bazel rule declares no additional proof axioms and uses
Rattle's core proof tactic. The contract covers the return value and
totality of the fixture function. The starter and runtime smoke harness
use unproved builds.

Both executable checksums matched and both tools ran in a second amd64
container with the shared Docker volume mounted read-only. See the
[walkthrough](WALKTHROUGH.md) for the setup and deliberate failure checks
and the [PR report](https://github.com/ozanerdem/sattle/pull/34#issuecomment-7868994291)
for the tested source revision.

README updated — Verification roadmap, the strategy example command, Build the starter and Current status describe the smoke targets and the verified Docker workflow on macOS. The Docker proof build, runtime test and executable runs passed.
