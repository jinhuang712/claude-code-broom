#!/bin/sh
# AGY PostToolUse prefilter on run_command: record completed/failed test runs; exit 0 immediately for anything else.
here=${0%/*}
[ "$here" = "$0" ] && here=.
input=$(cat)
. "$here/../maytest.sh"
may_test "$input" || exit 0
printf '%s' "$input" | BROOM_HOST=agy exec "$here/../../bin/broom" hook post-command
