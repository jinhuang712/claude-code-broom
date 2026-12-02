#!/bin/sh
# broom's hook after a Bash command that exited 0 (PostToolUse): it notes a test run again with the content as the command
# left it, so a command that rewrites code and then runs the tests counts that code as tested. A command that can't be a
# test run leaves here, before Python starts, as in commit.sh.
here=${0%/*}
[ "$here" = "$0" ] && here=.
input=$(cat)
. "$here/maytest.sh"
may_test "$input" || exit 0
printf '%s' "$input" | exec "$here/../bin/broom" hook test-ran
