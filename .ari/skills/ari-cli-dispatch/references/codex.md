# Codex CLI Reference

## Command: `codex`

### Non-interactive invocation
```
codex exec "<task>"
```

### Flag mapping

| Capability | Flag |
|------------|------|
| Auto-approve | `--full-auto` |
| Model | `-m <model>` |
| Working directory | `-C <path>` |
| JSON output | `--json` |
| Sandbox | `--sandbox <read-only\|workspace-write\|danger-full-access>` |
| Reasoning effort | `--config model_reasoning_effort="<xhigh\|high\|medium\|low>"` |

### Resume
```bash
echo "<follow-up prompt>" | codex exec resume --last 2>/dev/null
```
When resuming: flags go between `exec` and `resume`. Do not pass configuration flags on resume unless the user explicitly requests them.

### System prompt
No dedicated flag. Uses `AGENTS.md` files in project root or home directory.

### Working directory
`-C <path>` or `--cd <path>` sets the working directory for the session.

### Quirks
- Always use `--skip-git-repo-check` — codex requires a git repo by default
- Append `2>/dev/null` to suppress thinking tokens on stderr
- `--full-auto` implies `--ask-for-approval on-request --sandbox workspace-write`
- For broader access, combine: `--sandbox danger-full-access --full-auto`
- Instructions file convention: `AGENTS.md`
- API key env var: `CODEX_API_KEY` or `OPENAI_API_KEY`

### Output suppression
Append `2>/dev/null` to all `codex exec` commands to suppress thinking tokens (stderr).

### Example commands
```bash
# Basic dispatch
codex exec "refactor the auth module" --full-auto --skip-git-repo-check 2>/dev/null

# With model override
codex exec "explain this codebase" -m gpt-5.3-codex --full-auto --skip-git-repo-check 2>/dev/null

# With working directory
codex exec "fix the tests" --full-auto --skip-git-repo-check -C /path/to/project 2>/dev/null

# Read-only analysis (safe mode)
codex exec "review the architecture" --sandbox read-only --skip-git-repo-check 2>/dev/null

# Resume last session
echo "now update the tests too" | codex exec --skip-git-repo-check resume --last 2>/dev/null
```
