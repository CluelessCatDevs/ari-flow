# workflow-skill-creator — Design Rationale

## Why scripts instead of free-form SKILL.md?

Free-form workflows drift. The agent explores first, skips steps, invents "better" approaches, and rationalizes shortcuts. Scripts enforce consistent behavior through structured XML output — each step has an explicit action and an explicit next command. The agent cannot skip ahead because it doesn't know what step 5 says until it runs the script with `--step 5`.

This is the core insight from the claude-config pattern: **the script is the authority, not the agent's judgment about what to do next.**

## Why XML output format?

- **Unambiguous**: `<current_action>` and `<invoke_after>` have clear boundaries. The agent knows exactly what to execute vs what to invoke next.
- **Auditable**: Each step's output is a structured record of what was instructed.
- **Composable**: Future tooling can parse and visualize workflow execution traces.

## Turn boundary isolation

Critical constraint discovered through debugging in claude-config: guidance from a prior turn (script output) is NOT re-read after a sub-agent returns. The agent acts on the fresh sub-agent output without referencing earlier instructions.

**Implication**: If a step spawns a sub-agent (e.g. for QR review), the sub-agent's output must embed any guidance the orchestrator needs to act on. You cannot rely on the prior step's `<invoke_after>` being remembered after the sub-agent returns.

## Why steps as data, not logic?

Steps defined as dicts (`STEPS = {1: {"title": ..., "actions": [...]}}`) make the workflow inspectable and modifiable without touching control flow. The step handler is a thin dispatcher — the actions list IS the visible knowledge the AI reads.

## Reference implementation

The pattern originates from [claude-config](https://github.com/solatis/claude-config). The shared workflow library lives at `.claude/skills/scripts/skills/lib/workflow/` in that repo. Skills in ari may use a standalone implementation or import from that library.
