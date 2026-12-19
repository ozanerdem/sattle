# Check the Rattle toolchain

The [smoke library](../../../toolchain/smoke/src/lib.rt) returns the Boolean
it receives. Its `#[total]` annotation requires termination without a
panic, and its `ensures` clause requires the result to equal the input.
The starter calls the function with `true` before printing its greeting.
The runtime test calls it with both Boolean values.

Follow the [bootstrap instructions](../../../README.md#build-the-starter)
on x86-64 Linux with AVX2. Run the commands from the Sattle checkout and
record the source revisions before editing the fixture.

```sh
git rev-parse HEAD
git -C third_party/rattle rev-parse HEAD
bazel build //toolchain/smoke:smoke
bazel test //toolchain/smoke:smoke_test --test_output=all
bazel run //:sattle
bazel run //examples/strategies:strategies
```

Expect the library build and the runtime test to pass. The starter should
print `Hello, world!` and the strategy example should print
`Strategy examples passed`.

## Make each check fail

Use a clean disposable checkout of the same revision with the pinned toolchain
bootstrapped. Save the exit code and diagnostic for each failure.

1. Change the postcondition to `ensures { result ≡ true }`. The function
   still returns `false` for input `false`. Rerun
   `bazel build //toolchain/smoke:smoke` and expect a nonzero exit from the
   proof step for the postcondition. Restore the line and rerun the build.
2. Change only `assert!(!echo_bool(false));` to
   `assert!(echo_bool(false));`. Rerun
   `bazel test //toolchain/smoke:smoke_test --test_output=all` and expect a
   nonzero exit from the failed assertion. Restore the line and rerun the test.

Confirm the fixture is restored with
`git diff --exit-code -- toolchain/smoke`. The proof build and the test
exercise separate checks. The starter and test harness run with proofs
disabled. The strategy example exercises scripted requests.

See the [verification plan](../../design.md#verification-plan) for how
this fixture relates to the solver and the [evidence](EVIDENCE.md) for
observed results. [Issue #8](https://github.com/ozanerdem/sattle/issues/8)
