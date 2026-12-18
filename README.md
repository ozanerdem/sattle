# Sattle

A SAT solver project in Rattle. The starter executable prints `Hello, world!`.

See the [solver design](docs/design.md) for the proposed strategy interface,
worked example and implementation milestones.

## Build and run

Use x86-64 Linux with AVX2 and install Bazelisk as `bazel`. Follow the upstream
bootstrap prerequisites for Rust, GCC, and the GNU command-line tools. Allow
32 GiB of memory and several hours for the initial compiler bootstrap. [Rattle build instructions](https://github.com/anthropics/rattle/tree/main/rattle#building-from-source)

From the repository root, initialize the pinned checkout and build the compiler once.

```sh
git submodule update --init
(
    cd third_party/rattle/antt &&
    rustup target add x86_64-unknown-linux-musl &&
    cd ../rattle &&
    ./bootstrap.sh
)
```

Build and run the starter program from the repository root.

```sh
bazel run //:sattle
```

The starter target uses Rattle's unproved build mode.
