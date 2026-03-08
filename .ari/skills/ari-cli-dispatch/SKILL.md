---
name: ari-cli-dispatch
description: Dispatch a task to an external AI CLI (claude, codex, gemini). Use when the user wants to run a task through another AI coding agent.
disable-model-invocation: false
argument-hint: <cli> <task description> [--safe] [--model <model>] [--dir <path>] [--resume]
---

# ari-cli-dispatch

Dispatch tasks to external AI CLIs. Supports claude, codex, and gemini.

---

## 1. Parse input

Extract from `$ARGUMENTS`:

- **CLI target** — first word must be `claude`, `codex`, or `gemini`. If missing or unrecognized, ask via `AskUserQuestion`: "Which CLI? (claude / codex / gemini)"
- **Task description** — everything after the CLI name, minus flags
- **Flags:**
  - `--safe` → disable auto-approve (use safe/sandboxed mode)
  - `--model <model>` → override default model
  - `--dir <path>` → override working directory (default: current working directory)
  - `--resume` → resume the most recent session for that CLI

If no task description is provided and `--resume` is not set, ask: "What task should I send to <cli>?"

---

## 2. Load CLI reference

Read `references/<cli>.md` from this skill's directory (`.ari/skills/ari-cli-dispatch/references/<cli>.md`).

This file contains:
- The exact command syntax for non-interactive execution
- Flag mappings for model, auto-approve, working directory, output format
- Resume syntax (if supported)
- CLI-specific quirks and required environment variables

---

## 3. Assemble command

Build the CLI command using the reference file's patterns:

1. **Base command** — use the non-interactive invocation from the reference
2. **Auto-approve** — apply the CLI's auto-approve flag by default. If `--safe` was passed, omit it.
3. **Model** — if `--model` was passed, apply the CLI's model flag. Otherwise omit (use CLI default).
4. **Working directory** — if `--dir` was passed, apply the CLI's directory flag with that path. Otherwise use current working directory via the CLI's directory mechanism.
5. **Resume** — if `--resume` was passed, use the CLI's resume syntax instead of the standard invocation. Pass the task description as the follow-up prompt if one was provided.
6. **Output suppression** — apply any stderr/noise suppression noted in the reference file.

Present the assembled command to the user before running:

```
Dispatching to <cli>:
$ <full command>

Run? (y/n/edit)
```

Wait for confirmation. If the user says "edit", let them modify the command.

---

## 4. Execute

Run the confirmed command via Bash. Set a generous timeout (600000ms) — external CLIs can take time.

Capture stdout. If the command exits non-zero, report the error and ask the user how to proceed.

---

## 5. Present results

Show the CLI's output to the user. Keep it verbatim — do not summarize, filter, or editorialize.

After presenting output:
- If the CLI supports resume, inform the user: "You can continue this session with `/ari-cli-dispatch <cli> --resume <follow-up prompt>`"
- Otherwise: "Task complete. Run `/ari-cli-dispatch <cli> <new task>` to dispatch another."
