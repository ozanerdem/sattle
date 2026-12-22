#!/bin/bash
set -euo pipefail

solver=$PWD/$1 checker=$PWD/$2
model_check=$PWD/$3 refutation_check=$PWD/$4
output="$TEST_TMPDIR/output"
errors="$TEST_TMPDIR/errors"
export TMPDIR="$TEST_TMPDIR/staging"
mkdir "$TMPDIR"
formula="$TEST_TMPDIR/example.cnf"
unsat="$TEST_TMPDIR/unsat.cnf"
malformed="$TEST_TMPDIR/malformed.cnf"
printf 'p cnf 1 1\n1\n' > "$malformed"

cat > "$formula" <<'CNF'
c preserve this comment for the checker
p cnf 3 3
-1  2 0
-1 -2 0
 1  3 0
CNF
cat > "$unsat" <<'CNF'
p cnf 2 4
1  2 0
1 -2 0
-1  2 0
-1 -2 0
CNF

expect_exit() {
    local expected=$1 actual=0
    shift
    "$@" || actual=$?
    if [[ $actual != "$expected" ]]; then
        printf 'expected exit %s, got %s from %s\n' "$expected" "$actual" "$*" >&2
        cat "$errors" >&2
        return 1
    fi
}

expect_error() {
    local message=$1
    shift
    expect_exit 1 "$@" > "$output" 2> "$errors"
    test ! -s "$output"
    grep -F -- "$message" "$errors" >&2
}

expect_exit 20 "$solver" "$unsat" > "$output"
cmp "$output" <(printf 's UNSATISFIABLE\n1 0\n0\n')
"$checker" "$unsat" "$output"

expect_exit 0 "$solver" --request-limit 1 "$formula" > "$output"
cmp "$output" <(printf 's UNKNOWN\n')

for strategy in negative positive-restart; do
    printf 'Checking %s from the executable\n' "$strategy"
    expect_exit 10 "$solver" --strategy "$strategy" --slice 1 - < "$formula" > "$output"
    python3 "$model_check" "$formula" "$output"
    "$checker" "$formula" "$output"
    case "$strategy" in
        negative) example_model='v -1 3 -2 0' ;;
        positive-restart) example_model='v -1 3 2 0' ;;
    esac
    cmp "$output" <(printf 's SATISFIABLE\n%s\n' "$example_model")
    printf 'SAT model passed both checks\n'

    expect_exit 20 "$solver" --strategy "$strategy" --slice 1 "$unsat" > "$output"
    test "$(head -n 1 "$output")" = 's UNSATISFIABLE'
    "$checker" "$unsat" "$output"
    if [[ -n ${DRAT_TRIM:-} ]]; then
        proof="$TEST_TMPDIR/refutation.rup"
        tail -n +2 "$output" > "$proof"
        python3 "$refutation_check" --drat-trim "$DRAT_TRIM" "$unsat" "$proof"
    fi
    printf 'UNSAT refutation passed the standalone checker\n'

    expect_exit 0 "$solver" --strategy "$strategy" --request-limit 1 "$formula" > "$output"
    cmp "$output" <(printf 's UNKNOWN\n')
    expect_error 'malformed DIMACS input' "$solver" --strategy "$strategy" "$malformed"
    printf 'Stopped and malformed input published no certificate\n'
done
if [[ -z ${DRAT_TRIM:-} ]]; then
    printf 'External refutation replay skipped. Set DRAT_TRIM to enable it.\n'
fi

expect_exit 0 "$solver" --request-limit 0 "$formula" > "$output"
cmp "$output" <(printf 's UNKNOWN\n')
printf 'p cnf 1 1\n1 0\n' > "$TEST_TMPDIR/root.cnf"
expect_exit 10 "$solver" --request-limit 0 "$TEST_TMPDIR/root.cnf" > "$output"
cmp "$output" <(printf 's SATISFIABLE\nv 1 0\n')
"$checker" "$TEST_TMPDIR/root.cnf" "$output"

