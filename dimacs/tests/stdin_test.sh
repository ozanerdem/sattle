#!/bin/bash
set -euo pipefail

reader=$1
fixture="$TEST_TMPDIR/source.cnf"
printf ' c replay fixture\r\n\tp cnf 4 2\r\n1\n-1 0\t0' > "$fixture"

"$reader" "$fixture" > "$TEST_TMPDIR/file.cnf"
cat "$fixture" | "$reader" > "$TEST_TMPDIR/stdin.cnf"
cmp "$fixture" "$TEST_TMPDIR/file.cnf"
cmp "$fixture" "$TEST_TMPDIR/stdin.cnf"

# Linux allows opening a directory read-only, but reading it as a stream fails.
status=0
"$reader" "$TEST_TMPDIR" > "$TEST_TMPDIR/failed.cnf" 2> "$TEST_TMPDIR/error" || status=$?
test "$status" -eq 1
test ! -s "$TEST_TMPDIR/failed.cnf"
test "$(cat "$TEST_TMPDIR/error")" = "read failed"
