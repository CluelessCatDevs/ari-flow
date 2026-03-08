---
name: workflow-skill-creator
description: Create skills that use Python script-driven workflows. Use when building a new ari skill that needs multi-step orchestration, branching logic, iteration loops, or QR gates — where free-form instructions would drift.
disable-model-invocation: false
argument-hint: [skill-name]
---

# workflow-skill-creator

Create a ari skill that uses Python scripts to generate structured step instructions. The script IS the workflow — it outputs XML that tells the AI exactly what to do and what to invoke next.

**When to use script workflows vs pure SKILL.md:**
- Pure SKILL.md: Single-pass, high freedom, judgment-heavy (e.g. ari-new)
- Script workflow: Multi-step, strict sequence, branching/iteration, QR gates (e.g. ari-plan)

For the full architecture and code patterns, see [references/architecture.md](references/architecture.md) and [references/patterns.md](references/patterns.md). For phrasing, structure, and word choice best practices when writing step actions and system prompts, see [references/claude-opus-4.6-prompting-guide.md](references/claude-opus-4.6-prompting-guide.md).

## Creation process

### 1. Design the step graph

Map the workflow as a directed graph before writing code:

```
step 1 (gate) → step 2 (analyze) → step 3 (decide)
                                       ├─ pass → step 4 (output)
                                       └─ fail → step 2 (iterate, max 5)
```

Identify: linear sequences, mode branches, confidence-driven iteration loops, state-based routing.

### 2. Create the script

Place at: `.ari/skills/<skill-name>/scripts/<module>.py`

Define steps as data (STEPS dict), not logic. Each step has a `title`, `brief`, and `actions` list. Actions are the visible instructions the AI reads and follows.

The script:
- Accepts `--step N` (required) plus workflow-specific args (`--mode`, `--confidence`, `--iteration`)
- Outputs XML: `<step_header>`, `<current_action>`, `<invoke_after>`
- Each `<invoke_after>` contains the exact command for the next step

See [references/patterns.md](references/patterns.md) for step handler templates.

### 3. Create the three-file skill package

**SKILL.md** — Frontmatter + immediate invocation. The body should say "invoke the script IMMEDIATELY" and provide the exact command. Do not include the workflow steps in SKILL.md — the script generates those.

```yaml
---
name: <skill-name>
description: <what + when to use>
---
```

```markdown
When this skill activates, IMMEDIATELY invoke the script:

python3 .ari/skills/<skill-name>/scripts/<module>.py --step 1

Do NOT explore or analyze first. The script orchestrates the workflow.
```

**CLAUDE.md** — Nav index pointing to SKILL.md, README.md, and scripts/.

**README.md** — Invisible knowledge: architectural constraints, why steps are ordered this way, failure modes discovered during testing.

### 4. Test the workflow

Invoke the skill. Walk through every step path. Verify:
- Each step outputs valid XML with `<current_action>` and `<invoke_after>`
- Branching paths resolve correctly
- Iteration loops terminate (max iterations enforced)
- State transitions match the step graph from step 1
