#!/bin/bash
# Post-edit ESLint check for JS/TS files.
#
# Runs ESLint on the edited file as an immediate quality check.
# Only runs for .js, .jsx, .ts, .tsx files.
#
# Usage: post-edit-eslint.sh <file_path>

FILE_PATH="$1"

if [ -z "$FILE_PATH" ]; then
    exit 0
fi

# Check file extension
case "$FILE_PATH" in
    *.js|*.jsx|*.ts|*.tsx)
        ;;
    *)
        exit 0  # Not a JS/TS file, skip
        ;;
esac

# Check if eslint is available
if ! command -v npx &> /dev/null; then
    exit 0
fi

# Run ESLint (non-blocking — report issues but don't fail the edit)
npx eslint --no-error-on-unmatched-pattern "$FILE_PATH" 2>/dev/null || true

exit 0
