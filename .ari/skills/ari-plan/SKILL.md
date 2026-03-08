---
name: ari-plan
description: Produce a locked implementation plan for an atomic task through three sequential sub-phases (design, code, docs), each with embedded QR gates. Use when the user explicitly invokes /ari-plan or passes a task ID as arguments.
disable-model-invocation: false
argument-hint: --task-id REQ-...
---

# ari-plan

When this skill activates, IMMEDIATELY invoke the workflow script:

```
python3 .ari/skills/ari-plan/scripts/plan.py --step 1 --task-id <task_id>
```

Extract `<task_id>` from `$ARGUMENTS`. Accept `--task-id REQ-...` or a bare `REQ-...` pattern.

Do NOT explore, analyze, or read files first. The script orchestrates the full 8-step workflow and generates step-by-step instructions as XML. Follow each step's `<current_action>` and then invoke the command in `<invoke_after>`.
