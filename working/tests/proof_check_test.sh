#!/bin/bash
set -euo pipefail

producer=$1 checker=$2 empty=$3 units=$4 binary=$5 vivification=$6 inprocessing=$7
proof="$TEST_TMPDIR/proof.rup"
certificate="$TEST_TMPDIR/proof.cert"
stderr="$TEST_TMPDIR/stderr"

check_fixture() {
    local formula=$1
    shift
    "$producer" "$formula" "$@" > "$proof"
    {
        printf 's UNSATISFIABLE\n'
        cat "$proof"
    } > "$certificate"
    "$checker" "$formula" "$certificate"
}

check_fixture "$empty"
cmp "$proof" <(printf '0\n')
check_fixture "$units"
cmp "$proof" <(printf '0\n')
check_fixture "$binary" 1
cmp "$proof" <(printf '%s\n' '-1 0' '0')
check_fixture "$vivification" preprocess
cmp "$proof" <(printf '%s\n' '2 0' '0')
check_fixture "$vivification" search
check_fixture "$inprocessing" inprocess
cmp "$proof" <(printf '%s\n' '-1 0' '4 0' '0')

printf 's UNSATISFIABLE\n0\n' > "$certificate"
status=0
"$checker" "$binary" "$certificate" 2> "$stderr" || status=$?
test "$status" -eq 1
grep -Fx 'certificate rejected' "$stderr"

status=0
"$producer" "$binary" > "$proof" 2> "$stderr" || status=$?
test "$status" -eq 1
test ! -s "$proof"
grep -Fx 'could not produce refutation' "$stderr"
