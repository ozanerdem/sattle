# Run Sattle on one DIMACS formula

Build `//:sattle` with the [pinned Rattle compiler](../../../README.md#build-and-run-sattle).
The executable reads one formula and writes the result to stdout. The
[README example](../../../README.md#how-the-first-decision-can-cause-a-conflict)
shows how to choose a strategy, use stdin and read the model. Exit 10
signals SAT, exit 20 signals UNSAT, and exit 0 signals UNKNOWN. Exit 1
signals an error. Use the exit code to check that the output is complete.

## How a session result reaches stdout

1. The [launcher](../../../src/sattle.sh) makes a private directory for
   one invocation. It starts the [Rattle worker](../../../src/main.rt)
   with that directory and the CLI arguments. The worker parses the
   options and reads the formula once. It keeps the original bytes,
   including comments and spacing, for the checker.
2. The worker loads a session and calls either `negative_first` or
   `positive_restart` through the [strategy driver](../../../working/src/strategy.rt).
   It passes the request limit at load time and the initial decision
   slice to the policy. The session owns the outcome and evidence.
   A restart keeps the same formula and learned clauses in that session.
3. For SAT or UNSAT, the worker writes the original bytes and the
   complete candidate to the private directory before signaling its
   outcome. For UNKNOWN, it returns without writing a candidate. Any
   error in parsing, search or staging ends the invocation.
4. The launcher checks that both files exist and the candidate's claim
   agrees with the worker's exit code. It then waits for the
   [standalone checker](../issue-25/WALKTHROUGH.md) to accept the
   candidate against those input bytes. Rejection or a failed process
   ends the invocation with an error, before publication.
5. After acceptance, the launcher copies the checked candidate to
   stdout. For UNKNOWN it writes only the status line. It reports a
   failed output write as an error. A write to a stream can fail after
   some bytes reach the reader. The launcher removes the staging
   directory when it exits.

You can save SAT or UNSAT output and run the checker again against the
same formula using the [checker invocation](../../../README.md#check-a-certificate).
The checker's library proofs apply to decoded formulas and evidence.
See the [verification record](EVIDENCE.md) for end-to-end fixtures and
the limits of those checks.
