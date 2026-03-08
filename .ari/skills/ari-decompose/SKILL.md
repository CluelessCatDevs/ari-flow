---
name: ari-decompose
description: Evaluate a challenged specification and decide if it is atomic (graduates to Loop2) or compound (sub-items re-enter Loop1). Use when the user explicitly invokes /ari-decompose or passes a request ID as arguments.
disable-model-invocation: false
argument-hint: --request-id REQ-...
---

# ari-decompose

When this skill activates, IMMEDIATELY invoke the workflow script:

```
python3 .ari/skills/ari-decompose/scripts/decompose.py --step 1 --request-id <request_id>
```

Extract `<request_id>` from `$ARGUMENTS`. Accept `--request-id REQ-...` or a bare `REQ-...` pattern.

Do NOT explore, analyze, or read files first. The script orchestrates the full 6-step workflow and generates step-by-step instructions as XML. Follow each step's `<current_action>` and then invoke the command in `<invoke_after>`.
