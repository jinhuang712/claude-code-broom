#!/bin/sh
# AGY PostToolUse wrapper for file edit tools.
here=${0%/*}
[ "$here" = "$0" ] && here=.
BROOM_HOST=agy exec "$here/../../bin/broom" hook edit
