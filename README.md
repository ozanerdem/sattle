# Sattle

Sattle is a SAT solver under development in Rattle. Its goal is to let
researchers design and compare solving strategies without modifying the
solver itself.

Following [Tactix](https://arxiv.org/abs/2610.24369), Sattle will separate
the implementation of solving techniques from the strategies that combine
them. A strategy will observe the effects of each technique and use those
results to decide what to try next. The engine will enforce the rules
for each technique and produce evidence for its answers. The default strategy will use the same interface as any other.

The first milestone focuses on conflict-driven clause learning (CDCL).
Two strategies will use the same engine to explore how branching choices
and restart schedules affect search.

## Current status

- **Implemented** — A pinned Rattle toolchain, a Bazel target and a
  [starter executable](src/main.rt) that prints `Hello, world!`.
- **Example only** — [Rattle strategies and a scripted session](examples/strategies/src/main.rt). The example has not yet been built with Rattle.
- **Missing** — [Rattle tests, DIMACS input and model checking](https://github.com/ozanerdem/sattle/issues/2).
- **Missing** — [Propagation and backtracking](https://github.com/ozanerdem/sattle/issues/3),
  [clause learning and checked UNSAT proofs](https://github.com/ozanerdem/sattle/issues/4).
- **Missing** — [Strategy requests and bounded search](https://github.com/ozanerdem/sattle/issues/5),
  the [solver CLI](https://github.com/ozanerdem/sattle/issues/6) and
  [strategy interaction tests](https://github.com/ozanerdem/sattle/issues/7).

The examples below preview the proposed interface. You can
[build the starter](#build-the-starter) today or follow the
[first solver milestone](https://github.com/ozanerdem/sattle/issues/1).

## Verification roadmap

The starter runs with proofs disabled. We plan to verify Sattle in
three stages, beginning with the evidence a user can check.

1. **Certified answers.** Prove the [model](https://github.com/ozanerdem/sattle/issues/10)
   and [refutation](https://github.com/ozanerdem/sattle/issues/24) checkers correct
   for decoded inputs. A [separate process](https://github.com/ozanerdem/sattle/issues/25)
   must validate each candidate against the original formula before the
   driver publishes SAT or UNSAT. Parsing and I/O remain trusted.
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
The driver can issue another request until the solver finishes.

```sh
# Proposed CLI
bazel run //:sattle -- --strategy negative --slice 1 < example.cnf
bazel run //:sattle -- --strategy positive-restart --slice 1 < example.cnf
```

| Strategy | First decision | What happens before the engine returns |
| --- | --- | --- |
| `negative` | `x = false` | The first two clauses hold. The third forces `z = true`. |
| `positive-restart` | `x = true` | The first two clauses force opposite values of `y`. The engine learns `¬x`, returns to level zero and forces `z = true`. |

Both strategies reach the same point with `y` still free. Even though the
positive strategy used its decision budget, the engine finished resolving
the conflict. No restart is needed at level zero.

On the next request, either value of `y` completes a model. The expected
output for the negative strategy is

```text
s SATISFIABLE
v -1 -2 3 0
```

You can check the proposed answer directly. The literal `-1` satisfies the first two
clauses and `3` satisfies the last. The value of `y` no longer matters, so the positive strategy can also return
`v -1 2 3 0`.

The [solver design](docs/design.md) also describes how Sattle will produce
a checkable refutation for an unsatisfiable formula and return `UNKNOWN`
if stopped before reaching a conclusion.

## How to write a strategy with the proposed API

The [standalone example](examples/strategies/src/main.rt)
uses Rattle’s `#![dialect(Rust)]` and defines a proposed API. Its scripted
session checks the sequence of requests without solving a formula. After
[bootstrapping Rattle](#build-the-starter), the intended command is

```sh
bazel run //examples/strategies:strategies
```

### Choose the next request in `Strategy::next`

Keep the schedule in your strategy. Each time the engine is ready for a
request, you get a read-only view and the previous request’s report.
On the first call, `last` is `None`. Here is the complete negative-first
strategy.

<!-- readme:start strategy -->
```rust
pub trait Strategy {
    fn next(&mut self, view: &View, last: Option<&Report>) -> Request;
}

pub struct NegativeFirst;

impl Strategy for NegativeFirst {
    fn next(&mut self, _view: &View, _last: Option<&Report>) -> Request {
        Request::Search { decisions: 1, polarity: Polarity::Negative, first: None }
    }
}
```
<!-- readme:end strategy -->

A search chooses the lowest free variable by default. To override just
the first decision, pass a signed DIMACS literal such as `first: Some(-3)`.
The engine must reject an assigned or out-of-range variable before
changing state.

<!-- readme:start request -->
```rust
pub enum Request {
    // Use the lowest free variable after the optional signed DIMACS literal.
    Search { decisions: u64, polarity: Polarity, first: Option<i32> },
    Restart,
    Stop,
}
```
<!-- readme:end request -->

### Schedule CDCL search and restarts

The [Tactix paper](https://arxiv.org/abs/2610.24369v1) describes scheduling
operations through a public interface (§2.3). Its multiplier example
(§4.4) simplifies the formula before handing it to CDCL. Sattle’s smaller
interface leaves propagation, learning and backjumping inside `Search`.

This policy asks for a restart only when the **last slice** encountered
a conflict and ended above level zero. It doubles the next budget after
the restart succeeds. Saturating arithmetic keeps a large budget from
wrapping to zero.

<!-- readme:start restart -->
```rust
pub struct PositiveRestart {
    slice: u64,
}

impl PositiveRestart {
    pub fn new(slice: u64) -> Option<Self> {
        if slice == 0 { None } else { Some(Self { slice }) }
    }
}

impl Strategy for PositiveRestart {
    fn next(&mut self, view: &View, last: Option<&Report>) -> Request {
        if let Some(report) = last {
            match report.request {
                Request::Search { .. } => {
                    if report.delta.conflicts > 0 && view.level > 0 {
                        return Request::Restart;
                    }
                }
                Request::Restart => self.slice = self.slice.saturating_mul(2),
                Request::Stop => return Request::Stop,
            }
        }
        Request::Search { decisions: self.slice, polarity: Polarity::Positive, first: None }
    }
}
```
<!-- readme:end restart -->

In the CLI example, the conflict brings the solver back to level zero,
so the next request is another one-decision search. The scripted session
tests a different case where two decisions leave the solver above root.

<!-- readme:start schedule -->
```rust
let mut policy = PositiveRestart::new(2).unwrap();
let mut session = script(positive(2));
assert_eq!(drive(&mut session, &mut policy, 3), Ok(Status::Sat));
```
<!-- readme:end schedule -->

The three requests are search with budget 2, restart, then search with
budget 4. The scripted answer tests the driver’s handling of the last
request. It provides no evidence of satisfiability.

### Run either policy through the same driver

The session owns the model or proof. The driver returns the status,
propagates request errors and stops an unfinished run when its request
limit expires. A conclusion reached during loading or on the final
request takes precedence.

<!-- readme:start driver -->
```rust
pub fn drive<S: Session, P: Strategy>(
    session: &mut S, policy: &mut P, mut remaining: u64,
) -> Result<Status, S::Error> {
    let mut last = None;
    while session.status() == Status::Searching {
        if remaining == 0 {
            session.apply(Request::Stop)?;
            break;
        }
        let request = policy.next(&session.inspect(), last.as_ref());
        let delta = session.apply(request)?;
        last = Some(Report { request, delta });
        remaining -= 1;
    }
    Ok(session.status())
}
```
<!-- readme:end driver -->

### How a random walk searches for a model

Changing polarity or restart frequency still gives you CDCL. A random
walk starts with a complete assignment and flips a variable in an
unsatisfied clause. Tactix exposes local search as a separate operation.
Sattle’s first release has no such request, so this example runs
independently of `Strategy`.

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

## Build the starter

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

## Updating the examples

Edit the marked regions in [the Rattle example](examples/strategies/src/main.rt),
then run `python3 scripts/check_readme.py --write`. Follow the
[documentation checks](docs/task-profile.md) for behavior and status changes.
