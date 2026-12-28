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
inputs under matched limits. Milestones G and H below propose this experiment.

Before exposing a new technique, specify when it can run, what changes
it makes, what the strategy can observe, where it can stop and what
survives a restart. Explain how to check its deductions and recover a
model or refutation for the original input. A new scheduling rule for
existing techniques should require changes only to the strategy.

## What the first milestone tests

The solver accepts one DIMACS CNF formula and runs either of two
strategies on a single-threaded conflict-driven clause learning (CDCL)
engine. They vary branching and restart decisions. A strategy can request
a bounded stretch of search, inspect the result and decide whether to
continue, restart or stop. This keeps strategy calls out of the loop
that visits clauses.

## Why a single decision can trigger several deductions

Consider the three clauses (¬x ∨ y), (¬x ∨ ¬y) and (x ∨ z). No unit
clause forces an initial choice. Ask the engine to search for one decision
with x preferred true.

1. Setting x true forces opposite values for y. Resolving the first two
   clauses on y gives the learned unit ¬x.
2. The engine backtracks to level zero, asserts ¬x and propagates z.
   The decision budget has run out, but these consequences belong to the
   same request.
3. The request returns work for one decision, two fully processed trail
   entries, one conflict and one learned unit. The session is still
   searching at level zero with x false, z true and y free. The next
   request can choose either value for y and finish with a total model
   checked against the original formula.

A second strategy can try x false first and avoid that conflict. Keep this
example as a regression for both the decision boundary and the difference
between strategies. The initial engine requires a total assignment before
reporting SAT.

## Verification plan

In the example, a checker can verify a model with x false and z true
without replaying the conflict. It still needs a value for y because
Sattle requires a total assignment. A separate process checks the
answer against the original input before the host publishes it.
The three levels describe the planned solver guarantees. The solver
executable and the smoke test harness skip proofs. Building
`//toolchain/smoke:smoke` checks a separate library
whose total function returns its Boolean input. The
[toolchain walkthrough](tasks/issue-8/WALKTHROUGH.md) shows how to
exercise that proof and the runtime assertions independently.

### Level 1 — Check each answer against the original formula

The [shared AnTT semantics](../cnf/specs/Lib.antt) define a formula F as a
declared count n and a list of clauses. A literal pairs a variable in
1 through n with a sign. An assignment gives one Boolean to each declared
variable, including any that never occur. A clause holds if any literal
holds. A formula holds if every clause holds. An empty clause is false
under every assignment, and a formula with zero clauses is true under
every assignment. F entails a clause when every model of F satisfies it.
Two formulas over the same declared range are equivalent when they have
the same models.

The [DIMACS decoder](../dimacs/src/lib.rt) reads one `p cnf n m` header.
The counts `n` and `m` are decimal integers from zero through
`2^63 − 1`. The decoder skips blank lines and comment lines whose first
non-whitespace byte is `c`. Lines end at LF. Fields are separated by
spaces, tabs, form feeds, carriage returns or line feeds. After the
header, decimal literals may have a leading minus sign. An unsigned zero
ends a clause. The decoder checks the
number of terminated clauses against `m` and checks each nonzero
literal's magnitude against `n`. Every accepted literal becomes a
positive variable index and a sign. The result retains all clauses and
literals in input order alongside the original bytes.

The [CNF library’s literal converter](../cnf/src/lib.rt) takes a decoded
`i64` and a declared count in 0 through `i64::MAX`. Its contract
requires a successful result exactly when the mathematical magnitude is
in 1 through n, with the original sign as the polarity. The function
computes the magnitude as an unsigned integer, so even `i64::MIN` can
be rejected by the range check. A ghost field proves that the returned
index is positive without taking space at runtime.

The following contracts apply to decoded inputs.

| Candidate | Required theorem |
| --- | --- |
| SAT with M | The [model checker](tasks/issue-10/WALKTHROUGH.md) accepts exactly the candidates that represent total assignments satisfying F. |
| UNSAT with a reverse unit propagation (RUP) trace P | If the RUP checker accepts P against F, no model satisfies F. |

