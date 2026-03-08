#!/usr/bin/env bash
# UserPromptSubmit hook — capture the first user prompt per session
# into .ari-artifacts/prompt-cache/<session_id>.txt so it can be
# re-injected after compaction.
#
# Input (JSON on stdin from Claude Code):
#   { "session_id": "...", "prompt": "...", "cwd": "...", ... }

set -euo pipefail

INPUT=$(cat)
SESSION_ID=$(echo "$INPUT" | jq -r '.session_id // empty')
PROMPT=$(echo "$INPUT" | jq -r '.prompt // empty')

if [ -z "$SESSION_ID" ] || [ -z "$PROMPT" ]; then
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
  exit 0
fi

CACHE_DIR="$PROJECT_ROOT/.ari-artifacts/prompt-cache"
CACHE_FILE="$CACHE_DIR/$SESSION_ID.txt"

# First-prompt-only guard — don't overwrite if already captured
if [ -f "$CACHE_FILE" ]; then
  exit 0
fi

mkdir -p "$CACHE_DIR"
printf '%s' "$PROMPT" > "$CACHE_FILE"
>&2 echo "[prompt-capture] saved initial prompt → $CACHE_FILE"

exit 0
