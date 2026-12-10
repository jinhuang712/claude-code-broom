#!/bin/sh
# AGY PreInvocation prefilter: exit 0 without starting Python unless invocation 0, pending notices, or answer-due wait.
here=${0%/*}
[ "$here" = "$0" ] && here=.
input=$(cat)
. "$here/../maytest.sh"
data=${BROOM_DATA_DIR:-${CLAUDE_PLUGIN_DATA:-${PLUGIN_DATA:-$HOME/.gemini/config/plugins/data/broom}}}
json_field "$input" conversationId
cid=$value
[ "$cid" = "$input" ] && cid=""
case $input in
  *\"invocationNum\":0* | *\"invocationNum\":\ 0*) ;;
  *\"invocationNum\":*)
    if [ -n "$cid" ] && { [ -f "$data/sessions/$cid/agy-pending.jsonl" ] || [ -f "$data/sessions/$cid/answer-due.jsonl" ]; }; then
      :
    elif [ -f "$data/sessions/cli/agy-pending.jsonl" ] || [ -f "$data/sessions/cli/answer-due.jsonl" ]; then
      :
    else
      exit 0
    fi
    ;;
  *) ;;
esac
printf '%s' "$input" | BROOM_HOST=agy exec "$here/../../bin/broom" hook pre-invocation
