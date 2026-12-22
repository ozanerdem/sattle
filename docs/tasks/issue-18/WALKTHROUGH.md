# Run two policies on the same formula

Consider the three clauses `(-1 2) (-1 -2) (1 3)`. Each search
request can make one new decision. The working session chooses the
lowest free variable, so both policies start with variable 1.

The default policy tries false. This satisfies the first two clauses
and forces variable 3 true. Its next request sets variable 2 false,
and the session checks the model `[-1, 3, -2]` against the original
clauses.

The positive policy tries true. The first two clauses now require
opposite values for variable 2. The engine learns the unit clause
`(-1)` and returns to level zero, where `-1` again forces variable
3 true. Variable 2 is still free. The policy sees a conflict and level
zero, so it asks for another one-decision slice. This time the session
checks the model `[-1, 3, 2]`.

## When the positive policy restarts

Use the clauses `(-1 -2 3) (-1 -2 -3)` over five declared variables.
Start with a slice of two decisions. When variables 1 and 2 are true,
the clauses require opposite values for variable 3. Learning
`(-1 -2)` returns the session to level one, where variable 1 is true
and variable 2 is forced false. The engine still has free variables.
The policy requests a restart, then asks for a slice of four
decisions. Restart clears the assignments above level zero and keeps
the learned clause. When the next slice sets variable 1 true again,
that clause forces variable 2 false.

With only one request available, the first search still learns and
settles propagation. The session reports UNKNOWN at level one before
the policy can restart. With two requests available, the restart is
the last allowed operation. The session reports UNKNOWN at level zero.
With three requests available, the final slice produces a checked model
and the session reports SAT.

## Drive the session from a host

Load the decoded input with `Session::load_with_limit`. Root
propagation runs even when the request limit is zero. The host can
use `run_default` or supply a policy to `run_strategy`. Both policies
borrow the same operations through a `StrategyAccess` handle. The host
keeps the loaded session and its request limit. After the call, the host
reads the status and can borrow a model or refutation from the session.

A policy that returns normally before concluding leaves the host to
stop the session. The host stops it with UNKNOWN and preserves the
trail for inspection. A policy that returns an error passes the error
to the caller. Load, search and restart preserve any checked conclusion
they reach within the request limit.

[Policy implementation](../../../working/src/strategy.rt) ·
[Session contract](../../design.md#session-methods-and-ownership) ·
[Requests and checks](EVIDENCE.md)
