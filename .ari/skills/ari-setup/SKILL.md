---
name: ari-setup
description: Scaffold git worktrees for atomic tasks, preparing isolated environments for Loop2 execution. Use when the user explicitly invokes /ari-setup or passes a request ID as arguments.
disable-model-invocation: false
argument-hint: --request-id REQ-...
---

# ari-setup

When this skill activates, IMMEDIATELY invoke the workflow script:

```
python3 .ari/skills/ari-setup/scripts/setup.py --step 1 --request-id <request_id>
```

Extract `<request_id>` from `$ARGUMENTS`. Accept `--request-id REQ-...` or a bare `REQ-...` pattern.

Do NOT explore, analyze, or read files first. The script orchestrates the full 4-step workflow and generates step-by-step instructions as XML. Follow each step's `<current_action>` and then invoke the command in `<invoke_after>`.
