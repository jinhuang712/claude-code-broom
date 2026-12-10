#!/bin/sh
# AGY SessionStart wrapper.
here=${0%/*}
[ "$here" = "$0" ] && here=.
BROOM_HOST=agy exec "$here/../../bin/broom" hook session
