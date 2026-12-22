# Check the Rattle toolchain

The [smoke library](../../../toolchain/smoke/src/lib.rt) returns the Boolean
it receives. Its `#[total]` annotation requires termination without a
panic, and its `ensures` clause requires the result to equal the input.
The original starter called the function with `true` before printing its
greeting. The runtime test calls it with both Boolean values.

## Start Docker on macOS

On Apple Silicon, install Docker and Lima with Homebrew, then start a
Linux VM with Rosetta. The numbers below are the settings used for the
first test on a 16 GB Mac. They are starting values you can adjust.

```sh
brew install docker lima
limactl start --yes --name=sattle-docker --vm-type=vz --rosetta \
    --cpus=2 --memory=10 --disk=60 --mount-none template:docker
export DOCKER_HOST="unix://$HOME/.lima/sattle-docker/sock/docker.sock"
docker run --platform linux/amd64 --name sattle-rattle \
    --volume sattle-rattle-toolchains:/toolchains -it ubuntu:24.04 bash
```

In the container, `uname -m` should print `x86_64`. The pinned compiler
also uses AVX2 instructions. If the bootstrap runs out of memory, the
test setup used 16 GiB of swap inside the Lima VM. Enable it from a
separate macOS terminal with spare disk space.

```sh
limactl shell sattle-docker -- sudo sh -ec '
  if [ ! -e /sattle.swap ]; then
    fallocate -l 16G /sattle.swap
    chmod 600 /sattle.swap
    mkswap /sattle.swap
  fi
  if ! swapon --noheadings --show=NAME | grep -Fxq /sattle.swap; then
    swapon /sattle.swap
  fi
'
```

## Bootstrap Rattle inside the container

Install the build dependencies in the Ubuntu shell. Install
[Rustup](https://rustup.rs/) and the Linux amd64
[Bazelisk binary](https://github.com/bazelbuild/bazelisk/releases) as
`bazel` on the container's `PATH`.

```sh
apt-get update
apt-get install -y --no-install-recommends build-essential ca-certificates curl git python3 unzip zip
git clone https://github.com/ozanerdem/sattle.git
cd sattle
```

For PR verification, fetch and check out its head before initializing the
submodule. For example, for PR #34 use
`git fetch origin refs/pull/34/head` and `git switch --detach FETCH_HEAD`.

```sh
git submodule update --init
(
    cd third_party/rattle/antt &&
    rustup target add x86_64-unknown-linux-musl &&
    cd ../rattle &&
    JOBS=1 CARGO_BUILD_JOBS=1 ./bootstrap.sh
)
```

The bootstrap writes `third_party/rattle/rattle/build/rattle`. Keep the
named container to reuse the compiler. After exiting the shell, reopen it
with `docker start -ai sattle-rattle` on the Mac. In a fresh terminal,
set `DOCKER_HOST` as shown above first.

## Reuse the compiler across worktrees

Keep a copy of the finished Linux executable for each Rattle revision.
From the bootstrapped checkout inside Docker, copy it to the shared
volume mounted at `/toolchains` in the setup above.

```sh
revision=$(git -C third_party/rattle rev-parse HEAD)
install -Dm755 third_party/rattle/rattle/build/rattle "/toolchains/$revision/rattle"
```

For a new checkout in a separate container, mount the volume with
`--volume sattle-rattle-toolchains:/toolchains:ro`. Initialize the
submodule and install the compiler for the revision it pins. Bazel reads
the compiler from the submodule's `build/rattle` path.

```sh
git submodule update --init
revision=$(git -C third_party/rattle rev-parse HEAD)
install -Dm755 "/toolchains/$revision/rattle" third_party/rattle/rattle/build/rattle
```

If you use a separate Docker volume for each revision, mount it at
`/toolchains/$revision` when creating the container. For example, a
volume named `sattle-rattle-${revision}` can be mounted with
`--volume "sattle-rattle-${revision}:/toolchains/${revision}:ro"` on `docker run`.

The saved Rattle executable includes the AnTT code it needs for Bazel
checks. To invoke AnTT separately, also save the executable at
`third_party/rattle/rattle/build/cargo/release/antt` after bootstrapping.

## Run the checks

Run the commands from the Sattle checkout inside the container. Record
the source revisions before editing the fixture.

```sh
git rev-parse HEAD
git -C third_party/rattle rev-parse HEAD
bazel build --jobs=1 //toolchain/smoke:smoke
bazel test --jobs=1 //toolchain/smoke:smoke_test --test_output=all
bazel run --jobs=1 //examples/strategies:strategies
```

Expect the library build and the runtime test to pass. The strategy
example should print `Strategy examples passed`. To run the current solver,
use a DIMACS input as shown in the
[README](../../../README.md#build-and-run-sattle).

## Make each check fail

Use the clean checkout in the container with the pinned toolchain
bootstrapped. Save the exit code and diagnostic for each failure.

1. Change the postcondition to `ensures { result ≡ true }`. The function
   still returns `false` for input `false`. Rerun
   `bazel build --jobs=1 //toolchain/smoke:smoke` and expect a nonzero exit from the
   proof step for the postcondition. Restore the line and rerun the build.
2. Change only `assert!(!echo_bool(false));` to
   `assert!(echo_bool(false));`. Rerun
   `bazel test --jobs=1 //toolchain/smoke:smoke_test --test_output=all` and expect a
   nonzero exit from the failed assertion. Restore the line and rerun the test.

Confirm the fixture is restored with
`git diff --exit-code -- toolchain/smoke`. The proof build and the test
exercise separate checks. The starter and test harness run with proofs
disabled. The strategy example exercises scripted requests.

See the [verification plan](../../design.md#verification-plan) for how
this fixture relates to the solver and the [evidence](EVIDENCE.md) for
observed results. [Issue #8](https://github.com/ozanerdem/sattle/issues/8)
