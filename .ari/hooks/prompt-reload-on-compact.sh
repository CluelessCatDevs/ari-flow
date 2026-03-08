#!/usr/bin/env bash
# SessionStart (compact) hook — re-inject the original user prompt
# after compaction so initial instructions survive context compression.
#
# Input (JSON on stdin from Claude Code):
#   { "session_id": "...", "cwd": "...", ... }

set -euo pipefail

INPUT=$(cat)
SESSION_ID=$(echo "$INPUT" | jq -r '.session_id // empty')

if [ -z "$SESSION_ID" ]; then
  jq -n '{ hookSpecificOutput: { additionalContext: "" } }'
  exit 0
fi

# Resolve project root — walk up from cwd looking for .ari-artifacts/
CWD=$(echo "$INPUT" | jq -r '.cwd // empty')
CHECK_DIR="${CWD:-$(pwd)}"
PROJECT_ROOT=""
while [ "$CHECK_DIR" != "/" ]; do
  if [ -d "$CHECK_DIR/.ari-artifacts" ]; then
    PROJECT_ROOT="$CHECK_DIR"
    break
  fi
  CHECK_DIR=$(dirname "$CHECK_DIR")
done

if [ -z "$PROJECT_ROOT" ]; then
  jq -n '{ hookSpecificOutput: { additionalContext: "" } }'
  exit 0
fi

CACHE_FILE="$PROJECT_ROOT/.ari-artifacts/prompt-cache/$SESSION_ID.txt"

if [ -f "$CACHE_FILE" ]; then
  ORIGINAL_PROMPT=$(cat "$CACHE_FILE")
  jq -n --arg prompt "$ORIGINAL_PROMPT" '{
    hookSpecificOutput: {
      additionalContext: ("[Initial prompt retained across compaction]:\n\n" + $prompt)
    }
  }'
  >&2 echo "[prompt-reload] re-injected initial prompt from $CACHE_FILE"
else
  jq -n '{ hookSpecificOutput: { additionalContext: "" } }'
fi

exit 0