A model candidate is a list of signed variable indices. The sign gives
the Boolean value, and every declared variable must occur with exactly
one sign. Order and repetitions of the same sign are allowed. Zero,
out-of-range indices and opposite signs for one variable invalidate
the candidate. After validating the candidate, the library evaluates
every original clause. It can run immediately after decoding, borrows
its inputs and keeps no state across calls or solver restarts. The
[proof and test evidence](tasks/issue-10/EVIDENCE.md) covers the library.
The parser and the adapter from its retained clause data are outside the
theorem.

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

The [Rattle RUP library](../rup/src/lib.rt) scans the input and earlier
additions without solver watches or trail state. Its proof shows that a
forced assignment preserves every model that extends the current
assignment. Each continuation assigns a previously free variable, and
each replay step consumes one entry in the finite proof. Replay requires
an explicit empty clause at the end. If it accepts, the decoded formula
has no model. The totality proof assumes sufficient native stack space.
The library reports a failed allocation for partial assignments.
The [verification evidence](tasks/issue-24/EVIDENCE.md) records the
proof boundary and comparison with the external checker.

The same scan checks one proposed clause against the decoded working
database before insertion. Acceptance entails that every model of the
preceding clauses satisfies the candidate. This check uses fresh
assumptions and keeps no state across calls. The working solver supplies
the normalized input clauses and any already accepted additions.

The [standalone checker](tasks/issue-25/WALKTHROUGH.md) reads the original
DIMACS stream and a complete candidate separately from search. The claim
at the start of the candidate selects the model or refutation checker.
The process exits successfully only after checking all evidence against
the original decoded clauses. It rejects missing or malformed evidence
and extra data after the final record. File and stream failures have
their own error exit.

The solver keeps the exact input bytes given to search and stages them
with the complete candidate. The launcher checks that the claim matches
the worker’s exit status and waits for checker acceptance before writing
the candidate to stdout. A stopped run needs no certificate. Missing
evidence, checker rejection or abnormal exit gives an error. A checker
deadline is planned. The library proofs cover decoded values. The result for an input stream relies on
decoding, conversion, serialization, I/O, process supervision, the Rattle
toolchain, and the execution environment.

### Level 2 — Prove that deductions preserve solutions consistent with the trail

The [normalization proof](tasks/issue-26/WALKTHROUGH.md) establishes the
initial invariant for accepted results. The constructor proposes a working
database and supplies positions that justify each change. The proved check
consumes each input clause and its justification in order. It requires
each retained clause to contain the same literals and each skipped clause
to contain both signs of a variable. It also requires the same declared
variable count and consumes the entire output. The constructor stores the
same output it passed to the check. Every total assignment over that
range then satisfies both formulas or falsifies both.

Prove the remaining obligations using contracts over old and new state.

| Operation | Required invariant or transition |
| --- | --- |
| Normalize | The working database and F have exactly the same models over the declared range. |
| Learn | Add a clause entailed by the working database, preserving all its models. Prove resolution soundness separately from the first-UIP and jump properties. |
| Enqueue | A decision restricts models to those that agree with the decision. An implication preserves every model extending the preceding trail. Each variable occurs at most once, and the reason for an implication belongs to the database and was unit before that entry. |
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

The [abstract session theorem](tasks/issue-27/WALKTHROUGH.md) uses
induction over finite request sequences. It starts with the model
equivalence established by normalization and requires each addition
to follow from the preceding database. Rejection preserves the
entire state. A live return requires propagation closure, no pending
conflict, and an unassigned declared variable. The host budget can
change only an unfinished result to UNKNOWN. A SAT result exposes a
total model of the original decoded formula. A UNSAT result requires a checked refutation of the
same formula. UNKNOWN and failure make no claim about satisfiability.

