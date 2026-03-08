---
name: ari-execute
description: Apply a locked implementation plan to actual files through wave-based code and docs execution with embedded QR gates. Use when the user explicitly invokes /ari-execute or passes a task ID as argument.
disable-model-invocation: false
argument-hint: --task-id REQ-...
---

# ari-execute

When this skill activates, IMMEDIATELY invoke the workflow script:

```
python3 .ari/skills/ari-execute/scripts/execute.py --step 1 --task-id <task_id>
```

Extract `<task_id>` from `$ARGUMENTS`. Accept `--task-id REQ-...` or a bare `REQ-...` pattern.

Do NOT explore, analyze, or read files first. The script orchestrates the full 7-step workflow and generates step-by-step instructions as XML. Follow each step's `<current_action>` and then invoke the command in `<invoke_after>`.
