#!/usr/bin/env bash
# SessionStart hook — surface session ID and transcript path
INPUT=$(cat)
SESSION_ID=$(echo "$INPUT" | jq -r '.session_id // "unknown"')
TRANSCRIPT=$(echo "$INPUT" | jq -r '.transcript_path // "unknown"')

# stderr — visible in terminal
>&2 echo "[session] id=${SESSION_ID}"
>&2 echo "[session] transcript=${TRANSCRIPT}"

# stdout — injected into Claude's context
jq -n \
  --arg sid "$SESSION_ID" \
  --arg tp "$TRANSCRIPT" \
  '{
    hookSpecificOutput: {
      hookEventName: "SessionStart",
      additionalContext: ("Session ID: " + $sid + "\nTranscript path: " + $tp)
    }
  }'