A policy can choose each request from earlier observations. It can
also restart indefinitely or keep computing between calls. The
[proof boundary](tasks/issue-27/EVIDENCE.md) lists the obligations
that remain for the concrete engine and host.
The [inprocessing tests](tasks/issue-32/EVIDENCE.md) exercise the
concrete phase guards, restart and retained proof history. The abstract
theorem continues to require the concrete engine's transition invariants.

## Writing strategies in Rattle

A strategy is a Rattle function that borrows a mutable session. It owns
the loop and calls methods directly. A branching policy supplies arguments
to `search`. A restart policy decides when to call `restart`. A strategy
can combine both policies with other operations. Trace method arguments,
observations, returned work and errors so another run can replay the calls.

The [seeded session tests](tasks/issue-22/WALKTHROUGH.md) record calls and
responses through bounded searches, restarts, and intentional stops. A fresh
session runs the recorded calls in order. The test compares each response
and session view with the recording. When deciding whether to restart,
the test strategy uses the conflicts returned by the current search call.
The cumulative conflict count also includes conflicts from earlier calls.

The host loads the input with an optional request limit. It drives the
default policy with `run_default` or passes a policy to `run_strategy`.
The driver lends the [working policies](../working/src/strategy.rt)
a `StrategyAccess` handle with the `StrategySession` operations. The
host retains ownership of the loaded formula and request limit.
Policies return success or an error. On a normal return, the driver
stops an unfinished session with UNKNOWN and
reads the status from the session. The host can read the checked model
or replayed refutation from the session. A policy error returns to the
caller without taking the normal stop path.

## Session methods and ownership

The input layer retains the original clauses and declared variable range
for model checking. A solver session owns a working clause database, watch
lists, an ordered assignment trail, decision-level boundaries, reasons for
implications, a propagation cursor and a proof log. A strategy owns its
schedule and any history it needs. It receives values, never mutable
references into the engine.

The [working database and trail](tasks/issue-11/WALKTHROUGH.md) are
implemented as internal components. The database keeps the declared variable
range and assigns clause IDs in the order it retains clauses. The trail uses
those IDs to record reasons and can undo one decision level at a time.

The internal [propagator](tasks/issue-12/WALKTHROUGH.md) owns the trail and
watch lists for a fixed working database. Loading handles empty clauses
and enqueues units before draining the trail. A decision requires closure
without conflict. Propagation after a decision either drains the trail or
reports the ID of a clause whose literals are all false. Undo drops the
latest decision level and any conflict it produced. The [working session](../working/src/session.rt)
uses this engine for inspection and bounded search. Load resolves root
propagation and checks any model or refutation it reaches.

| Method | Required state | Effect |
| --- | --- | --- |
| `Session::load_with_limit(original, request_limit)` | Decoded original formula | Settle root propagation, check any conclusion and set the host request limit. Use `None` for unlimited requests. At zero, an unfinished load ends with UNKNOWN. |
| `status()`, `inspect()` | Any initialized session | Return status, level, assigned count, cumulative work and whether search is available. |
| `value(variable)` | Any initialized session | Look up a variable from the original range. `Some(None)` means it is free and `None` means the index is outside that range. |
| `preprocess(attempts)` | Searching session at root before any accepted search or preprocessing request, with a positive budget | Check up to that many shorter clauses, settle root implications and any conclusion, and return attempt and addition counts. |
| `inprocess(attempts)` | Searching session after an accepted search, at conflict-free root propagation closure, with a positive budget | Run the same bounded pass, settle root implications and any conclusion, and return counts for this call. |
| `search(decisions, polarity, first)` | Searching session and positive decision limit | Continue from the current trail for at most that many new decisions. An optional signed first literal must be in range and unassigned. Each other decision uses the lowest free variable and the requested polarity. |
| `restart()` | Searching session above level zero | Drop all positive levels. Keep root implications, their reasons and learned clauses in derivation order. Settle propagation and return the work for this request. |
| `stop()` | Searching session at any level | Set `Status::Unknown` with zero additional work. Keep the engine state available for inspection. |
| `model()`, `refutation()` | Any initialized session | Borrow a checked model for SAT or a replayed refutation for UNSAT. Each accessor returns `None` when that candidate is unavailable. |

