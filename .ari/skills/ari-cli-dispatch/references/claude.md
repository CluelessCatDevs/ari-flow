# Claude CLI Reference

## Command: `claude`

### Non-interactive invocation
```
claude -p "<task>"
```

### Flag mapping

| Capability | Flag |
|------------|------|
| Auto-approve | `--dangerously-skip-permissions` |
| Model | `--model <model>` |
| Working directory | `--add-dir <path>` |
| JSON output | `--output-format json` |
| Max turns | `--max-turns <n>` |
| Spending cap | `--max-budget-usd <n>` |

### Resume
```
claude -c "<follow-up prompt>"
```
Resume by session ID: `claude -r <session-id> "<follow-up prompt>"`

### System prompt
Append instructions: `--append-system-prompt "<text>"`
From file: `--append-system-prompt-file <path>`
Replace entirely: `--system-prompt "<text>"`

### Working directory
`--add-dir <path>` adds a directory to the agent's scope. The agent runs from the current working directory by default.

### Quirks
- `-p` is required for non-interactive mode — without it, claude starts an interactive session
- `--dangerously-skip-permissions` skips ALL permission prompts — tool calls run without confirmation
- stderr may contain progress/status output; stdout contains the final response
- Instructions file convention: `CLAUDE.md`
- API key env var: `ANTHROPIC_API_KEY`

### Output suppression
None required — stdout is clean in `-p` mode.

### Example commands
```bash
# Basic dispatch
claude -p "refactor the auth module" --dangerously-skip-permissions

# With model override
claude -p "explain this codebase" --model claude-sonnet-4-6 --dangerously-skip-permissions

# With directory scope
claude -p "fix the tests" --dangerously-skip-permissions --add-dir /path/to/project

# Resume last session
claude -c "now update the tests too"

# Safe mode (no auto-approve)
claude -p "review the security of this module"
```
