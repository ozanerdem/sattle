# Wait for learning beyond the 64-slice interval

The [previous experiment](../issue-64/EVIDENCE.md) used a policy that
suspends scheduled restarts and simplification after a pass at the
64-search-slice cap adds nothing. The policy resumes scheduling once
search has made at least 64 calls since suspension began and has
learned at least one clause during that period. If search finishes
first, the strategy ends. On `php-7-6`, learning occurred on slice four
of each completed suspension, so the rule made the same requests as
the increasing-interval policy.

## Delay the first conflict

The solver selects the first free variable when the strategy requests
one positive decision without supplying a first literal. Add unused
variables at the beginning of the variable range of the six-pigeon,
five-hole formula `php-6-5`. For example, with 65 additional variables,
original variable 1 becomes variable 66. Every original clause is
preserved with its literal signs and shifted indices. The unused
variables require decisions before search reaches the original clauses,
and the formula remains UNSAT.

The [experiment driver](../../../working/tests/inprocessing_delayed_test.py)
tries 65, 80, 96 and 128 additional variables in order. It selects the
first formula where a search learns its first clause during suspension
strictly after 64 search calls, and the trace includes a conflict. It
stops after four attempts, 120 seconds or a qualifying case. Each
attempt allows up to 25 seconds including certificate checks and 512
host requests. The driver records any suspension that reaches a
terminal outcome or the request limit before a postponed pass.

## Compare the policies

Compare the three unchanged test-only policies on the selected formula
if one qualifies, then on the original `php-7-6` with an extended limit
of 2,048 host requests. Each policy begins with a fresh solver session,
requests one positive decision at a time and allows eight attempts per
simplification pass.

- **Increasing.** Double the interval after an unproductive pass, up to
  64 search slices. Reset to two after an addition.
- **Search only.** Request no explicit restarts or simplification passes.
- **Deferred 64.** Follow the increasing policy until an empty capped
  pass. Suspend scheduling until both 64 slices have elapsed and search
  has learned a clause. After an empty postponed pass, suspend again with
  the counter and learning condition cleared.

Each primary has a replay with the same formula, policy and request
limit. The driver checks every request trace against the policy, checks
completed certificates against the original formula, and compares the
candidate and trace bytes from primary and replay. A result of UNKNOWN
means search exhausted its request limit without a certificate.

In [the pinned Linux environment](../../../README.md#build-and-run-sattle),
set `DRAT_TRIM` to the executable described in the
[checker walkthrough](../issue-13/WALKTHROUGH.md#build-the-pinned-checker).
From the repository root, run the qualification and comparison together.

```sh
python3 -B working/tests/test_inprocessing_delayed_driver.py
bazel test --jobs=1 //working:inprocessing_delayed_test \
  --nocache_test_results --test_strategy=standalone --test_env=DRAT_TRIM \
  --test_timeout=620 --test_output=all
```

The driver gives each primary or replay up to 25 seconds, including
verification. The 600-second experiment deadline includes qualification.
See [EVIDENCE.md](EVIDENCE.md) for the matched outcomes and
[TRACE.txt](TRACE.txt) for the raw request and certificate records.

## What happened

With 65 additional variables, increasing intervals restart after 64
search calls even though the first conflict would require more calls.
The deferred policy reaches its first learning call after 69 slices,
then resumes scheduling. It repeats this five times within 512 requests.
Search only encounters more conflicts and learns more clauses than either
scheduled policy. All three finish the padded formula with UNKNOWN.

On the extended `php-7-6` run, all policies reach verified UNSAT.
Increasing and deferred 64 make 725 requests each and conclude with a
productive simplification pass. Search only concludes in 583 requests,
with fewer decisions and propagations. Keep the deferred policy
experimental. The comparison establishes the difference in behavior
under delayed learning, while the extended run gives no reason to
prefer the scheduled policies on these cases.