At level zero, `restart()` returns `RestartAtRoot` while the session
is searching. Preprocessing returns `ZeroPreprocessBudget` for a zero
budget in an eligible session, and `PreprocessUnavailable` after a pass
or accepted search. Inprocessing returns `InprocessUnavailable` before
the first accepted search. After search, a zero budget returns
`ZeroInprocessBudget`. With a positive budget, an unsafe engine state
returns `Vivification(AboveRoot)`, `Vivification(UnresolvedConflict)` or
`Vivification(PendingPropagation)` as appropriate.
After SAT, UNSAT, UNKNOWN or failure, search, restart, preprocessing,
inprocessing and stop return `NotSearching`. Rejected requests leave
the trail, watches, learned clauses, candidate and counters intact. Inspection remains
available after every outcome. The [abstract rules](../session_contract/proofs/Session.antt)
require the same state at return for a rejected request.

Each successful search or restart returns its own counts of decisions,
conflicts, learned clauses and fully processed trail entries. The session
adds these counts to its cumulative totals, along with propagation and
conflict counts from load and both simplification requests. Each pass
reports its clause additions separately from the clauses learned during
search. The counters saturate at the maximum `u64` value.

A decision limit controls branching only. Finish conflict analysis,
backtracking, assertion and any further propagation before returning.
A total model checked against the original formula or a root refutation
that passes replay takes precedence over budget exhaustion. These are
internal candidates for the host to certify. If the engine or a check
fails during search, restart or a simplification pass, the call returns
an error and the session reports `Failed` with search disabled. A session that reaches the decision limit at
propagation closure while still searching can resume from its current trail
and learned clauses.

Restart reuses the learned clause database and its watch lists. It
removes the assignments above level zero and repairs the propagation
cursor through the existing undo operation. A later search can choose a
variable released by the restart. See the
[restart and stop walkthrough](tasks/issue-17/WALKTHROUGH.md) for the
tested request sequences and replayed refutation.

The session counts each accepted search, restart or simplification pass
against the host request limit. Reads, rejected requests and stopping consume no requests.
The session settles each accepted request before applying the limit, so
SAT, UNSAT and engine failure take precedence over UNKNOWN. A restart
consumes a request even when it returns zero work. The remaining limit
survives a restart. A limit bounds accepted engine requests. A policy can
still loop between calls.

Both policies reject a zero initial decision slice and let the same
search operation choose the lowest free variable. The default requests
fixed slices with negative polarity and never restarts. The positive
policy inspects the session after each search. It restarts only if the
slice reported a conflict and search remains available above level zero.
After a successful restart it doubles the next slice up to `u64::MAX`.
The [policy fixtures](tasks/issue-18/EVIDENCE.md) record initial slices,
request traces and model checks.

## Preprocessing and inprocessing

The working engine implements [bounded clause vivification at root](tasks/issue-29/WALKTHROUGH.md).
It visits the clauses present when the pass begins and tries removing
each literal in turn. It tests each candidate by reverse
unit propagation (RUP) against the clauses already in the database. For
example, removing y from (¬x ∨ y) in the worked formula gives ¬x. The
earlier RUP argument justifies adding ¬x before the first decision.

The session exposes `preprocess(attempts)` to strategies through
`PreprocessingSession`. An accepted pass or search closes the
preprocessing window for the lifetime of the session. A strategy
checks the status after the pass before choosing whether to search.

The session exposes `inprocess(attempts)` through `SimplifyingSession`,
which also supplies preprocessing. After the first accepted search,
the strategy can request repeated passes at level zero with propagation
complete. Above root, the strategy explicitly restarts and checks its
status before calling it. A backjump to level zero during search also
permits a pass. An unproductive pass leaves search available if the
host request limit allows it.

