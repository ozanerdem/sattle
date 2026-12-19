# Sattle solver design

**Initial proposal.** The current executable prints a greeting. The first
solver milestone is a single-threaded Rattle program that accepts one
DIMACS CNF formula and can solve it under two different strategies using
the same conflict-driven clause learning (CDCL) engine.

A strategy author should be able to change when to restart, which variable
to try and which polarity to prefer without touching propagation or proof
generation. The first interface operates on whole stretches of search.
This keeps strategy calls out of the loop that visits clauses.

## Writing strategies in Rattle

The engine, public interface, built-in policies and user strategies all
use Rattle. The [strategy example](../examples/strategies/src/main.rt)
sketches a generic driver over a session and a policy. Its scripted
session tests scheduling only. The example omits variable lookup and
certificate access, and its separate local walk is outside the first
release. Confirm the proposed signatures with the pinned compiler.

## What a strategy sees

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
This checks a particular run. It does not prove the Rattle implementation.

**UNKNOWN** makes no satisfiability claim. Malformed input, failed output
and failed validation are errors. Never reinterpret any of these as UNSAT.

## Implementation milestones

The table summarizes milestone dependencies. The [task hierarchy](tasks.md)
breaks them into smaller deliverables and identifies checks that can start
earlier. Follow the [root epic](https://github.com/ozanerdem/sattle/issues/1) for progress.

| Deliverable | Depends on | Acceptance evidence |
| --- | --- | --- |
| A. Read DIMACS and check models | — | Parse a clause spanning lines, unused variables, duplicates, a tautology, an empty clause and zero clauses. Reject malformed counts and invalid models. |
| B. Propagate and undo decisions | A | Compare watched propagation with a full clause scan on small formulas. Check conflicts, reasons and restoration after undo. |
| C. Learn and certify | B | Reproduce the worked example and a backjump skipping an unrelated decision. Independently check refutations for contradictory units and all four sign combinations of a two-variable clause together. |
| D. Drive bounded search | C | Run both strategies through the same requests. Compare uninterrupted and sliced runs with identical decisions. Verify rejected requests preserve state and a forced stop yields UNKNOWN. |
| E. Expose the solver CLI | D | Run SAT, UNSAT, stopped and malformed fixtures end to end. Check models and proofs outside the solver and document invocation and exit codes in the README. |
| F. Exercise strategy interactions | D | Enumerate all subsets of the eight nonempty, non-tautological clauses over two variables without repeated variables. Compare completed runs to truth tables and replay seeded sequences including invalid requests. |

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
