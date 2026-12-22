# Sattle

Sattle is a SAT solver under development in Rattle. Its goal is to let
researchers design and compare solving strategies without modifying the
solver itself.

Following [Tactix](https://arxiv.org/abs/2610.24369), Sattle will separate
the implementation of solving techniques from the strategies that combine
them. A strategy will observe the effects of each technique and use those
results to decide what to try next. The engine will enforce the rules
for each technique and produce evidence for its answers. The default
strategy will use the same interface as any other.

The first milestone focuses on conflict-driven clause learning (CDCL).
Two strategies will use the same engine to explore how branching choices
and restart schedules affect search.

The examples below preview the proposed interface. You can
[build the starter](#build-the-starter) today or follow the
[first solver milestone](https://github.com/ozanerdem/sattle/issues/1).

## Verification roadmap

The starter runs with proofs disabled. A separate
[smoke library](#check-the-rattle-toolchain) gives the toolchain a total
Boolean function with a postcondition to verify. We plan to verify Sattle
in three stages, beginning with the evidence a user can check.

1. **Certified answers.** The [model checker](docs/tasks/issue-10/WALKTHROUGH.md)
   is proved to accept exactly those candidates that use only declared
   variables, give each a consistent value and satisfy the original
   decoded formula. The [RUP refutation checker](docs/tasks/issue-24/WALKTHROUGH.md)
   has a soundness contract for decoded traces. An accepted trace rules out
   every model of the corresponding formula.
   The [standalone checker](#check-a-certificate) validates a candidate
   against the original DIMACS input. The future solver CLI will use its
   verdict before publishing SAT or UNSAT. The proofs cover decoded inputs.
   Decoding, conversion, I/O, and supervision of the checker process
   remain trusted.
2. **Verified deductions.** Prove that normalization, propagation,
   learning and undo preserve the solver's logical invariants.
3. **Strategy-independent soundness.** Prove that every completed answer
   is correct for any policy using the checked interface. A policy can
   still waste time or stop with UNKNOWN.

See the [proof boundaries](docs/design.md#verification-plan) and
[task dependencies](docs/tasks.md).

## How the first decision can cause a conflict

Can we assign truth values to `x`, `y` and `z` so that all three clauses
hold? In DIMACS CNF, the numbers `1`, `2` and `3` stand for those variables.
A minus sign negates a variable and `0` ends a clause.

```sh
cat > example.cnf <<'EOF'
p cnf 3 3
-1  2 0
-1 -2 0
 1  3 0
EOF
```

Try each strategy with a budget of one new decision per search request.
The strategy can call `search` again until the solver finishes.

```sh
# Proposed CLI
bazel run //:sattle -- --strategy negative --slice 1 < example.cnf
bazel run //:sattle -- --strategy positive-restart --slice 1 < example.cnf
```

| Strategy | First decision | What happens before the engine returns |
| --- | --- | --- |
| `negative` | `x = false` | The first two clauses hold. The third forces `z = true`. |
| `positive-restart` | `x = true` | The first two clauses force opposite values of `y`. The engine learns `¬x`, returns to level zero and forces `z = true`. |

Both strategies leave `y` free. The negative run stays at its first
decision level. The positive run finishes resolving the conflict before
returning and resumes from level zero.

On the next request, either value of `y` completes a model. The expected
output for the negative strategy is

```text
s SATISFIABLE
v -1 -2 3 0
```

You can check the proposed answer directly. The literal `-1` satisfies the first two
clauses and `3` satisfies the last. The value of `y` no longer matters, so the positive strategy can also return
`v -1 2 3 0`.

The working library tests both runs and checks their models. See the
[issue #18 evidence](docs/tasks/issue-18/EVIDENCE.md) for the requests,
including what happens when the host runs out of requests.

## How to write a strategy

The working library implements both policies over
[`StrategySession`](working/src/strategy.rt). The driver lends each
policy a handle to those operations. The
[standalone example](examples/strategies/src/main.rt) calls its scripted
trait `Session` and uses script-specific errors. It also shows proposed
simplification operations. After [bootstrapping Rattle](#build-the-starter), run

```sh
bazel run --jobs=1 //examples/strategies:strategies
```

The expected output is `Strategy examples passed`. See the
[verification record](docs/tasks/issue-8/EVIDENCE.md) for the checks run so far.

### Write the search loop in your strategy

The host loads the formula and lends the strategy a mutable session.
Call a method to run an operation immediately. `Work` counts decisions,
propagations, conflicts and learned clauses during that call. The
read-only `View` includes cumulative work, status, the current decision
level, the number assigned and whether search is available.
`value(3)` returns `Some(Some(true))` when variable 3 is true,
`Some(None)` while it is free and `None` if its index is outside the
declared range. The working session implements these observations,
bounded search, restart and stop. Calling `stop()` while searching sets
`Status::Unknown` with zero additional work. You can still inspect the
session. It rejects further search, restart and stop requests.

<!-- readme:start session -->
```rust
pub trait Session {
    type Error;
    fn status(&self) -> Status;
    fn inspect(&self) -> View;
    fn value(&self, variable: u64) -> Option<Option<bool>>;
    fn search(&mut self, decisions: u64, polarity: Polarity, first: Option<i32>)
        -> Result<Work, Self::Error>;
    fn restart(&mut self) -> Result<Work, Self::Error>;
    fn stop(&mut self) -> Result<(), Self::Error>;
}
```
<!-- readme:end session -->

The simplest policy repeatedly calls `search` with a positive decision
budget. It prefers the lowest free variable and tries false first.
Passing `Some(-3)` instead of `None` overrides just the first decision.
The engine rejects invalid or assigned variables before changing state.

<!-- readme:start strategy -->
```rust
pub fn negative_first<S: Session>(s: &mut S, slice: u64) -> Result<(), S::Error> {
    while s.status() == Status::Searching {
        s.search(slice, Polarity::Negative, None)?;
    }
    Ok(())
}
```
<!-- readme:end strategy -->

In the working library, both policies reject an initial slice of zero.
The host can call `Session::load_with_limit` with a request limit, then
use `run_default` for the negative-first policy or pass another policy to
`run_strategy`. Each accepted search or restart uses one request. Root
propagation and the last accepted request can still produce a checked
conclusion. If the session is still searching when the limit reaches
zero, it returns UNKNOWN.

On a normal policy return, the host stops any unfinished search and
reads the status from the session. The policy's error goes back to the
caller. The session exposes a checked model for SAT and a replayed
refutation for UNSAT.

### Decide whether to restart after a conflict

The second policy uses conflicts from the latest search. The working
session accepts a restart only while searching above level zero. Restart
keeps the level-zero assignments and their reasons, preserves the
learned clauses in proof order, and reports the work spent settling
propagation. After a successful restart, the policy doubles the
decision slice up to `u64::MAX`. If the search used the last request,
the session reports UNKNOWN before the policy can request a restart.

<!-- readme:start restart -->
```rust
pub fn positive_restart<S: Session>(s: &mut S, mut slice: u64) -> Result<(), S::Error> {
    while s.status() == Status::Searching {
        let work = s.search(slice, Polarity::Positive, None)?;
        let after = s.inspect();
        if work.conflicts > 0 && after.status == Status::Searching && after.level > 0 {
            s.restart()?;
            slice = slice.saturating_mul(2);
        }
    }
    Ok(())
}
```
<!-- readme:end restart -->

On the three-clause example above, the conflict returns the session to
level zero, so the policy searches again. A separate engine fixture
tests `search(2)`, `restart()` and `search(4)` after a conflict above
level zero. See the [recorded requests and models](docs/tasks/issue-18/EVIDENCE.md).

### Combine preprocessing and inprocessing

The next [two milestones](docs/tasks.md#preprocessing-and-inprocessing)
will let strategies simplify clauses before search (preprocessing) and
between searches (inprocessing). The proposed first technique tries to
remove a literal from a clause. The engine must justify each shorter
clause before using it. Each pass reports how many candidates it tried
and how many shorter clauses it added.

<!-- readme:start passes -->
```rust
pub struct Pass {
    pub attempts: u64,
    pub additions: u64,
}

pub trait SimplifyingSession: Session {
    fn preprocess(&mut self, attempts: u64) -> Result<Pass, Self::Error>;
    fn inprocess(&mut self, attempts: u64) -> Result<Pass, Self::Error>;
}
```
<!-- readme:end passes -->

This example gives preprocessing 100 attempts. If it adds a clause,
the strategy tries up to 50 more candidates after a search with conflicts.
It returns to level zero first. A pass that adds nothing disables further
simplification. Each search allows up to 1,000 decisions. These limits
illustrate scheduling choices and have not been tuned.

<!-- readme:start adaptive -->
```rust
pub fn adaptive<S: SimplifyingSession>(s: &mut S) -> Result<(), S::Error> {
    if s.status() != Status::Searching { return Ok(()); }
    let initial = s.preprocess(100)?;
    let mut simplify = initial.additions > 0;
    while s.status() == Status::Searching {
        let work = s.search(1_000, Polarity::Negative, None)?;
        if s.status() != Status::Searching || !simplify || work.conflicts == 0 {
            continue;
        }
        if s.inspect().level > 0 { s.restart()?; }
        if s.status() == Status::Searching {
            simplify = s.inprocess(50)?.additions > 0;
        }
    }
    Ok(())
}
```
<!-- readme:end adaptive -->

The script checks that the strategy skips the next pass after an
unproductive one. It supplies the observations and terminal status itself.
The solver does not implement these techniques yet.

### How a random walk searches for a model

Changing polarity or restart frequency still gives you CDCL. A random
walk starts with a complete assignment and flips a variable in an
unsatisfied clause. Tactix exposes local search as a separate operation.
Sattle’s first release has no such request, so this example runs
independently of the session.

For the three clauses above, `unsatisfied` returns the two variable
indices of the first false clause. The walk uses a seeded xorshift
generator to choose which variable to flip.

<!-- readme:start walk -->
```rust
fn unsatisfied(v: &[bool; 3]) -> Option<(usize, usize)> {
    if v[0] && !v[1] { return Some((0, 1)); }
    if v[0] && v[1] { return Some((0, 1)); }
    if !v[0] && !v[2] { return Some((0, 2)); }
    None
}

// None means UNKNOWN. Check the candidate even after the last allowed flip.
fn walk(mut v: [bool; 3], seed: u32, mut flips: u64) -> Option<[bool; 3]> {
    let mut rng = if seed == 0 { 1 } else { seed };
    loop {
        let (a, b) = match unsatisfied(&v) {
            None => return Some(v),
            Some(pair) => pair,
        };
        if flips == 0 { return None; }
        rng ^= rng << 13;
        rng ^= rng >> 17;
        rng ^= rng << 5;
        let i = if rng & 1 == 0 { a } else { b };
        v[i] = !v[i];
        flips -= 1;
    }
}
```
<!-- readme:end walk -->

Starting with all variables false, only `(x ∨ z)` fails. Seed 1 picks
`z` on the first flip, giving the model `-1 -2 3`. Exhausting the budget
without a model means UNKNOWN. A failed walk cannot establish UNSAT.

## Check a certificate

After [bootstrapping Rattle](#use-docker-on-macos), build the checker and
check its library proofs. The example supplies a model for a formula
whose only clause requires variable 1 to be true.

```sh
bazel build --jobs=1 //certificate:verified
printf 'p cnf 1 1\n1 0\n' > example.cnf
printf 's SATISFIABLE\nv 1 0\n' > example.cert
bazel run --jobs=1 //certificate:check -- "$PWD/example.cnf" "$PWD/example.cert"
```

The checker exits `0` for this model and writes nothing to stdout. Use
`-` for either input to read it from stdin. The
[walkthrough](docs/tasks/issue-25/WALKTHROUGH.md) shows the refutation
format, the exit codes, and which inputs the proofs cover.

## Build the starter

Use [Docker on macOS](#use-docker-on-macos) to run the pinned Rattle
compiler in an amd64 Linux container. After bootstrapping the compiler,
build and run the starter from the repository root inside the container.

```sh
bazel run --jobs=1 //:sattle
```

The starter target uses Rattle's unproved build mode.

### Use Docker on macOS

The container needs to execute x86-64 code with AVX2. On Apple Silicon,
the setup in the [Docker walkthrough](docs/tasks/issue-8/WALKTHROUGH.md#start-docker-on-macos)
uses Lima and Rosetta for that translation. It has run an AVX2 probe with
a two-CPU, 10 GiB VM and 16 GiB of guest swap. The compiler bootstrap and
the proof and runtime checks passed on that configuration. Reuse the
container or [share the compiler with another checkout](docs/tasks/issue-8/WALKTHROUGH.md#reuse-the-compiler-across-worktrees).

### Check the Rattle toolchain

After bootstrapping the compiler, build the library to check its proof,
then run the Bazel test to exercise both inputs to the same function.

```sh
bazel build --jobs=1 //toolchain/smoke:smoke
bazel test --jobs=1 //toolchain/smoke:smoke_test --test_output=all
```

The library promises that the function terminates without panicking and
returns the Boolean it receives. The starter calls the function before
printing its greeting. The test harness runs with proofs disabled. See
the [walkthrough](docs/tasks/issue-8/WALKTHROUGH.md) for how to make each
check fail independently.

## Updating the examples

Edit the marked regions in [the Rattle example](examples/strategies/src/main.rt),
then run `python3 scripts/check_readme.py --write`. Follow the
[documentation checks](docs/task-profile.md) for behavior and status changes.

## Current status

- **Planned after the first release** — [Preprocessing](https://github.com/ozanerdem/sattle/issues/28) and [inprocessing](https://github.com/ozanerdem/sattle/issues/31).
- **Implemented** — A pinned Rattle toolchain and
  [starter executable](src/main.rt) that prints `Hello, world!`.
- **Implemented** — [Shared CNF semantics in AnTT](docs/tasks/issue-23/WALKTHROUGH.md)
  and a proved conversion from a decoded signed integer to a bounded literal.
- **Implemented** — [Independent refutation checks for DIMACS fixtures](docs/tasks/issue-13/WALKTHROUGH.md).
  The acceptance script uses pinned DRAT-trim to check additions by reverse
  unit propagation and requires a final empty clause.
- **Implemented** — [Rattle refutation checker for decoded RUP traces](docs/tasks/issue-24/WALKTHROUGH.md).
  Its soundness theorem covers acceptance against the original decoded CNF formula.
- **Verified in Docker on macOS** — [Bazel proof and runtime test targets](toolchain/smoke/BUILD.bazel)
  for the same Boolean function.
- **Example only** — [Rattle strategies and a scripted session](examples/strategies/src/main.rt)
  built and run with the pinned compiler in Docker.
- **Implemented** — [DIMACS parsing and original input retention](docs/tasks/issue-9/WALKTHROUGH.md).
  The parser preserves the declared variables, original clauses and exact
  bytes read from a file or stdin.
- **Implemented** — [Total model checking](docs/tasks/issue-10/WALKTHROUGH.md).
  The library checks every original clause and requires a value for every
  declared variable, including variables that occur in no clause.
- **Implemented** — [Standalone certificate validation](#check-a-certificate)
  for total models and additions-only RUP refutations.
- **Implemented** — The [working clause database and reversible assignment trail](docs/tasks/issue-11/WALKTHROUGH.md).
  The database normalizes a copy of the input. The trail can undo one decision
  level at a time and keep root assignments.
- **Implemented** — [Two-watched-literal propagation](docs/tasks/issue-12/WALKTHROUGH.md)
  in the working solver. Loading and propagating after a decision reach
  unit closure or report a conflicting clause. Undo restores the preceding
  trail and keeps the current watch positions.
- **Implemented** — [First-UIP clause learning](docs/tasks/issue-14/WALKTHROUGH.md)
  in the working engine. It checks each addition by reverse unit
  propagation, jumps to the level where the learned clause forces an
  assignment, and retains the clause across undo.
- **Implemented** — [Refutations for root conflicts](docs/tasks/issue-15/WALKTHROUGH.md).
  The working engine returns the learned clauses in derivation order,
  followed by the empty clause, after replay against the original formula.
- **Implemented** — [Session inspection and bounded search](docs/tasks/issue-16/WALKTHROUGH.md).
  A strategy can inspect assignments and request a decision slice. The
  session finishes propagation and conflict handling before returning and
  checks terminal candidates against the original formula.
- **Implemented** — [Session restart and stop](docs/tasks/issue-17/WALKTHROUGH.md).
  Restart returns a searching session to level zero and preserves
  learned clauses and proof history. Stop ends search with UNKNOWN and
  keeps the session inspectable.
- **Implemented** — [Negative-first and positive-first strategies with a host request limit](docs/tasks/issue-18/WALKTHROUGH.md).
  Both use the working session. The tests check models on the same
  formula, exercise a restart above level zero, and cover exhaustion
  and a conclusion on the last allowed request.
- **Verified in Docker on macOS** — [Both strategies on 256 two-variable formulas](docs/tasks/issue-21/WALKTHROUGH.md).
  All 512 session verdicts agreed with truth tables, and the standalone
  checker accepted every model and refutation.
- **Missing** — The [solver CLI](https://github.com/ozanerdem/sattle/issues/6) and
  [seeded request replay](https://github.com/ozanerdem/sattle/issues/22).
