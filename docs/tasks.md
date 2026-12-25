# Sattle roadmap

Sattle aims to let researchers combine solving techniques and compare
strategies without changing the engine. A strategy can adapt its next
request to the effects of earlier ones. The default strategy must use
the same public interface as a strategy written by a researcher.

## What the first release demonstrates

Strategies call methods directly on a borrowed session. The host sets the
operation limit and reads the result from the session. The first comparison varies branching and restart decisions. On the
[worked example](design.md#why-a-single-decision-can-trigger-several-deductions),
one policy encounters a conflict that the other avoids. Use the request
traces to explain the difference and check each answer independently.

The [first release](https://github.com/ozanerdem/sattle/issues/1) must
solve one DIMACS formula with either strategy using the same single-threaded
Rattle engine. Before the host reports SAT, a separate process must check
a total assignment against the original formula. For UNSAT it must check
a refutation by reverse unit propagation (RUP). A stopped run makes no
claim.

Level 1 requires proofs that both checkers are sound for decoded inputs.
Run the CLI tests and the strategy interaction suite on the same integrated
revision. The [verification plan](design.md#verification-plan) explains
which parts of the system remain trusted.

## Where to start

- Start the Rattle tests (#8) and the independent external proof checker
  (#13) in parallel.
- Once the tests run, develop the parser (#9) and mathematical definitions
  (#23) in parallel. Both certificate checkers use those definitions.
- Test the standalone checker (#25) with hand-written candidates while
  search is under development. The CLI (#19) and exhaustive strategy tests
  (#21) require both search and the checker.

## Which tasks depend on earlier work?

GitHub tracks each section as an epic and each row as a sub-issue.
The second column lists each task’s direct prerequisites. GitHub’s native
dependencies determine readiness. Run the pick-next-task controller for
the current list of available tasks.

## A [#2](https://github.com/ozanerdem/sattle/issues/2) — Read DIMACS and check models

| Task | Blocked by | Acceptance evidence |
| --- | --- | --- |
| A1 [#8](https://github.com/ozanerdem/sattle/issues/8) Establish a Rattle test target | — | In Docker on macOS, use the pinned Rattle compiler to run the starter, the strategy example and a small Bazel test of the starter library. Demonstrate that a false postcondition fails the proof build and a false assertion fails the test. Restore both and record the container configuration, compiler revision and observed results. |
| A2 [#9](https://github.com/ozanerdem/sattle/issues/9) Parse and retain the original formula | A1 | Preserve original bytes including stdin and document decoding assumptions. Read clauses across lines and multiple clauses per line. Preserve declared variables, duplicates, tautologies and empty clauses. Distinguish `p cnf 0 0` from `p cnf 0 1` followed by `0`. Reject invalid headers, counts, overflow, out-of-range literals and missing terminators. |
| A3 [#10](https://github.com/ozanerdem/sattle/issues/10) Check a total model against the original formula | A2, A4 | Prove the total checker accepts exactly satisfying total models of the decoded input. Evaluate every original clause without consulting solver state. Accept a satisfying assignment including unused variables and the empty model for zero variables and clauses. Reject missing, inconsistent, out-of-range or falsifying assignments and every model of an empty clause. |
| A4 [#23](https://github.com/ozanerdem/sattle/issues/23) Define CNF semantics and bounded literals in AnTT | A1 | Prove range and sign conversion, including zero and overflow cases. Define satisfaction, entailment and equivalence over the declared range. Show the empty clause and empty conjunction differ. |

## B [#3](https://github.com/ozanerdem/sattle/issues/3) — Propagate and undo decisions

| Task | Blocked by | Acceptance evidence |
| --- | --- | --- |
| B1 [#11](https://github.com/ozanerdem/sattle/issues/11) Build the working database and reversible trail | A2 | Normalize only the working copy. Test duplicates collapsing to units, tautology removal and stable clause IDs. Record levels, reasons and cursor. Undo two nested decisions one level at a time and verify the surviving prefix, cleared reasons and next propagation position. |
| B2 [#12](https://github.com/ozanerdem/sattle/issues/12) Load and propagate with two watched literals | B1 | Handle empty clauses, repeated and contradictory units and implication chains at load. Exercise satisfied, moved, unit and conflicting watches before and after undo. Compare conflict status and conflict-free closure with a full scan on small CNFs. Check each reason against its trail prefix and count processed literals separately from watch visits. |

## C [#4](https://github.com/ozanerdem/sattle/issues/4) — Learn clauses and prove when a formula is unsatisfiable

| Task | Blocked by | Acceptance evidence |
| --- | --- | --- |
| C1 [#13](https://github.com/ozanerdem/sattle/issues/13) Establish independent refutation checks | — | Pin and document an external checker and invocation against the original DIMACS. Accept a hand-written additions-only RUP trace for the four binary sign combinations on two variables. Reject an unsupported addition and require a final empty clause. Explicitly test RUP if the checker also permits broader DRAT steps. |
| C2 [#14](https://github.com/ozanerdem/sattle/issues/14) Analyze a non-root conflict and assert the first UIP clause | B2, C1 | Resolve through live reasons in reverse trail order. Verify each addition by RUP against preceding clauses. Reproduce the learned unit and root implications in the worked example. Include a non-unit case that jumps over an unrelated level, attaches watches and immediately asserts the remaining literal. Retain learned clauses. |
| C3 [#15](https://github.com/ozanerdem/sattle/issues/15) Close root conflicts with a checked proof | C2 | Log additions in derivation order and terminate with the empty clause. Independently check refutations from an input empty clause, contradictory units and the four binary sign combinations. Exercise a root conflict reached after learning. Treat proof production or validation failure as an error. |
| C4 [#24](https://github.com/ozanerdem/sattle/issues/24) Prove soundness of additions-only RUP checking | A4, C1 | Prove that propagation preserves every model extending the current assignment. Show that each accepted addition follows from earlier clauses and that a final empty clause rules out every model. Compare with C1 on valid, circular, reordered, truncated and RAT-only traces. |

## D [#5](https://github.com/ozanerdem/sattle/issues/5) — Let strategies pause and resume search

| Task | Blocked by | Acceptance evidence |
| --- | --- | --- |
| D1 [#16](https://github.com/ozanerdem/sattle/issues/16) Expose inspection and resumable search | A3, C3 | Expose `status`, `inspect` and `search`. Return read-only values, available actions, status, level, assigned count, cumulative work and per-request deltas. Reject zero limits, invalid settings and assigned or out-of-range first literals before mutation. Finish all conflict and propagation work before yielding. Check total models and let terminal answers win at the limit. Compare sliced and continuous runs with identical decisions. |
| D2 [#17](https://github.com/ozanerdem/sattle/issues/17) Implement restart and stop transitions | D1 | Call `restart` above root, retaining root consequences, learned clauses and proof history. Check closure and deltas. Call `stop` on an unfinished session and expect UNKNOWN. Reject restart at root and mutations after termination, including a second stop. Compare full state, counters and proof before and after rejection. Keep inspection available. |
| D3 [#18](https://github.com/ozanerdem/sattle/issues/18) Implement both strategies as imperative session clients | D2 | Default to the lowest free variable, negative first, without restarts. Test positive first with restart only after a conflicting slice ending above root, doubling the next slice after restart. Record the initial slice, tie breaks and request trace. Test the session limit at zero, between search and restart and on a final successful call. Stop on normal early return and propagate errors separately. |

**Regression shared by C2, D1 and D3.** Use `(-1 2) (-1 -2) (1 3)`.
After one positive decision on variable 1 expect one conflict, one learned
unit `-1`, level zero, and variable 3 true. Variable 2 remains free, so
the session must resume. A negative first decision avoids that conflict.
Complete both runs and check their models. Use a separate above-root
fixture to exercise the restart policy.

## E [#6](https://github.com/ozanerdem/sattle/issues/6) — Expose the solver CLI

| Task | Blocked by | Acceptance evidence |
| --- | --- | --- |
| E1 [#19](https://github.com/ozanerdem/sattle/issues/19) Replace the greeting with a one-formula solver | D3, E3 | Publish an answer only if the checker accepts the evidence for that claim. Select either strategy and expose slice and request limits. Test status, model and proof output and distinct documented exit behavior for SAT, UNSAT, UNKNOWN and errors. Include malformed input, invalid options and failed output. Update README examples and distinguish tested behavior from proposals. |
| E2 [#20](https://github.com/ozanerdem/sattle/issues/20) Verify the executable from outside the engine | E1 | Run both strategies as processes on SAT, UNSAT, stopped and malformed fixtures. Check exit codes and parse output independently. Evaluate models over the original variables and clauses and run C1 on proofs. Reject corrupted artifacts, swapped inputs and checker failures. Confirm stopped and error cases publish no certificate of a conclusion. |
| E3 [#25](https://github.com/ozanerdem/sattle/issues/25) Check certificates in a standalone Rattle process | A3, C4 | Read original DIMACS and complete evidence independently of search. Test both claims, invalid input, trailing data and I/O failure. Record invocation and trusted boundaries. |

## F [#7](https://github.com/ozanerdem/sattle/issues/7) — Test both strategies against truth tables and replay failures

| Task | Blocked by | Acceptance evidence |
| --- | --- | --- |
| F1 [#21](https://github.com/ozanerdem/sattle/issues/21) Exhaust the two-variable formula family | D3, E3 | Generate the four units and four binary clauses without repeated variables or tautologies. Cover all 256 subsets including the empty set. Evaluate all four assignments independently and require both strategies to finish and agree for all 512 runs. Check every model and refutation with the standalone checker. Report UNKNOWN separately as incomplete coverage. |
| F2 [#22](https://github.com/ozanerdem/sattle/issues/22) Replay and reduce mixed request sequences | F1 | Generate bounded seeded sequences including invalid calls, restart, stop and inspection after termination. Check invariants at every boundary and completed answers against the oracle. Treat intentional interruption separately. Demonstrate replay and reduction on an injected mismatch, saving original and reduced CNF and trace, strategy, slice and seed. |

## Preprocessing and inprocessing

These milestones follow the first release. Both use [clause vivification](design.md#preprocessing-and-inprocessing)
to try shorter clauses. The engine justifies each addition. The strategy
chooses when to try it and how much work to spend.

### G [#28](https://github.com/ozanerdem/sattle/issues/28) — Simplify before search

G depends on the first release (#1). Its tasks inherit that prerequisite.

| Task | Blocked by | Acceptance evidence |
| --- | --- | --- |
| G1 [#29](https://github.com/ozanerdem/sattle/issues/29) Justify shorter clauses by RUP | Inherited | Check equivalence by truth tables and replay additions independently. Test failed attempts, duplicates, units, root conflicts and budget exhaustion. |
| G2 [#30](https://github.com/ozanerdem/sattle/issues/30) Expose `preprocess` | G1 | [Session fixtures](tasks/issue-30/EVIDENCE.md) compare the same policy with and without a pass. They check early conclusions, rejected calls and both kinds of certificate against the original input. |

### H [#31](https://github.com/ozanerdem/sattle/issues/31) — Simplify between searches

H depends on G. Its tasks inherit that prerequisite.

| Task | Blocked by | Acceptance evidence |
| --- | --- | --- |
| H1 [#32](https://github.com/ozanerdem/sattle/issues/32) Expose `inprocess` | Inherited | [Session fixtures](tasks/issue-32/EVIDENCE.md) check rejection without mutation, root reasons, watches, cursor, learned clauses and proof continuity after restart and repeated passes. |
| H2 [#33](https://github.com/ozanerdem/sattle/issues/33) Compare schedules | H1 | Replay fixed and conflict-triggered schedules with matched inputs, limits and seeds. Record calls and effects, including a pass that adds nothing. Check models and proofs independently. |

## What remains to prove about search and strategies?

These follow-ups are outside the first solver epic.

- **Level 2** begins with the [normalization equivalence proof](tasks/issue-26/WALKTHROUGH.md)
  in [#26](https://github.com/ozanerdem/sattle/issues/26). The remaining proofs
  cover trail updates, propagation, learning and undo.
- **Level 3** begins with the [abstract session theorem](tasks/issue-27/WALKTHROUGH.md)
  in [#27](https://github.com/ozanerdem/sattle/issues/27). It covers finite
  request traces under explicit transition assumptions. The remaining proof
  must use the Level 2 results to show that the working engine meets those
  assumptions.

## Evidence for each leaf

Follow [repository guidance](../CLAUDE.md). In the issue plan specify exact
commands, fixtures and expected artifacts. Record the revision, commands,
observations and skipped checks in `docs/tasks/issue-N/EVIDENCE.md` and
explain the change in the adjacent `WALKTHROUGH.md`. For each operation
document preconditions, restart behavior, stopping points and how to check
the result. Include an unexpected call order. Update the design if the
contract changes.

For proved targets record theorem statements, the pinned compiler,
proof commands, axioms and remaining trusted code. Separate verified
claims from fixture results and unproved builds.

Use original solver code and tests. Keep reference implementations outside
Sattle. The unproved Bazel target and run-specific certificates give no
formal guarantee about the implementation. Leave performance comparisons,
clause deletion, elimination, local search, incremental queries, foreign
interfaces and parallel portfolios for later work.