Two library strategies demonstrate scheduling through these same methods.
`fixed_inprocessing` requests a pass after every two search slices, and
`conflict_inprocessing` requests a pass after each slice with a conflict.
Both use positive decisions and accept the same slice size and attempt
budget. They restart only when a scheduled pass requires it, check status
after the restart, and continue scheduling after a pass adds nothing.
The policies reject zero budgets before making a request. With a finite
host limit, a sequence of unsuccessful passes can end in UNKNOWN. The
fixed policy can revisit the same decisions indefinitely without a host
limit if restarts discard progress and its passes add nothing. The
[paired fixtures](tasks/issue-33/EVIDENCE.md) compare calls, work counts
and conclusions with matched settings and independent certificate checks.
The [increasing-interval exploration](tasks/issue-58/EVIDENCE.md) doubles
the search interval after a pass adds nothing, up to 64 slices, and
resets it after a productive pass. In the no-addition and extended SAT
fixtures, the test-only policy reaches SAT within limits that exhaust
the fixed policy. Both policies retain productive passes on the extended
SAT and UNSAT fixtures. The search-only baseline concludes on all eight
configurations. The [larger development panel](tasks/issue-60/EVIDENCE.md)
demonstrates productive passes after interval increases, including at
64 slices. Increasing intervals and search only reach a verified
conclusion on seven of eight larger formulas. Search only uses fewer
host requests on all seven. On a formula declaring 65 variables with
the single clause `1 2`, increasing intervals twice restart after
64 search slices and exhaust 256 host requests. The analogous
64-variable control reaches SAT on its last 64-slice interval. The
policy remains experimental, and runtime evaluation remains premature.
A [follow-up exploration](tasks/issue-62/EVIDENCE.md) suspends further
scheduled restarts and passes after an unproductive capped pass until
search learns a clause. It reaches SAT on the 65-variable control and
preserves productive passes on php-6-5. On php-7-6, learning reactivates
the policy 62 times, but none of its 68 passes adds a clause. All three
policies exhaust the request limit on that formula. The candidate
remains a test-only policy. A [minimum-interval exploration](tasks/issue-64/EVIDENCE.md)
requires both learning and a minimum of 16 or 64 search slices after an
unproductive capped pass. Both candidates preserve the cap-65 SAT
result and productive passes on php-6-5. On php-7-6, requiring 16 slices
reduces reactivations from 62 to 13 and yields one productive pass.
Requiring 64 slices reduces reactivations to three and yields two
productive passes, matching the increasing policy's work counts.
All five policies exhaust the request limit on php-7-6. A
[delayed-learning exploration](tasks/issue-66/EVIDENCE.md) shifts php-6-5's
variables by 65, leaving the first 65 unused. During suspension, the
64-slice candidate first learns on slice 69. Increasing intervals restart
before encountering a conflict. All three compared policies exhaust the
512-request limit. On php-7-6 with a 2,048-request limit, both scheduled
policies obtain verified refutations in 725 requests with seven productive
passes. Search only obtains a verified refutation in 583 requests. A
[single-pass exploration](tasks/issue-68/EVIDENCE.md) restores the same
335-request prefix on php-7-6 and either executes or omits the first
productive pass. Both arms obtain verified refutations after 291
further search calls, with identical suffix request records. Executing
the pass costs one additional host request and eight simplification
attempts. A [final-pass exploration](tasks/issue-70/EVIDENCE.md)
replays through request 724 of the same schedule. The selected pass
derives UNSAT with six simplification attempts, four additions, 15
propagations and one conflict. Omitting the pass yields a refutation
after one search decision, 30 propagations and two conflicts. Both
alternatives conclude in 725 requests. The candidates remain test-only
policies.

