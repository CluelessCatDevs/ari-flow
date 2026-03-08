#!/usr/bin/env bash
# SessionEnd hook — capture session transcript + subagent/tool-result data
# into .ari-artifacts/transcripts/ for reasoning traceability.
#
# Input (JSON on stdin from Claude Code):
#   { "session_id": "...", "transcript_path": "...", "cwd": "...", ... }
#
# Captures:
#   .ari-artifacts/transcripts/<session_id>.jsonl       (main transcript)
#   .ari-artifacts/transcripts/<session_id>/            (subagents + tool-results)

set -euo pipefail

INPUT=$(cat)
SESSION_ID=$(echo "$INPUT" | jq -r '.session_id // empty')
TRANSCRIPT_PATH=$(echo "$INPUT" | jq -r '.transcript_path // empty')

# Bail if missing critical fields
if [ -z "$SESSION_ID" ] || [ -z "$TRANSCRIPT_PATH" ]; then
  >&2 echo "[capture] missing session_id or transcript_path — skipping"
  exit 0
fi

# Resolve project root — walk up from cwd looking for .ari-artifacts/
CWD=$(echo "$INPUT" | jq -r '.cwd // empty')
PROJECT_ROOT=""
CHECK_DIR="${CWD:-$(pwd)}"
while [ "$CHECK_DIR" != "/" ]; do
  if [ -d "$CHECK_DIR/.ari-artifacts" ]; then
    PROJECT_ROOT="$CHECK_DIR"
    break
  fi
  CHECK_DIR=$(dirname "$CHECK_DIR")
done

if [ -z "$PROJECT_ROOT" ]; then
  >&2 echo "[capture] no .ari-artifacts/ found — skipping"
  exit 0
fi

DEST_DIR="$PROJECT_ROOT/.ari-artifacts/transcripts"
mkdir -p "$DEST_DIR"

# Derive the session directory path from the transcript path
# Claude Code stores: <project_dir>/<session_id>.jsonl and <project_dir>/<session_id>/
TRANSCRIPT_DIR=$(dirname "$TRANSCRIPT_PATH")
SESSION_DIR="$TRANSCRIPT_DIR/$SESSION_ID"

# Copy main transcript (skip if already captured — no overwrites)
if [ -f "$TRANSCRIPT_PATH" ] && [ ! -f "$DEST_DIR/$SESSION_ID.jsonl" ]; then
  cp "$TRANSCRIPT_PATH" "$DEST_DIR/$SESSION_ID.jsonl"
  >&2 echo "[capture] transcript → $DEST_DIR/$SESSION_ID.jsonl"
else
  >&2 echo "[capture] transcript already captured or missing — skipping"
fi

# Copy session directory (subagents + tool-results) if it exists
if [ -d "$SESSION_DIR" ] && [ ! -d "$DEST_DIR/$SESSION_ID" ]; then
  cp -R "$SESSION_DIR" "$DEST_DIR/$SESSION_ID"
  >&2 echo "[capture] session dir → $DEST_DIR/$SESSION_ID/"
elif [ -d "$DEST_DIR/$SESSION_ID" ]; then
  >&2 echo "[capture] session dir already captured — skipping"
fi

# Cleanup prompt cache
PROMPT_CACHE="$PROJECT_ROOT/.ari-artifacts/prompt-cache/$SESSION_ID.txt"
rm -f "$PROMPT_CACHE" 2>/dev/null

exit 0