expect_error 'malformed DIMACS input' "$solver" - < <(printf 'p cnf 1 1\n1\n')
expect_error 'could not open DIMACS input' "$solver" "$TEST_TMPDIR/missing.cnf"
expect_error 'usage: sattle' "$solver" --slice 0
expect_error 'usage: sattle' "$solver" --slice
expect_error 'usage: sattle' "$solver" --request-limit 18446744073709551616
expect_error 'usage: sattle' "$solver" --strategy undecided
expect_error 'usage: sattle' "$solver" --bad-option
expect_error 'usage: sattle' "$solver" "$formula" "$unsat"
expect_exit 1 "$solver" "$formula" > /dev/full 2> "$errors"
grep -F 'could not write solver output' "$errors"
expect_exit 1 "$solver" --request-limit 0 "$formula" > /dev/full 2> "$errors"
grep -F 'could not write solver output' "$errors"

python3 - "$solver" "$formula" <<'PYTEST'
import os
import subprocess
import sys

solver, formula = sys.argv[1:]
for options in ([], ["--request-limit", "0"]):
    read_end, write_end = os.pipe()
    os.close(read_end)
    try:
        result = subprocess.run(
            [solver, *options, formula], stdout=write_end, stderr=subprocess.PIPE
        )
    finally:
        os.close(write_end)
    assert result.returncode == 1, result
    assert b"could not write solver output" in result.stderr, result
PYTEST

# Substitute one process at a time in a private copy of the runfiles layout.
fake="$TEST_TMPDIR/runfiles"
mkdir -p "$fake/_main/certificate"
cp "$solver" "$fake/sattle"
cp "${TEST_SRCDIR}/_main/sattle_solver" "$fake/_main/sattle_solver"

cat > "$fake/_main/certificate/check" <<'CHECKER'
#!/bin/bash
set -eu
cmp "$FORMULA" "$1"
"$REAL_CHECKER" "$1" "$2"
[[ ! -s "$PUBLIC_OUTPUT" ]]
case "$CHECKER_MODE" in
    reject) exit 1 ;;
    crash) kill -KILL "$$" ;;
esac
CHECKER
chmod +x "$fake/_main/certificate/check"
export FORMULA="$formula" REAL_CHECKER="$checker" PUBLIC_OUTPUT="$output"

CHECKER_MODE=accept RUNFILES_DIR="$fake" expect_exit 10 "$fake/sattle" < "$formula" > "$output"
cmp "$output" <(printf 's SATISFIABLE\nv -1 3 -2 0\n')
CHECKER_MODE=reject RUNFILES_DIR="$fake" expect_error 'standalone certificate check failed' "$fake/sattle" < "$formula"
CHECKER_MODE=crash RUNFILES_DIR="$fake" expect_error 'standalone certificate check failed' "$fake/sattle" < "$formula"
rm "$fake/_main/certificate/check"
RUNFILES_DIR="$fake" expect_error 'standalone certificate check failed' "$fake/sattle" < "$formula"

cat > "$fake/_main/sattle_solver" <<'WORKER'
#!/bin/bash
set -eu
case "$WORKER_MODE" in
    mismatch|unknown)
        cp "$FORMULA" "$1/input.cnf"
        printf 's UNSATISFIABLE\n0\n' > "$1/candidate"
        if [[ "$WORKER_MODE" == unknown ]]; then
            exit 0
        fi
        ;;
    truncated)
        cp "$FORMULA" "$1/input.cnf"
        printf 's SATISFIABLE\n' > "$1/candidate"
        ;;
    trailing)
        cp "$FORMULA" "$1/input.cnf"
        printf 's SATISFIABLE\nv -1 3 -2 0 extra\n' > "$1/candidate"
        ;;
esac
exit 10
WORKER
WORKER_MODE=missing RUNFILES_DIR="$fake" expect_error 'solver evidence is missing' "$fake/sattle"
WORKER_MODE=mismatch RUNFILES_DIR="$fake" expect_error 'solver exit status does not match the staged claim' "$fake/sattle"
WORKER_MODE=unknown RUNFILES_DIR="$fake" expect_error 'solver exit status does not match the staged claim' "$fake/sattle"
cp "$checker" "$fake/_main/certificate/check"
WORKER_MODE=truncated RUNFILES_DIR="$fake" expect_error 'malformed candidate' "$fake/sattle"
WORKER_MODE=trailing RUNFILES_DIR="$fake" expect_error 'malformed candidate' "$fake/sattle"

# Each invocation should clean up its staging directory.
test -z "$(ls -A -- "$TMPDIR")"
