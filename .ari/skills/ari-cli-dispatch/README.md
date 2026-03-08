# ari-cli-dispatch — Design Rationale

## Why free-form

This is a thin wrapper, not an orchestrator. The workflow is linear: parse → load reference → assemble → execute → present. No branching, no QR gates, no state machine.

## Why reference files instead of a monolithic SKILL.md

Each CLI has ~30 flags with different syntax. Embedding all three in one file would make SKILL.md unreadable and force the agent to load knowledge it doesn't need. Reference files mean:
- Only the selected CLI's details are loaded into context
- Adding a new CLI = adding one reference file (no SKILL.md changes)
- CLI-specific quirks stay isolated

## Default: auto-approve

The user invokes this skill to get work done through another agent. Requiring manual approval at the target CLI adds friction for no gain — the user already approved the task at dispatch time. `--safe` is available for cases where caution is warranted.

## No opinion on output

The skill does not evaluate, critique, or summarize CLI output. It presents results verbatim. The user (or the calling agent) decides what to do with the output. This keeps the skill composable — it can be used by other skills or directly by users without unwanted interference.

## Extensibility

To add a new CLI:
1. Create `references/<cli-name>.md` following the pattern of existing references
2. No changes to SKILL.md or CLAUDE.md needed — the CLI name is parsed from arguments and the reference file is loaded dynamically
