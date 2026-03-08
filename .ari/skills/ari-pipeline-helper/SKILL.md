---
name: ari-pipeline-helper
description: Design partner for building pipeline step skills. Researches reference repos, best practices, and importable patterns, then drafts skill files after collaborative discussion.
disable-model-invocation: false
argument-hint: <step-name>
---

# ari-pipeline-helper

Research-then-draft design partner for building pipeline step skills. Four phases: context loading, parallel research, collaborative discussion, and drafting.

Read `references/step-registry.md` and `references/repo-mapping.md` before starting — they provide fast lookup for step specs and relevant repos.

---

## 1. Context Loading

**Parse step name:** Extract `<step-name>` from `$ARGUMENTS`. If no argument given, ask: "Which pipeline step should we design? (e.g., ari-plan, ari-execute, ari-review)"

**Load step spec:**
1. Read `references/step-registry.md`. Find the section for `<step-name>`.
2. If the step is not in the registry, fail: "Step `<step-name>` not found in the pipeline registry. Available steps: ari-new, ari-define, ari-refine, ari-extend, ari-challenge, ari-decompose, ari-setup, ari-plan, ari-execute, ari-review, ari-document, ari-retro."
3. Extract: description, input, output, state in/out, connections, archetype hint.

**Check for existing implementation:**
1. Check if `.ari/skills/<step-name>/` exists.
2. If it exists, read its CLAUDE.md and SKILL.md. Note: we may be extending, not creating from scratch.
3. Record: `existing_implementation: true|false`

**Load adjacent steps:**
1. Identify the predecessor and successor steps from the connections field.
2. For each adjacent step that has an existing implementation in `.ari/skills/`, read its SKILL.md.
3. Extract interface patterns: how they handle input, produce output, manage state transitions.
4. If an adjacent step is not yet built, note it — the new skill should define clear interfaces for future neighbors.

**Identify research focus:**
1. Read `references/repo-mapping.md`. Look up the step's archetype in the Quick Lookup table.
2. Record: primary archetype, secondary archetype (if any), relevant repos.

**Present context summary:**
```
Pipeline Helper: <step-name>

Step: <description>
Archetype: <primary> (secondary: <secondary or "none">)
Position: <predecessor> → <step-name> → <successor>
State: <state_in> → <state_out>
Input: <input artifacts>
Output: <output artifacts>

Existing implementation: <yes (reading SKILL.md) | no>
Adjacent skills built: <list of built neighbors>
Research focus: <relevant repos from repo-mapping>

Proceeding to research phase...
```

---

## 2. Research (parallel subagents)

### 2a. Generate dispatch specification

Run the dispatch script:

```bash
python3 .ari/skills/ari-pipeline-helper/scripts/dispatch_research.py \
    --step "<step-name>" \
    --archetype "<primary archetype from repo-mapping>"
```

The script outputs XML with structured prompts for 4 subagents.

### 2b. Launch subagents

For each `<subagent>` in the dispatch output, launch a Task subagent using the `agent_type` specified:

| Subagent | Task Type | What it does |
|----------|-----------|-------------|
| **Reference Repo Explorer** | `Explore` | Searches relevant awesome-cc repos for patterns matching the step's function. Critically evaluates fit. |
| **Key Repo Deep-Diver** | `Explore` | Reads the single most relevant repo in depth. Extracts concrete patterns with file paths. |
| **Web Best Practices** | `general-purpose` | WebSearch for best practices related to the step's function. 3-5 searches, synthesizes findings. |
| **Existing Skills Scanner** | `Explore` | Scans built `.ari/skills/` for reusable patterns. Checks solatis/claude-config and other repos for importable skills. |

**Launch ALL 4 subagents in parallel** — use a single message with multiple Task tool calls. Do not arit for one before launching the next.

### 2c. Subagent failure handling

If **1 of 4** subagents fails: proceed with the 3 successful ones. Note the missing research perspective.

If **3 or more** fail: **stop**. Report: "Research phase failed — <N> of 4 subagents did not return results. Check repo paths and retry."

---

## 3. Discussion (mandatory human checkpoint)

Present a structured research summary. **Do NOT proceed to Phase 4 until the user explicitly confirms the approach.**

### 3a. Step Requirements

Summarize what the spec demands:
- Inputs, outputs, state transitions
- Connections to adjacent steps
- QR gates, iteration limits, escalation rules (from the full spec)
- Constraints unique to this step

### 3b. Reference Findings

