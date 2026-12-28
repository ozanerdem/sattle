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

The CLI solves one DIMACS formula from a file or stdin.
[Build and run Sattle](#build-and-run-sattle) to try the two strategies
on the example below.

## Verification roadmap

The solver executable uses Rattle’s unproved build mode. A separate
[smoke library](#check-the-rattle-toolchain) gives the toolchain a total
Boolean function with a postcondition to verify. The verification work
has three levels, beginning with the evidence a user can check.

1. **Certified answers.** The [model checker](docs/tasks/issue-10/WALKTHROUGH.md)
   is proved to accept exactly those candidates that use only declared
   variables, give each a consistent value and satisfy the original
   decoded formula. The [RUP refutation checker](docs/tasks/issue-24/WALKTHROUGH.md)
   has a soundness contract for decoded traces. An accepted trace rules out
   every model of the corresponding formula.
   The [standalone checker](#check-a-certificate) validates a candidate
   against the original DIMACS input. The solver CLI requires the checker
   to accept its evidence before publishing SAT or UNSAT. The proofs
   cover decoded inputs.
   Decoding, conversion, I/O, and supervision of the checker process
   remain trusted.
2. **Verified deductions.** The [normalization proof](docs/tasks/issue-26/WALKTHROUGH.md)
   shows that deleting repeated literals and dropping tautological clauses
   preserves exactly the original models. The proof covers the check of
   the complete original and normalized databases after decoding.
   Proofs for trail updates, propagation, learning and undo remain open.
3. **Strategy-independent soundness.** The [abstract session theorem](docs/tasks/issue-27/WALKTHROUGH.md)
   proves that every completed answer is correct for any policy using
   the session, assuming the engine implements the transition and
   evidence-checking contracts. Proving that the working engine
   implements those contracts remains open.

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

Try each strategy with an initial budget of one new decision per search
request. Each command reads the formula from stdin.

```sh
bazel run --jobs=1 //:sattle -- --strategy negative --slice 1 < example.cnf
bazel run --jobs=1 //:sattle -- --strategy positive-restart --slice 1 < example.cnf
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
v -1 3 -2 0
```

You can check the model directly. The literal `-1` satisfies the first two
clauses and `3` satisfies the last. The value of `y` no longer matters, so the positive strategy can also return
`v -1 3 2 0`.

The [CLI tests](docs/tasks/issue-19/EVIDENCE.md) run both commands and
recheck their models. The [strategy tests](docs/tasks/issue-18/EVIDENCE.md)
record which decisions and deductions each request makes.

## How to write a strategy

The working library implements both policies over
[`StrategySession`](working/src/strategy.rt). The driver lends each
policy a handle to those operations. The
[standalone example](examples/strategies/src/main.rt) calls its scripted
trait `Session` and uses script-specific errors. It illustrates
preprocessing before search and fixed and conflict-triggered schedules
for inprocessing. The working session exposes both requests. After
[bootstrapping Rattle](#build-and-run-sattle), run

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
session. It rejects further search, restart, preprocessing and stop requests.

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

The working engine implements bounded clause vivification at decision
level zero. It tries removing one literal at a time and checks that the
earlier clauses imply each shorter clause before using it. A pass
reports how many candidates it checked and how many clauses it added.
See the [vivification walkthrough](docs/tasks/issue-29/WALKTHROUGH.md).

Call `Session::preprocess` or import [`PreprocessingSession`](working/src/strategy.rt)
to call it from a strategy. Use a positive budget and call it at most
once, while the loaded session is still searching and before its first
accepted search. The pass uses one host request and settles any
implications before it returns. A restart preserves the added clauses
and does not reopen preprocessing. The scripted example uses the same
request shape with its own error type.

<!-- readme:start passes -->
```rust
pub struct PreprocessWork {
    pub attempts: u64,
    pub additions: u64,
}

pub trait PreprocessingSession: Session {
    fn preprocess(&mut self, attempts: u64) -> Result<PreprocessWork, Self::Error>;
}
```
<!-- readme:end passes -->

This policy preprocesses once and searches only if the formula remains
unresolved. A pass can already supply a model or a refutation. See the
[preprocessing walkthrough](docs/tasks/issue-30/WALKTHROUGH.md).

<!-- readme:start preprocess -->
```rust
pub fn preprocess_then_search<S: PreprocessingSession>(
    s: &mut S, attempts: u64, slice: u64,
) -> Result<(), S::Error> {
    if s.status() == Status::Searching {
        s.preprocess(attempts)?;
    }
    negative_first(s, slice)
}
```
<!-- readme:end preprocess -->

Call `Session::inprocess` or import
[`SimplifyingSession`](working/src/strategy.rt) to reuse the pass between
searches. At least one accepted search must have run, and the session
must still be searching at level zero with propagation complete. Above
root, call `restart()` and check the status before requesting a pass.
Each pass uses one host request, even if it adds nothing. Repeated
passes are allowed and retain earlier clauses and their proof order.
See the [inprocessing walkthrough](docs/tasks/issue-32/WALKTHROUGH.md).

The scripted adaptive example
gives preprocessing 100 attempts. If it adds a clause,
the strategy tries up to 50 more candidates after a search with conflicts.
It returns to level zero first. A pass that adds nothing disables further
simplification. Each search allows up to 1,000 decisions. These limits
illustrate scheduling choices and have not been tuned.

<!-- readme:start adaptive -->
```rust
pub trait SimplifyingSession: PreprocessingSession {
    fn inprocess(&mut self, attempts: u64) -> Result<PreprocessWork, Self::Error>;
}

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

The scripted session supplies the observations and terminal status. The
test checks that the strategy skips its next simplification pass after
an unproductive one.

To compare the effect of scheduling alone, use two policies with the same
positive decision polarity, slice size and pass attempt budget. Neither
runs preprocessing. The fixed policy requests a pass after every two
search slices. The conflict-triggered policy requests one whenever a
slice reports a conflict. Both restart above root before a pass and
continue scheduling even when a pass adds nothing. The library policies
`fixed_inprocessing` and `conflict_inprocessing` also reject zero budgets
before their first request. Use a finite host request limit with the fixed
schedule because repeated restarts can revisit the same decisions.

<!-- readme:start inprocessing-schedules -->
```rust
fn simplify_between_searches<S: SimplifyingSession>(s: &mut S, attempts: u64)
    -> Result<(), S::Error> {
    if s.status() == Status::Searching && s.inspect().level > 0 {
        s.restart()?;
    }
    if s.status() == Status::Searching {
        s.inprocess(attempts)?;
    }
    Ok(())
}

pub fn fixed_inprocessing<S: SimplifyingSession>(s: &mut S, slice: u64, attempts: u64)
    -> Result<(), S::Error> {
    let mut slices = 0;
    while s.status() == Status::Searching {
        s.search(slice, Polarity::Positive, None)?;
        slices += 1;
        if slices == 2 {
            simplify_between_searches(s, attempts)?;
            slices = 0;
        }
    }
    Ok(())
}

pub fn conflict_inprocessing<S: SimplifyingSession>(s: &mut S, slice: u64, attempts: u64)
    -> Result<(), S::Error> {
    while s.status() == Status::Searching {
        let work = s.search(slice, Polarity::Positive, None)?;
        if work.conflicts > 0 {
            simplify_between_searches(s, attempts)?;
        }
    }
    Ok(())
}
```
<!-- readme:end inprocessing-schedules -->

The [paired inprocessing examples](docs/tasks/issue-33/WALKTHROUGH.md)
show how these schedules spend the host request budget on the same CNF.
They record the work and verify any model or refutation independently.
An [exploratory comparison](docs/tasks/issue-58/WALKTHROUGH.md) increases
the interval after a pass adds nothing. On the no-addition fixture,
this allows the strategy to complete its model where the fixed strategy
exhausts eight requests. The experiment uses test-only policies and
records work counts and independently checked certificates.
A [larger development comparison](docs/tasks/issue-60/WALKTHROUGH.md)
found productive passes after the interval grew, including at its
64-slice cap. Increasing intervals and search only concluded seven of
eight larger formulas. Search only used fewer host requests on every
matched conclusion. On a single-clause control with 65 declared
variables, increasing intervals repeated restarts at the cap and reached
its request limit. A [follow-up exploration](docs/tasks/issue-62/WALKTHROUGH.md)
defers further capped restarts after an unproductive pass until search
learns a clause. It reaches SAT on the 65-variable control, but on
php-7-6 it requests 68 passes without adding a clause and exhausts its
request limit. A [minimum-interval exploration](docs/tasks/issue-64/WALKTHROUGH.md)
requires both new learning and 16 or 64 search slices before resuming.
Both candidates preserve the verified SAT result on the 65-variable
control and recover productive passes on php-7-6. The 64-slice candidate
matches the increasing policy's work counts on php-7-6, where all five
compared policies exhaust the request limit. A [delayed-learning exploration](docs/tasks/issue-66/WALKTHROUGH.md)
adds 65 unused variables to php-6-5 so the deferred 64-slice policy learns
at slice 69 during suspension. Increasing intervals encounter no conflict,
and all three compared policies exhaust 512 requests. On php-7-6 with a
higher limit, all three obtain verified refutations. Search only uses
583 requests, compared with 725 for both scheduled policies. A
[single-pass exploration](docs/tasks/issue-68/WALKTHROUGH.md) replays the
335 requests before the first productive pass on php-7-6. Executing or
omitting that pass yields identical suffix request records and verified
refutations. The pass adds one clause and costs one extra request and
eight simplification attempts. A [final-pass exploration](docs/tasks/issue-70/WALKTHROUGH.md)
replays 724 requests on php-7-6. Executing the terminal pass or
omitting it and continuing search reaches verified UNSAT in 725
requests. The pass uses six simplification attempts and four additions
and saves one decision, 15 propagations and one conflict. The policies
remain experimental.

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

## Build and run Sattle

Use [Docker on macOS](#use-docker-on-macos) to run the pinned Rattle
compiler in an amd64 Linux container. After bootstrapping the compiler,
build Sattle from the repository root inside the container.

```sh
bazel build --jobs=1 //:sattle
bazel-bin/sattle example.cnf
```

Omit the file path or use `-` to read one formula from stdin.

| Option | Behavior |
| --- | --- |
| `--strategy negative\|positive-restart` | Choose the existing Rattle strategy. The default is `negative`. |
| `--slice N` | Set the initial number of decisions per search request. The default is 1, and the value must be positive. The positive strategy doubles the slice after a restart. |
| `--request-limit N` | Allow at most N search or restart requests. The default is unlimited. Zero allows deductions before the first decision and returns UNKNOWN if they leave search unfinished. |

The executable writes one result to stdout. Use its exit code to check
that the output is complete. A failed write can leave a partial stream.

| Exit code | Output |
| --- | --- |
| 10 | `s SATISFIABLE` and a total model on a `v` line |
| 20 | `s UNSATISFIABLE` and an additions-only RUP refutation ending with `0` |
| 0 | `s UNKNOWN` |
| 1 | Error diagnostic on stderr |

The SAT and UNSAT output can be saved as a candidate for the
[standalone checker](#check-a-certificate).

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
returns the Boolean it receives. The test harness calls the function
with both Boolean values in unproved build mode. See
the [walkthrough](docs/tasks/issue-8/WALKTHROUGH.md) for how to make each
check fail independently.

## Updating the examples

Edit the marked regions in [the Rattle example](examples/strategies/src/main.rt),
then run `python3 scripts/check_readme.py --write`. Follow the
[documentation checks](docs/task-profile.md) for behavior and status changes.

## Current status

- **Proved for the abstract session** — [Strategy-independent soundness](docs/tasks/issue-27/WALKTHROUGH.md)
  follows from the contracts for session operations and terminal evidence.
  The concrete engine still needs proofs that it implements those contracts.
- **Implemented** — [Bounded clause vivification at root](docs/tasks/issue-29/WALKTHROUGH.md)
  in the working engine. The pass checks shorter clauses by reverse unit
  propagation and keeps accepted additions in proof order.
- **Implemented** — [A strategy request for preprocessing](docs/tasks/issue-30/WALKTHROUGH.md).
  A strategy can try one bounded pass before search and inspect its settled result.
- **Implemented** — [Bounded inprocessing between searches](docs/tasks/issue-32/WALKTHROUGH.md).
  A strategy can run repeated passes at root after search. The tests
  check rejected calls, resumption after a pass and refutations with
  clauses from both search and inprocessing.
- **Implemented** — [Fixed and conflict-triggered inprocessing schedules](docs/tasks/issue-33/WALKTHROUGH.md).
  Paired fixtures compare request sequences and work counts under matched
  settings and check completed certificates against the original CNF.
- **Implemented** — A pinned Rattle toolchain and a
  [CLI for one DIMACS formula](docs/tasks/issue-19/WALKTHROUGH.md).
  SAT and UNSAT output include evidence accepted by the standalone checker.
  [Executable tests](docs/tasks/issue-20/WALKTHROUGH.md) evaluate both
  strategies' SAT models against the input and replay their UNSAT
  refutations with an independent checker.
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
  The constructor accepts [a normalized database](docs/tasks/issue-26/WALKTHROUGH.md)
  after checking every input clause and the declared variable count.
  The trail can undo one decision level at a time and keep root assignments.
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
- **Implemented** — [Seeded strategy-call replay and failure reduction](docs/tasks/issue-22/WALKTHROUGH.md).
  The session tests replay recorded calls on a fresh session, compare
  completed answers with truth tables, and reduce an injected mismatch
  from three clauses and seven calls to one clause and two calls.
