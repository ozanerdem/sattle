# Run one decision, then resume search

Load the three clauses `(-1 2) (-1 -2) (1 3)` with three declared
variables. A positive one-decision request sets variable 1 true. The first
two clauses then force opposite values for variable 2. The engine learns
the unit clause `-1`, returns to level zero and uses the last clause to
force variable 3 true. The strategy sees all of this work after one
`search(1, Polarity::Positive, None)` call.

`inspect()` reports `Searching`, level zero, two assigned variables and
search available. The returned `Work` counts one decision, two completed
propagations, one conflict and one learned clause. The trail entry whose
processing encountered the conflict counts toward conflicts. The two
completed propagations come from processing variables 1 and 3 after
learning.

Call `value(2)` to see `Some(None)`, which means variable 2 is declared
and free. A second positive one-decision request sets variable 2 true.
The session checks the total model against the original three clauses
and records `Sat` at the decision limit. The second request reports zero
conflicts. `inspect().total.conflicts` remains one because it counts work
over the whole session.

A request with a zero limit, invalid signed override or assigned override
returns an error before changing the session. After `Sat` or `Unsat`,
search returns an error and inspection still works. The session retains
the checked candidate for later host certification.

See the [session implementation](../../../working/src/session.rt),
[design contract](../../design.md#session-methods-and-ownership)
and [fixture results](EVIDENCE.md).