Organize findings by source, with per-finding relevance assessment:
- "This pattern from [Repo X] fits because..."
- "This approach from [Repo Y] doesn't fit because..."
- Mark each finding: **adopt** | **adapt** | **skip**

### 3c. Skill Type Recommendation

Recommend one of four skill types, with rationale:

| Type | When appropriate |
|------|-----------------|
| **Free-form (Pattern A)** | Judgment-heavy, single-pass, adaptive. The AI needs freedom to reason. |
| **Workflow (Pattern B)** | Strict sequences, QR gates, branching. The AI must not drift from the process. |
| **Swarm A (Agent Team)** | Multiple expert personas collaborate. The step benefits from diverse viewpoints acting as a team. |
| **Swarm B (Subagents)** | Parallel diverse analysis. Independent perspectives merged by an orchestrator. |

Consider hybrid patterns (e.g., Pattern A with dispatch script, like ari-research).

Present the recommendation with:
- Why this type fits (connect to the step's nature)
- Why other types were ruled out
- If hybrid: what the script handles vs what the AI handles

### 3d. Importable Skills

List available skills from other repos that could be composed or adapted:
- What the skill does
- Import strategy: adapt (rewrite for our pipeline), compose (use as subagent), reference only
- Fit assessment

### 3e. Open Design Decisions

List questions that need user input before drafting:
- Ambiguities in the spec
- Trade-offs where the "right" answer depends on priorities
- Patterns where multiple valid approaches exist

### 3f. Wait for user

```
Ready to discuss. Please review the findings above and confirm:
1. Do you agree with the skill type recommendation?
2. Which reference patterns should we adopt?
3. Answers to the open design decisions above.
4. Any additional requirements or constraints?

When aligned, say "proceed to drafting" to enter Phase 4.
```

**This is a mandatory checkpoint.** Do not auto-proceed. Wait for explicit user confirmation.

---

## 4. Drafting

After user confirms the approach:

### 4a. Determine what to draft

Based on the confirmed skill type:

| Skill Type | Files to Draft |
|------------|---------------|
| **Free-form** | CLAUDE.md, SKILL.md, README.md |
| **Workflow** | CLAUDE.md, SKILL.md, README.md, scripts/<workflow>.py |
| **Swarm A** | CLAUDE.md, SKILL.md, README.md, agents/<persona>.md (one per team member) |
| **Swarm B** | CLAUDE.md, SKILL.md, README.md, agents/<subagent>.md (one per subagent) |
| **Hybrid** | CLAUDE.md, SKILL.md, README.md, scripts/<dispatch>.py [, agents/<name>.md] |

If the step needs templates, also draft template files for `.ari/templates/`.

### 4b. Draft conventions

Follow existing skill patterns:

- **CLAUDE.md** — Max 200 tokens. Nav table: File | What | When to read. Include agents/ or scripts/ rows if present.
- **SKILL.md** — YAML frontmatter (`name`, `description`, `disable-model-invocation: true`, `argument-hint`). Numbered phases. State validation. Artifact writing. State update. Tier 1 retro. Breadcrumb.
- **README.md** — Design rationale (why this type, why this structure). Edge cases. Failure modes. Non-obvious decisions. No duplication of SKILL.md instructions.
- **Scripts** — Follow `ari-research/scripts/dispatch_subagents.py` pattern: argparse, XML output, structured prompts, `_escape_xml` helper.
- **Agents** — Follow `ari-challenge/agents/` pattern: YAML frontmatter (`tools`, `model`, `memory`), adversarial or expert persona, structured evaluation dimensions, output format.

### 4c. Present drafts for review

Present **all** drafted files to the user before writing anything. Use this format for each file:

```
### <file-path>
<full file content>
```

Ask: "Review the drafts above. Should I write them, or do you want changes?"

### 4d. Write files

Only write files after the user approves. Create the skill directory if it doesn't exist:
```bash
mkdir -p .ari/skills/<step-name>/{scripts,agents,references}
```
(Only create subdirectories that are actually needed.)

After writing, update `.ari/CLAUDE.md` to include the new skill in the nav index.

---

## 5. Breadcrumb

```
Pipeline Helper complete: <step-name>

Skill type: <type>
Files created: <list>
Location: .ari/skills/<step-name>/

Next steps:
- Review the generated skill files
- Test with: /<step-name> [test-input]
- Iterate on SKILL.md based on testing results
- Run /ari-pipeline-helper <next-unbuilt-step> to continue building the pipeline
```
