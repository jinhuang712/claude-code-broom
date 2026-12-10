#!/bin/sh
# AGY PreToolUse prefilter on run_command: check git commits and note test runs; exit 0 immediately for anything else.
here=${0%/*}
[ "$here" = "$0" ] && here=.
input=$(cat)
case $input in
  *git*commit* | *commit*git*) ;;
  *)
    . "$here/../maytest.sh"
    may_test "$input" || exit 0
    ;;
esac
printf '%s' "$input" | BROOM_HOST=agy exec "$here/../../bin/broom" hook commit
