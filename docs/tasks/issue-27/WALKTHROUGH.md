# Why checked answers hold for any strategy

A strategy can choose its next request from earlier observations. The
positive-first policy does this when it restarts after a search slice
that reports a conflict. The negative-first policy requests fixed
slices and keeps searching. The proof applies to both and to any
policy whose requests take the same legal transitions.

## What the theorem says

Fix an original decoded CNF formula `F`, including its declared
variable range. For every finite trace starting at a legal load:

- If the session reports SAT with assignment `m`, then `m` assigns
  every declared variable and satisfies `F`.
- If the session reports UNSAT with a trace, then no total assignment
  satisfies `F`.
- UNKNOWN and failure carry no answer about `F`.

The [proof target](../../../session_contract/BUILD.bazel) checks
[`completed_answer`](../../../session_contract/proofs/Soundness.antt).
Its inputs are a witness for the load and a witness for every legal
transition in the trace. The model permits any next request at every
prefix, including one chosen using replies and observations from
earlier requests. The proof quantifies over those choices directly.

## What a legal request can change

The [session contract](../../../session_contract/proofs/Session.antt)
keeps the original formula fixed. The working database consists of the
normalized clauses followed by the clauses added so far. The engine
state also records the trail and reasons, the propagation cursor and
pending work, and any conflict. The session records the phase, host
request budget, work counters, and outcome.

| Request | State at return |
| --- | --- |
| Load | Establish the normalized database and settle root propagation. Check any result reached during load. Apply a zero host budget only if the formula remains undecided. |
| Status, inspection, value, model, or refutation | Observe the current state without changing it. Terminal model and refutation accessors expose the matching evidence. |
| Invalid request | Return the same entire state. Examples are restart at root, a zero-length search slice, a malformed or already assigned first literal, and a mutating request after the session ends. |
| Search | Enter the phase after search has begun. Use one host request and settle any implications and conflicts before returning a live session or a checked answer. |
| Restart | Use one host request and drop the positive decision levels. Keep the phase, root assignments and their reasons, and prior proof entries in order. Root propagation can extend the retained trail. |
| Stop | End an unfinished session with UNKNOWN. Keep the state available for inspection without spending another host request. |
| Accepted request with engine failure | Disable further search and expose no model or refutation. The contract requires that the engine state exposed after failure still satisfy its invariants. |

The host budget counts accepted search, restart, and preprocessing
requests. The proposed inprocessing rule also spends one request per
accepted pass. The decision limit for a search slice is separate. The engine first settles
the operation as unfinished, SAT, UNSAT, or failed. An unfinished result
requires propagation closure, no pending conflict, and an unassigned
declared variable. The host budget can turn only that result into
UNKNOWN. The other results survive even on the final allowed request.

The [preprocessing request](../issue-30/WALKTHROUGH.md) is available
once, before search. The proposed inprocessing request is available after search has begun,
including after a restart. Both require a live session at level zero
with propagation finished and a positive attempt budget. These
requests also have a separate limit on clause checks. A shorter clause must come
from an existing clause by removing literals. The contract requires
a reverse unit propagation (RUP) justification against the clauses
available before the addition. The source clause and its identifier
survive so existing reasons remain usable. The shorter clause enters
the proof history before it can justify another addition.

## How the induction works

1. **Load.** The [normalization theorem](../issue-26/WALKTHROUGH.md)
   supplies the initial model equivalence. The proof history is empty.
   The load must also establish the engine invariant and justify any
   terminal answer it returns.
2. **Extend the trace.** Reads and rejections preserve the entire
   state. Stop changes the outcome to UNKNOWN. For an operation that
   adds clauses, the proof checks model equivalence one addition at a
   time. Any model of the earlier database satisfies the added clause
   by the operation's entailment obligation. Any model of the enlarged
   database still satisfies the earlier clauses because they remain
   present. The operation must also establish the engine invariant at
   return.
3. **Read the answer.** The SAT transition requires satisfaction of
   the original formula by the very assignment it exposes. The UNSAT
   transition requires acceptance of the proof history followed by the
   empty clause. The checker contract turns that acceptance into the
   claim that no model of `F` exists. Other outcomes expose no
   certificate.

A new request needs a guard and an effect with the same obligations.
It must preserve the full state on rejection and reestablish the engine
invariant on return. It must justify any additions against the
preceding database and report a model or refutation only when the
matching evidence is accepted. Any operation that removes clauses
would need a separate argument for model equivalence, reasons, and
proof continuity.

## Follow a sequence with rejected requests

The [mixed-request runtime replay](../../../working/src/session/tests/replay.rt)
starts by requesting a restart at root, a search slice of zero, and a
search with an out-of-range first literal. Each returns its expected
error and the replay checks equality of the session snapshot before
and after. The replay then mixes valid and invalid requests, checks
SAT and UNSAT against their original formulas, and retries mutating
requests after termination.

The same test module records an adaptive restart on the SAT fixture.
A slice starting with `+3` learns the root unit `-3`. A slice
starting with `+4` adds a positive decision without a conflict, so
the policy continues. A later slice reports a conflict while search
remains live above root, and the policy restarts. The next slice can
choose `-4`. The session eventually exposes a checked model.
The [restart fixtures](../../../working/src/session/tests.rt) also
check the retained root reasons and the order of learned clauses in a
refutation. The interruption replay checks explicit stop and the
exhaustion of one allowed request. Both end with UNKNOWN and no
certificate.

The [abstract examples](../../../session_contract/proofs/Examples.antt)
show rejection of an early inprocessing request, a second
preprocessing request, and preprocessing after search has started.
They also show that the log after restart has the old log as an
ordered prefix. The zero-budget examples preserve SAT, UNSAT, and
failure. A closed load of the empty formula with zero declared
variables can return its checked empty model and has no unfinished
result.

## Where the claim ends

With an unlimited host budget, a policy can alternate a decision and a
restart on a formula that needs more decisions to finish. It can also
keep computing between calls. The theorem covers each finite prefix of
such a run and gives no termination guarantee.

The working engine still has to establish the concrete obligations for
trail updates and reasons, cursor and watch consistency, propagation
closure, learning, backtracking, restart, guard enforcement, the
per-slice decision limit, and
retention of the proof history. It must connect its checks and
certificate accessors to the terminal transitions. The host must
publish the checked evidence for the same input. See the
[proof boundary and verification results](EVIDENCE.md).
