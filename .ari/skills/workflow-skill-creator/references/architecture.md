# Script Workflow Architecture

## How it works

```
User invokes /skill-name
  → SKILL.md triggers
  → AI runs: python3 scripts/module.py --step 1
  → Script outputs XML with instructions + next command
  → AI executes <current_action>
  → AI runs the <invoke_after> command
  → Script outputs step 2...
  → Loop until workflow complete
```

The AI never sees the full workflow. It only sees one step at a time. This prevents skipping, reordering, or "improving" the sequence.

## XML output format

Each step produces three XML blocks:

```xml
<step_header script="skill-name" step="3">SKILL-NAME - Step Title</step_header>

<current_action>
Instructions the AI must follow for this step.
Multi-line. Can include structured frameworks, checklists, criteria.
These are VISIBLE to the AI — they ARE the prompt.
</current_action>

<invoke_after>
  <invoke cmd="python3 scripts/module.py --step 4 --mode full" />
</invoke_after>
```

### First-step XML mandate

Step 1 should include a format mandate that teaches the AI how to interpret the XML:

```xml
<xml_format_mandate>
CRITICAL: All script outputs use XML format. You MUST:

1. Execute the action in <current_action>
2. When complete, invoke the exact command in <invoke_after>
3. For branching <invoke_after>, choose based on outcome:
   - <if_pass>: Use when action succeeded
   - <if_fail>: Use when action failed
4. DO NOT modify commands. DO NOT skip steps.
</xml_format_mandate>
```

## Script structure

```python
#!/usr/bin/env python3
"""Skill workflow: <description>."""

import argparse
import sys

STEPS = {
    1: {
        "title": "Gate",
        "brief": "Validate input, establish scope",
        "actions": [
            "Validate that the input meets the following criteria:",
            "- Criterion A",
            "- Criterion B",
            "",
            "If validation fails, report what's missing and stop.",
        ],
    },
    2: {
        "title": "Analyze",
        "brief": "Core analysis step",
        "actions": [
            "Perform the analysis:",
            "- Part A: ...",
            "- Part B: ...",
        ],
    },
}

TOTAL_STEPS = len(STEPS)
MODULE = "scripts.module_name"


def format_step(step: int, args) -> str:
    """Format a step's XML output."""
    info = STEPS[step]
    parts = []

    # Header
    parts.append(
        f'<step_header script="skill-name" step="{step}">'
        f'SKILL-NAME - {info["title"]}</step_header>'
    )
    parts.append("")

    # XML mandate on first step
    if step == 1:
        parts.append(XML_MANDATE)
        parts.append("")

    # Actions
    actions_text = "\n".join(info["actions"])
    parts.append(f"<current_action>\n{actions_text}\n</current_action>")
    parts.append("")

    # Next step
    next_step = step + 1
    if next_step <= TOTAL_STEPS:
        cmd = f"python3 -m {MODULE} --step {next_step}"
        parts.append(f'<invoke_after>\n  <invoke cmd="{cmd}" />\n</invoke_after>')
    else:
        parts.append("WORKFLOW COMPLETE - Present results to user.")

    return "\n".join(parts)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--step", type=int, required=True)
    args = parser.parse_args()

    if args.step not in STEPS:
        print(f"ERROR: Invalid step {args.step}. Valid: {list(STEPS.keys())}")
        sys.exit(1)

    print(format_step(args.step, args))


if __name__ == "__main__":
    main()
```

## SKILL.md integration

The SKILL.md body is minimal — it just fires the script:

```yaml
---
name: my-workflow
description: <what it does + when to trigger>
---
```

```markdown
When this skill activates, IMMEDIATELY invoke:

python3 .ari/skills/my-workflow/scripts/workflow.py --step 1

Do NOT explore or analyze first. The script orchestrates the workflow.
```

The SKILL.md does NOT contain step instructions. The script generates those dynamically.