The engine pass requires decision level zero, propagation closure, no
conflict, and a positive budget. It skips candidates whose literals already
form a clause in the database and counts each remaining RUP check. Each
accepted clause enters the proof order before the engine uses it. The engine
chooses watches using the current assignment, installs any implication or
conflict, and propagates before the next check. It returns attempts,
additions, and propagation work, stopping at a conflict or between attempts.
If a later check exhausts its workspace, earlier additions and their
propagation survive. The session counts that propagation and reports
`Failed`, with inspection still available. The
[abstract rules](tasks/issue-27/WALKTHROUGH.md#what-a-legal-request-can-change)
capture the phase and request budget for both passes.

Keep earlier clauses, stable identifiers, root reasons, learned clauses
and proof order. The shorter clause makes the longer one redundant.
Keeping both preserves the original models and avoids invalidating live
reasons. The [inprocessing fixtures](tasks/issue-32/EVIDENCE.md) check
watch consistency and the propagation cursor before resuming search.
They check models and replay refutations against the original input,
including a trace containing clauses from both conflict analysis and
inprocessing. Variable elimination and clause deletion remain separate
future work.

## Engine invariants

- The DIMACS decoder interprets zero as a clause terminator, preserves
  empty clauses and rejects out-of-range literals, unterminated clauses
  and header count mismatches. The working copy keeps the first occurrence
  of each literal, skips tautologies and preserves empty clauses. The
  constructor passes the complete proposal and the original database to
  the proved normalization check before accepting the output.
- Each working clause of length two or more has two distinct watched
  positions. For each pending assignment, visit the list for the literal
  it falsifies. Keep the watch if the other watched literal is true, or
  move it to an unwatched literal that is true or unassigned. If neither
  case applies, the other watch gives an implication when unassigned or
  a conflict when false. Count each fully processed trail entry and each
  watch inspected. A conflict leaves the current trail entry pending and
  keeps the watches that still belong to its list.
- An implication records a live reason. The caller must establish that
  the clause was unit under the preceding trail. Undoing one decision
  level clears its assignments and reasons. If the propagation cursor was
  beyond the retained prefix, undo moves it to the end of that prefix.
  Watch positions survive undo. The preceding level had reached closure
  before the decision, and undo only changes literals from assigned to
  unassigned. The working database keeps clause IDs stable and retains
  learned clauses and their watches across undo.

### Learn from a conflict above root

Call `Propagator::learn_from_conflict` after propagation reports a conflict
above root. Start from the falsified clause and resolve with the reason
for the latest current-level assignment in the clause. Stop as soon as
one current-level literal remains. It negates the trail assignment at
the first unique implication point (first UIP). Check the clause by RUP
against the preceding database.
A missing conflict, root conflict, rejected candidate or reported
checker error leaves the working state intact.

Undo to the highest level among the other literals, or to zero for a
unit. The current-level literal becomes free and all the other literals
are still false. Append the learned clause without changing existing
clause IDs. For a non-unit clause, watch the free literal and one literal
at the jump level. If the solver later undoes that level, both initial
watched literals become free. Assign the free literal with the learned
clause as its reason and return the clause ID. The caller then drains
pending propagation, which can report a new conflict.

The [working-engine tests](tasks/issue-14/EVIDENCE.md) check entailment,
the jump and the assertion separately. The general resolution proof
and the mutable invariants belong to Level 2.

### Produce a refutation from a root conflict

Call `Propagator::refute_root_conflict` with the original formula used to
load the engine after propagation reports a conflict at decision level
zero. The initial clause count marks the start of the learned clauses
in the working database. Undo and backjump retain the learned clauses in
derivation order. Copy that suffix into a trace and append one empty clause.
The empty clause belongs to the trace. Clause IDs, watches, and the trail
retain their values.

Before returning the trace, replay each addition by reverse unit
propagation against the original decoded clauses and the additions
already accepted. A missing conflict, conflict above level zero, rejected
replay, or workspace allocation failure returns an error. The operation
leaves the engine intact and can be called again with the original
formula. The [root-conflict fixtures](tasks/issue-15/EVIDENCE.md) check
refutations from loading and from propagation after learning.

## Evidence for a result

**SAT** requires a total assignment over the declared variables, including
unused ones. Check every original clause independently of watch lists.
The empty conjunction is satisfiable.

**UNSAT** requires a refutation. Start with an additions-only DRAT proof
using reverse unit propagation (RUP). For each learned clause, assuming
all its literals false must yield a contradiction by unit propagation
using previous clauses. The
[external acceptance suite](tasks/issue-13/WALKTHROUGH.md) requires
`0` on its own line for the final empty clause and checks each fixture
against its original DIMACS input with pinned DRAT-trim in forward,
RUP-only mode. The suite includes a trace that passes the broader DRAT
check and fails RUP. Checking one trace establishes a result for that
input. The [Rattle soundness proof](tasks/issue-24/WALKTHROUGH.md)
covers decoded formulas and traces. The root-conflict integration test
passes the engine's trace and original input to the standalone checker.
The [solver CLI tests](tasks/issue-19/EVIDENCE.md) also recheck published
certificates and exercise failures before publication.

**UNKNOWN** makes no satisfiability claim. Malformed input, failed output
and failed validation are errors. Never reinterpret any of these as UNSAT.

## Implementation milestones

A through F cover the first release. G and H follow it. The [task hierarchy](tasks.md)
breaks them into smaller deliverables and identifies checks that can start
earlier. Follow the [root epic](https://github.com/ozanerdem/sattle/issues/1) for progress.

| Deliverable | Depends on | Acceptance evidence |
| --- | --- | --- |
| A. Read DIMACS and check models | — | The [parser tests](tasks/issue-9/EVIDENCE.md) cover retained clauses and malformed input. The [CNF evidence](tasks/issue-23/EVIDENCE.md) covers shared semantics and bounded literal conversion. The [model evidence](tasks/issue-10/EVIDENCE.md) covers the model checker theorem, truth-table agreement and rejection of invalid candidates. |
| B. Propagate and undo decisions | A | The [B1 tests](tasks/issue-11/EVIDENCE.md) check normalization and exact trail restoration after undo. The [B2 tests](tasks/issue-12/EVIDENCE.md) compare watched propagation with a full clause scan and check model preservation, conflicts, and reasons. |
| C. Learn and certify | B2 for learning, A4 for the RUP proof | The [checker proof](tasks/issue-24/EVIDENCE.md) establishes soundness for decoded RUP refutations. The [learning tests](tasks/issue-14/EVIDENCE.md) cover the worked example and a jump over an unrelated decision. The [root-conflict tests](tasks/issue-15/EVIDENCE.md) replay emitted traces for an input empty clause, contradictory units, and all four binary sign combinations. |
| D. Drive bounded search | A3, C3 | The [strategy tests](tasks/issue-18/EVIDENCE.md) run both policies through the same session methods and cover restart, request exhaustion and the last allowed request. The [bounded search tests](tasks/issue-16/EVIDENCE.md) compare uninterrupted and sliced runs with identical decisions. |
| E. Expose the solver CLI | D, standalone checker | The [executable tests](tasks/issue-20/EVIDENCE.md) exercise SAT, UNSAT, UNKNOWN and errors with both strategies. They evaluate models against the original clauses, replay refutations with DRAT-trim and check that checker failures leave stdout empty. The [README](../README.md#build-and-run-sattle) gives the invocation and exit codes. |
| F. Exercise strategy interactions | D, standalone checker | The [two-variable matrix](tasks/issue-21/EVIDENCE.md) compares both strategies with truth tables on all 256 subsets of the eight unit and binary clauses and checks every certificate. The [seeded replay tests](tasks/issue-22/EVIDENCE.md) exercise invalid requests and terminal inspection, and preserve an injected mismatch while removing clauses and calls. |
| G. Simplify before search | First release | [Engine fixtures](tasks/issue-29/EVIDENCE.md) replay each addition and compare the original and augmented formulas by truth table. The [session fixtures](tasks/issue-30/EVIDENCE.md) compare runs of one policy with and without preprocessing and validate their conclusions against the original inputs. |
| H. Simplify between searches | G | The [inprocessing fixtures](tasks/issue-32/EVIDENCE.md) check repeated passes, rejected calls, restart safety and proof continuity. The [paired schedule fixtures](tasks/issue-33/EVIDENCE.md) exercise fixed and conflict-triggered passes through the same session methods and check the certificates. |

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
