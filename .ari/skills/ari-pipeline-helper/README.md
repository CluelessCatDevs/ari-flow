# ari-pipeline-helper — Design Rationale

## Why Pattern A with a dispatch script?

Building a pipeline step skill is inherently judgment-heavy. Every step has different characteristics — the research targets differ, the skill type decision requires reasoning about the step's nature, and the discussion phase must adapt to whatever the research reveals. This is the quintessential Pattern A (instruction-based) profile.

The dispatch script handles one mechanical step: generating structurally identical subagent prompts from a step name and archetype. Each subagent gets the same output format requirements, the same evaluation criteria, and the same token limits. Without the script, prompt drift across four subagents would be inevitable. This is the same hybrid pattern used by `ari-research` — the script handles the boring part, the AI handles the interesting part.

## Why 4 subagents (not more)?

The research scope is targeted, not open-ended. Each subagent has a clear, non-overlapping mandate:

1. **Reference Repo Explorer** — breadth across repos (finds patterns)
2. **Key Repo Deep-Diver** — depth in one repo (extracts implementation details)
3. **Web Best Practices** — external validation (prevents NIH syndrome)
4. **Existing Skills Scanner** — internal patterns (ensures consistency)

More subagents would add marginal value at significant context cost. Fewer would miss critical perspectives (e.g., dropping web research means no external validation; dropping the skills scanner means reinventing patterns that already exist).

## Why reference repos are non-authoritative

Reference repos provide inspiration, not blueprints. Common failure modes when treating them as authoritative:

- **Compound Engineering** has great knowledge compounding patterns, but its abstraction layer (plugins, hooks) doesn't map to our three-file skill convention. Adopting its patterns verbatim creates framework lock-in.
- **Superpowers** has excellent review checklists, but its skills are independent — they don't have state transitions between them. Copying a Superpowers skill into our pipeline without adding state management creates a broken step.
- **RIPER** uses a different lifecycle model (Research-Innovate-Plan-Execute-Review). Its phases don't map 1:1 to our steps. "Innovate" has no pipeline equivalent; our "Challenge" has no RIPER equivalent.

The critical evaluation in each subagent prompt ("fits because... / doesn't fit because...") is the defense against blind adoption.

## Skill type decision framework

The recommendation in Phase 3c uses this decision tree:

1. **Is the step a strict sequence with branching?** → Workflow (Pattern B)
   - Examples: ari-plan (3 sub-phases with QR gates), ari-execute (wave-based with QR gates)
   - The key signal is "QR gates" or "max N iterations" — these need script-enforced loops

2. **Does the step benefit from multiple independent perspectives?** → Swarm
   - **Swarm A (Agent Team):** If perspectives need to interact, debate, or build on each other
     - Example: ari-extend could use product/engineering/UX personas exploring gaps together
   - **Swarm B (Subagents):** If perspectives are independent and merged by an orchestrator
     - Example: ari-challenge uses 3 independent challengers merged by verdict protocol

3. **Is the step primarily judgment and reasoning?** → Free-form (Pattern A)
   - Examples: ari-refine (language transformation), ari-define (classification)
   - The key signal is "the AI needs freedom to adapt its approach based on the input"

4. **Does it need both freedom AND mechanical structure?** → Hybrid (Pattern A + dispatch script)
   - Example: ari-research (free-form research with script-generated subagent prompts)

Multiple types can be valid for the same step. The recommendation should explain why others were ruled out, not just why one was chosen.

## How "importable skills" work

Skills from other repos are never copied verbatim. Each pipeline step has unique state transitions, input/output contracts, and retro integration requirements that external skills don't account for.

Import strategies:

- **Adapt:** Rewrite the skill for our pipeline. Keep the core idea (e.g., Deep Think's pause-and-reason pattern), but reframe it with our frontmatter, state validation, artifact writing, and Tier 1 retro.
- **Compose:** Use the external skill as a subagent within our skill. The parent skill handles pipeline integration; the composed skill handles its specialized function.
- **Reference only:** The external skill's approach informs our design but isn't directly used. Common when the pattern is good but the implementation is too framework-specific.

## Edge cases

### Step already partially built
If `.ari/skills/<step-name>/` exists, Phase 1 loads the existing implementation. Phase 3 should frame findings as "how to improve/extend" rather than "how to build from scratch." Phase 4 should present diffs or additions, not replace existing files without discussion.

### Step has no relevant reference repos
Some steps (e.g., ari-new, a simple capture skill) may not have meaningful reference repos. The Reference Repo Explorer and Key Repo Deep-Diver will return weak findings. Phase 3 should acknowledge this: "Reference repos provide limited guidance for this step type. Relying on web best practices and existing skill patterns."

### All subagents return weak findings
If all 4 subagents return mostly "skip" or "doesn't fit" assessments, the step may be genuinely novel. Phase 3 should reframe: "No strong reference patterns found. Design will be based on spec requirements and existing skill conventions." This is not a failure — it means the pipeline's design is ahead of published patterns.

### Archetype mismatch
The step-registry's archetype hint is a starting point, not gospel. If research reveals the step's function maps better to a different archetype (e.g., the registry says "Free-form" but QR gates in the spec suggest "Workflow"), Phase 3 should flag the mismatch and recommend the more appropriate type.

### Multiple valid skill types
Some steps genuinely could be built as multiple types (e.g., ari-review could be Workflow or Swarm B). Phase 3 should present both options with trade-offs. The user decides — the helper advises but doesn't dictate.
