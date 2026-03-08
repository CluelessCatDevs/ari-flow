# Gemini CLI Reference

## Command: `gemini`

### Non-interactive invocation
```
gemini -p "<task>"
```

### Flag mapping

| Capability | Flag |
|------------|------|
| Auto-approve | `--yolo` |
| Model | `-m <model>` |
| Working directory | `--include-directories <path>` |
| JSON output | `--output-format json` |
| Sandbox | `--sandbox` (Docker/Podman) |
| Checkpointing | `--checkpointing` |

### Resume
Not supported. Gemini CLI does not have a resume/continue mechanism.

If the user requests `--resume` with gemini, inform them: "Gemini CLI does not support session resume. Starting a new session instead."

### System prompt
- Environment variable: `GEMINI_SYSTEM_MD=<path>` reads a custom system prompt file
- Setting `GEMINI_SYSTEM_MD=true` or `=1` reads `.gemini/system.md`
- This **replaces** the entire default system prompt (not a merge)

### Working directory
`--include-directories <path1>,<path2>` adds directories to the agent's scope. Comma-separated for multiple.

### File context
Use `@<path>` syntax in the prompt to include files or directories:
```
gemini -p "Explain this code. @./src/main.js"
gemini -p "Refactor these files. @./src/"
```

### Quirks
- `--yolo` auto-approves ALL tool calls without confirmation
- `--sandbox` requires Docker or Podman to be available
- `--checkpointing` saves snapshots before file modifications (useful safety net)
- Instructions file convention: `GEMINI.md`
- API key env var: `GEMINI_API_KEY`
- Free tier available (60 req/min, 1000 req/day with personal Google account)

### Output suppression
None required — stdout is clean in `-p` mode.

### Example commands
```bash
# Basic dispatch
gemini -p "refactor the auth module" --yolo

# With model override
gemini -p "explain this codebase" -m gemini-2.5-flash --yolo

# With directory scope
gemini -p "fix the tests" --yolo --include-directories /path/to/project

# With file context
gemini -p "review this file @./src/main.ts" --yolo

# Safe mode (no auto-approve)
gemini -p "review the security of this module"

# With checkpointing (safe writes)
gemini -p "refactor the auth module" --yolo --checkpointing
```
