# Sattle’s first solver

**Root epic S [#1](https://github.com/ozanerdem/sattle/issues/1) — Solve one DIMACS formula under either of two strategies.**
Both strategies must drive the same single-threaded Rattle CDCL engine. A
completed run produces a checked total model or an independently checkable
refutation. A stopped run makes no claim. The root requires both the CLI
tests and the strategy interaction suite to pass on the integrated revision.

The [design](design.md) defines the behavior. The letters below match its
milestones. Start with A1 to establish a way to test every engine change.
C1 can proceed independently using hand-written certificates. After A2,
model checking and trail work can proceed separately. After D3, the CLI
and interaction tests can proceed separately.

## Tracker mapping

GitHub tracks each section as an epic and each row as a sub-issue.
The second column lists direct prerequisites by task ID. GitHub’s native
dependencies determine readiness. Run the pick-next-task controller for
the current list of available tasks.

## A [#2](https://github.com/ozanerdem/sattle/issues/2) — Read DIMACS and check models

| Task | Blocked by | Acceptance evidence |
| --- | --- | --- |
| A1 [#8](https://github.com/ozanerdem/sattle/issues/8) Establish a Rattle test target | — | On the pinned x86-64 Linux AVX2 toolchain, run the starter and a small Bazel test using the same Rattle library. Demonstrate that a deliberately failing assertion fails the test, restore it and document the passing commands and bootstrap revision. |
| A2 [#9](https://github.com/ozanerdem/sattle/issues/9) Parse and retain the original formula | A1 | Read clauses across lines and multiple clauses per line. Preserve declared variables, duplicates, tautologies and empty clauses. Distinguish `p cnf 0 0` from `p cnf 0 1` followed by `0`. Reject invalid headers, counts, overflow, out-of-range literals and missing terminators. |
| A3 [#10](https://github.com/ozanerdem/sattle/issues/10) Check a total model against the original formula | A2 | Evaluate every original clause without consulting solver state. Accept a satisfying assignment including unused variables and the empty model for zero variables and clauses. Reject missing, inconsistent, out-of-range or falsifying assignments and every model of an empty clause. |

## B [#3](https://github.com/ozanerdem/sattle/issues/3) — Propagate and undo decisions

| Task | Blocked by | Acceptance evidence |
| --- | --- | --- |
| B1 [#11](https://github.com/ozanerdem/sattle/issues/11) Build the working database and reversible trail | A2 | Normalize only the working copy. Test duplicates collapsing to units, tautology removal and stable clause IDs. Record levels, reasons and cursor. Undo two nested decisions one level at a time and verify the surviving prefix, cleared reasons and next propagation position. |
| B2 [#12](https://github.com/ozanerdem/sattle/issues/12) Load and propagate with two watched literals | B1 | Handle empty clauses, repeated and contradictory units and implication chains at load. Exercise satisfied, moved, unit and conflicting watches before and after undo. Compare conflict status and conflict-free closure with a full scan on small CNFs. Check each reason against its trail prefix and count processed literals separately from watch visits. |

## C [#4](https://github.com/ozanerdem/sattle/issues/4) — Learn and certify

| Task | Blocked by | Acceptance evidence |
| --- | --- | --- |
| C1 [#13](https://github.com/ozanerdem/sattle/issues/13) Establish independent refutation checks | — | Pin and document an external checker and invocation against the original DIMACS. Accept a hand-written additions-only RUP trace for the four binary sign combinations on two variables. Reject an unsupported addition and require a final empty clause. Explicitly test RUP if the checker also permits broader DRAT steps. |
| C2 [#14](https://github.com/ozanerdem/sattle/issues/14) Analyze a non-root conflict and assert the first UIP clause | B2, C1 | Resolve through live reasons in reverse trail order. Verify each addition by RUP against preceding clauses. Reproduce the learned unit and root implications in the worked example. Include a non-unit case that jumps over an unrelated level, attaches watches and immediately asserts the remaining literal. Retain learned clauses. |
| C3 [#15](https://github.com/ozanerdem/sattle/issues/15) Close root conflicts with a checked proof | C2 | Log additions in derivation order and terminate with the empty clause. Independently check refutations from an input empty clause, contradictory units and the four binary sign combinations. Exercise a root conflict reached after learning. Treat proof production or validation failure as an error. |

## D [#5](https://github.com/ozanerdem/sattle/issues/5) — Drive bounded search

| Task | Blocked by | Acceptance evidence |
| --- | --- | --- |
| D1 [#16](https://github.com/ozanerdem/sattle/issues/16) Expose inspection and resumable search | A3, C3 | Return read-only values, available actions, status, level, assigned count, cumulative work and per-request deltas. Reject zero limits, invalid settings and assigned or out-of-range first literals before mutation. Finish all conflict and propagation work before yielding. Check total models and let terminal answers win at the limit. Compare sliced and continuous runs with identical decisions. |
| D2 [#17](https://github.com/ozanerdem/sattle/issues/17) Implement restart and stop transitions | D1 | Restart above root, retaining root consequences, learned clauses and proof history. Check closure and deltas. Stop an unfinished run with UNKNOWN. Reject restart at root and mutations after termination, including a second stop. Compare full state, counters and proof before and after rejection. Keep inspection available. |
| D3 [#18](https://github.com/ozanerdem/sattle/issues/18) Run both deterministic strategies through one driver | D2 | Default to the lowest free variable, negative first, without restarts. Test positive first with restart only after a conflicting slice ending above root, doubling the next slice after restart. Record the initial slice, tie breaks and request trace. Test finite request exhaustion yielding UNKNOWN and a conclusion on the last request. |

**Regression shared by C2, D1 and D3.** Use `(-1 2) (-1 -2) (1 3)`.
After one positive decision on variable 1 expect one conflict, one learned
unit `-1`, level zero, and variable 3 true. Variable 2 remains free, so
the session must resume. A negative first decision avoids that conflict.
Complete both runs and check their models. Use a separate above-root
fixture to exercise the restart policy.

## E [#6](https://github.com/ozanerdem/sattle/issues/6) — Expose the solver CLI

| Task | Blocked by | Acceptance evidence |
| --- | --- | --- |
| E1 [#19](https://github.com/ozanerdem/sattle/issues/19) Replace the greeting with a one-formula solver | D3 | Select either strategy and expose slice and request limits. Test status, model and proof output and distinct documented exit behavior for SAT, UNSAT, UNKNOWN and errors. Include malformed input, invalid options and failed output. Update README examples and distinguish tested behavior from proposals. |
| E2 [#20](https://github.com/ozanerdem/sattle/issues/20) Verify the executable from outside the engine | E1 | Run both strategies as processes on SAT, UNSAT, stopped and malformed fixtures. Check exit codes and parse output independently. Evaluate models over the original variables and clauses and run C1 on proofs. Reject corrupted artifacts. Confirm stopped and error cases publish no certificate of a conclusion. |

## F [#7](https://github.com/ozanerdem/sattle/issues/7) — Exercise strategy interactions

| Task | Blocked by | Acceptance evidence |
| --- | --- | --- |
| F1 [#21](https://github.com/ozanerdem/sattle/issues/21) Exhaust the two-variable formula family | D3 | Generate the four units and four binary clauses without repeated variables or tautologies. Cover all 256 subsets including the empty set. Evaluate all four assignments independently and require both strategies to finish and agree for all 512 runs. Check every model and refutation. Report UNKNOWN separately as incomplete coverage. |
| F2 [#22](https://github.com/ozanerdem/sattle/issues/22) Replay and reduce mixed request sequences | F1 | Generate bounded seeded sequences including invalid calls, restart, stop and inspection after termination. Check invariants at every boundary and completed answers against the oracle. Treat intentional interruption separately. Demonstrate replay and reduction on an injected mismatch, saving original and reduced CNF and trace, strategy, slice and seed. |

## Evidence for each leaf

Follow [repository guidance](../CLAUDE.md). In the issue plan specify exact
commands, fixtures and expected artifacts. Record the revision, commands,
observations and skipped checks in `docs/tasks/issue-N/EVIDENCE.md` and
explain the change in the adjacent `WALKTHROUGH.md`. For each operation
document preconditions, restart behavior, stopping points and how to check
the result. Include an unexpected call order. Update the design if the
contract changes.

Use original solver code and tests. Keep reference implementations outside
Sattle. The unproved Bazel target and run-specific certificates give no
formal guarantee about the implementation. Leave performance comparisons,
clause deletion, elimination, local search, incremental queries, foreign
interfaces and parallel portfolios for later work.
