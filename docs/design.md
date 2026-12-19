# Sattle solver design

Sattle aims to let researchers design and compare SAT solving strategies
without changing the engine. Following [Tactix](https://arxiv.org/abs/2610.24369),
the proposed interface separates how a technique works from when a
strategy chooses to use it.

## How strategies combine techniques

A strategy requests an operation, observes its effects and uses that
information to choose the next operation. It can keep a history across
requests. The engine decides whether a request is legal, performs the
deductions and produces evidence for the answer. The default strategy
uses the same public interface as every other strategy.

For example, a researcher might ask whether to simplify clauses at fixed
intervals or only when search progress slows. To compare these policies,
both would call the same simplification routine. The researcher would
change the scheduling rule in the strategy and compare runs on the same
inputs under matched limits. Clause simplification is a future example.

Before exposing a new technique, specify when it can run, what changes
it makes, what the strategy can observe, where it can stop and what
survives a restart. Explain how to check its deductions and recover a
model or refutation for the original input. A new scheduling rule for
existing techniques should require changes only to the strategy.

## What the first milestone tests

The first solver will accept one DIMACS CNF formula and run either of two
strategies on a single-threaded conflict-driven clause learning (CDCL)
engine. They vary branching and restart decisions. A strategy can request
a bounded stretch of search, inspect the result and decide whether to
continue, restart or stop. This keeps strategy calls out of the loop
that visits clauses. The current executable still prints a greeting.

## Why a single decision can trigger several deductions

Consider the three clauses (¬x ∨ y), (¬x ∨ ¬y) and (x ∨ z). No unit
clause forces an initial choice. Ask the engine to search for one decision
with x preferred true.

1. Setting x true forces opposite values for y. Resolving the first two
   clauses on y gives the learned unit ¬x.
2. The engine backtracks to level zero, asserts ¬x and propagates z.
   The decision budget has run out, but these consequences belong to the
   same request.
3. The strategy sees one decision, one conflict, one learned unit and a
   root assignment of x false and z true. It can now choose either value
   for y. Both give a model of the original formula.

A second strategy can try x false first and avoid that conflict. Keep this
example as a regression for both the decision boundary and the difference
between strategies. The initial engine requires a total assignment before
reporting SAT.

## Verification plan

In the example, a checker can verify a model with x false and z true
without replaying the conflict. It still needs a value for y because
Sattle requires a total assignment. A separate process will check the
answer against the original input before the driver publishes it.
All three levels are proposals. The starter skips proofs.

### Level 1 — Check each answer against the original formula

Use AnTT, Rattle’s proof language, to define the shared model. The original formula F
contains a declared count n and a list of clauses. A literal pairs a
variable in 1 through n with a sign. Validate the range before conversion,
including the most negative signed integer. Zero terminates a clause.
A ghost field records a proof that the index is positive without taking
space at runtime. A separate contract relates the index to the formula’s
upper bound n.

A model M assigns exactly one Boolean to every declared variable. A
clause holds if any literal holds. A formula holds if every clause holds.
Thus an empty clause fails and an empty conjunction succeeds. F entails
a clause when every model of F satisfies it.

Prove two contracts over decoded inputs in Rattle using AnTT.

| Candidate | Required theorem |
| --- | --- |
| SAT with M | The model checker accepts exactly the total assignments satisfying F. |
| UNSAT with a reverse unit propagation (RUP) trace P | If the RUP checker accepts P against F, no model satisfies F. |

RUP checks whether a proposed clause follows
from earlier clauses. For example, to check the learned unit ¬x, assume
x is true. The first two clauses force both y and ¬y. That contradiction
shows why adding ¬x cannot remove a model.

For each addition, start again by assuming all its literals are false.
Contradictory assumptions already give conflict. Otherwise scan only
preceding clauses for units. Each forced literal preserves every model
extending the assignment. A conflict therefore proves entailment. Only
then append the clause. Induction preserves the models of F until an
accepted empty clause rules them all out. Require that final step even
when F contains an empty clause.

Keep proved libraries independent of unproved crates, solver watches and
trail state. Prove that the pure checks terminate without panicking.
Each successful propagation assigns a previously free variable. Each
replay step consumes one entry in the finite proof. Record axioms and demonstrate a false contract fails
verification. Keep an external checker for independent acceptance tests.

The driver preserves the original bytes independently of search, including
for stdin. The standalone checker reads those bytes and the complete
candidate. Publish a conclusion only after matching the claim to successful
validation. Reject missing, malformed or trailing evidence. Checker or I/O
failure is an error. A stopped run needs no certificate. Document trust in
decoding, serialization, process supervision, the Rattle frontend and
execution environment. A theorem over decoded values alone cannot establish
that the bytes were interpreted correctly.

### Level 2 — Prove that deductions preserve solutions consistent with the trail

Give mutable storage an abstract model. Test these obligations during
Level 1 and prove them later using contracts over old and new state.

| Operation | Required invariant or transition |
| --- | --- |
| Normalize or learn | The working database and F have exactly the same models over the declared range. Prove resolution soundness separately from the first-UIP and jump properties. |
| Enqueue | Each variable occurs at most once on the trail. The reason for an implication belongs to this database and was unit immediately before that entry. |
| Propagate | Preserve every model extending the incoming trail. Return closure or establish that no model extends that trail. A conflict above root alone cannot establish UNSAT. |
| Undo or restart | Retain exactly the intended prefix, repair assignments, reasons and cursor, and preserve learned clauses and proof history. |

Compare watched propagation with a full scan. Require agreement on
conflict or on the conflict-free closure, allowing different reasons
and processing orders. Keep temporary watch repairs private.

### Level 3 — Prove that answers remain sound under any strategy

A strategy can request a restart even at level zero. The engine must
reject that request before it changes the session. Validate every raw
request against the current state at runtime. Rattle preconditions impose obligations on verified
callers and do not perform these checks. Keep validated operations private
and consume them before their supporting state can change. Public status
is an observation. Only the checker can authorize a certified answer.

Prove rejection leaves the entire session unchanged and acceptance
preserves its invariants. Return control only when propagation has finished and no conflict remains, or when the session ends. Induction
over finite request sequences then gives the target theorem for every
policy using this interface. Every published SAT model satisfies F and
every published UNSAT result implies F has no model. UNKNOWN makes no
claim. This abstract argument still requires a proof that the concrete
engine implements each transition. A policy can still restart forever or never return control.

## Writing strategies in Rattle

The engine, public interface, built-in policies and user strategies all
use Rattle. The [strategy example](../examples/strategies/src/main.rt)
sketches a generic driver over a session and a policy. Its scripted
session tests scheduling only. The example omits variable lookup and
certificate access, and its separate local walk is outside the first
release. Confirm the proposed signatures with the pinned compiler.

## Ownership and requests

The input layer retains the original clauses and declared variable range
for model checking. A solver session owns a working clause database, watch
lists, an ordered assignment trail, decision-level boundaries, reasons for
implications, a propagation cursor and a proof log. A strategy owns its
schedule and any history it needs. It receives values, never mutable
references into the engine.

Loading handles empty clauses, enqueues units and propagates to closure.
Every subsequent strategy call starts with no pending implications or
unresolved conflict. The proposed requests are semantic contracts. Rattle
signatures can follow the first toolchain tests.

| Request | Required state | Effect |
| --- | --- | --- |
| Inspect | Any initialized session | Return status, level, assigned count, cumulative work and available actions. Allow read-only lookup of a variable's value. |
| Search | Unfinished session, positive decision limit, valid branching settings | Continue from the current trail for at most that many new decisions. An optional first literal must be in range and unassigned. |
| Restart | Unfinished session above level zero | Drop all positive levels, retain root implications, learned clauses and proof history, then propagate to closure. |
| Stop | Unfinished session | Return UNKNOWN and end the session. |

Validate requests before mutation. Reject an invalid request with a reason
and leave the session, counters and proof unchanged. Each accepted search
or restart reports the new status and changes in decisions, propagations,
conflicts and learned clauses. Count one propagation per trail literal
processed, separately from watch visits.

A decision limit controls branching only. Finish conflict analysis,
backtracking, assertion and any further propagation before returning.
A model or root contradiction takes precedence over budget exhaustion.
Otherwise the session stays resumable. A strategy can waste time by
restarting repeatedly. Give the driver a finite request limit for tests
and return UNKNOWN if it runs out before a conclusion.

The first default strategy repeatedly requests bounded search with the
lowest unassigned variable first, negative polarity and no restarts. A
second strategy tries positive polarity and restarts after a slice with
conflicts when above root, doubling the next slice after each restart.
Use deterministic tie breaks and record the initial slice size. Neither
strategy has a private solve path.

## Engine invariants

- Interpret zero as a DIMACS clause terminator. Reject out-of-range
  literals, unterminated clauses and header count mismatches as input
  errors. Preserve empty clauses. Remove duplicate literals and skip
  tautologies in the working copy only.
- Watch two distinct literals in every non-unit working clause. When a
  watch becomes false, keep a satisfied clause, move the watch to a
  non-false replacement, or use the other watch to imply a literal or
  detect conflict. Finish propagation before deciding.
- Every implied literal has a live reason that was unit under its trail
  prefix. Backtracking clears assignments and reasons above the target
  level and restores the propagation cursor. Keep clause identifiers
  stable and retain all learned clauses initially.
- For a non-root conflict, resolve backwards through reasons to the first
  unique implication point (first UIP). The learned clause has one
  current-level literal. Jump to the highest level among the other
  literals, or zero for a unit, then assert the remaining literal.
  A root conflict ends the refutation.

## Evidence for a result

**SAT** requires a total assignment over the declared variables, including
unused ones. Check every original clause independently of watch lists.
The empty conjunction is satisfiable.

**UNSAT** requires a refutation. Start with an additions-only DRAT proof
using reverse unit propagation (RUP). For each learned clause, assuming
all its literals false must yield a contradiction by unit propagation
using previous clauses. End with the empty clause. Check the proof against
the original input with an independent checker in the acceptance suite.
Checking one trace establishes a result for that input. Level 1 also
requires a general proof of the checker's soundness.

**UNKNOWN** makes no satisfiability claim. Malformed input, failed output
and failed validation are errors. Never reinterpret any of these as UNSAT.

## Implementation milestones

The table summarizes milestone dependencies. The [task hierarchy](tasks.md)
breaks them into smaller deliverables and identifies checks that can start
earlier. Follow the [root epic](https://github.com/ozanerdem/sattle/issues/1) for progress.

| Deliverable | Depends on | Acceptance evidence |
| --- | --- | --- |
| A. Read DIMACS and check models | — | Prove model checking over the shared CNF semantics. Parse a clause spanning lines, unused variables, duplicates, a tautology, an empty clause and zero clauses. Reject malformed counts and invalid models. |
| B. Propagate and undo decisions | A | Compare watched propagation with a full clause scan on small formulas. Check conflicts, reasons and restoration after undo. |
| C. Learn and certify | B2 for learning, A4 for the RUP proof | Prove the independent RUP checker sound. Reproduce the worked example and a backjump skipping an unrelated decision. Independently check refutations for contradictory units and all four sign combinations of a two-variable clause together. |
| D. Drive bounded search | A3, C3 | Run both strategies through the same requests. Compare uninterrupted and sliced runs with identical decisions. Verify rejected requests preserve state and a forced stop yields UNKNOWN. |
| E. Expose the solver CLI | D, standalone checker | Run SAT, UNSAT, stopped and malformed fixtures end to end. Check models and proofs outside the solver and document invocation and exit codes in the README. |
| F. Exercise strategy interactions | D, standalone checker | Enumerate all subsets of the eight nonempty, non-tautological clauses over two variables without repeated variables. Compare completed runs to truth tables and replay seeded sequences including invalid requests. |

For F, save the CNF and request trace for any mismatch. Check a stopped
run for safe interruption separately from completed answers. For future
performance comparisons, record end-to-end wall time including strategy
work, input and certificate output under matched limits. Decision counts
explain behavior but cannot establish a speedup.

## Design influences and limits

- Wu, Schidler, Biere and Narodytska, *Tactix: Towards a Programmable
  Strategy Interface for Flexible SAT Solving* (arXiv:2610.24369v1,
  local copy `papers/tactix.pdf`), §§2.1–2.3 and 3.1. Sattle adopts
  checked operations, observable effects and testing across strategies.
  It starts with fewer control points than the
  [Tactix interface](https://github.com/ai-ar-research/Tactix/blob/HEAD/include/tactix.h).
- The neighboring CP Tactix project's C++ adapter and standalone Rust
  design illustrate how to retain state across policy calls. Sattle can
  resume above root because the first version has no structural edits.
- [Kissat's search loop](https://github.com/arminbiere/kissat/blob/master/src/search.c)
  illustrates where propagation, analysis and restart decisions interact.
  Sattle keeps restart scheduling in the strategy.

Defer clause deletion, variable elimination, local search, incremental
queries, foreign interfaces and parallel portfolios. Before adding a
transformation that removes variables, specify how to reconstruct a
model and certify the transformation. Keep all reference code outside
the implementation.
