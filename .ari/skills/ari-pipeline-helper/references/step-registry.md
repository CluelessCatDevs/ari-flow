# Pipeline Step Registry

Condensed from `ari-flow-release.md`. For nuances and gate details, consult the full spec.

---

## Loop1 — Specification Loop (recursive, per item at every depth)

### ari-new
- **Description:** Captures a raw user request — typed text, pasted content, URL, or screenshot. Entry point to the pipeline.
- **Input:** User's natural language
- **Output:** `.ari-artifacts/artifacts/<request_id>/request.md` (YAML frontmatter + raw body)
- **State in:** (none — entry point) → **State out:** `new`
- **Connections:** → ari-define
- **Archetype hint:** Free-form. Simple capture and ID assignment.

### ari-define
- **Description:** Classifies the request by type (Bug, Feature, Improvement, Documentation, Other) and complexity (Trivial→Epic).
- **Input:** `request.md`
- **Output:** `definition.md` (YAML frontmatter with `type`, `complexity`, `rationale`)
- **State in:** `new` → **State out:** `defined`
- **Connections:** ari-new → **ari-define** → ari-refine
- **Archetype hint:** Free-form. Single-pass judgment with clear output structure.

### ari-refine
- **Description:** Rewrites the request in expert language. Improves precision, removes ambiguity, raises to domain-specific terminology.
- **Input:** `request.md` + `definition.md`
- **Output:** `refined.md`
- **State in:** `defined` (first pass) or `challenged:revise` (backward loop) → **State out:** `refined`
- **Connections:** ari-define → **ari-refine** → ari-extend | ← ari-challenge (on revise, max 5)
- **Archetype hint:** Free-form. Language transformation with domain expertise.

### ari-extend
- **Description:** Explores the request against the codebase and best practices to find gaps, underspecifications, and missing requirements.
- **Input:** `refined.md` + codebase + `knowledge/`
- **Output:** `extended.md`
- **State in:** `refined` → **State out:** `extended`
- **Connections:** ari-refine → **ari-extend** → ari-challenge
- **Archetype hint:** Swarm candidate. Benefits from multiple perspectives (engineering, product, UX) exploring gaps.

### ari-challenge
- **Description:** Adversarial review of the specification for validity, completeness, feasibility, and vision alignment. Three independent challengers produce a deterministic verdict.
- **Input:** `extended.md` + product vision
- **Output:** `challenge.md` (verdict: pass | revise | abort)
- **State in:** `extended` → **State out:** `challenged:pass` | `challenged:revise` | `challenged:abort`
- **Connections:** ari-extend → **ari-challenge** → ari-decompose (pass) | ari-refine (revise) | ABORTED (abort)
- **Archetype hint:** Swarm B (subagents). Three parallel challenger agents with deterministic verdict protocol.

### ari-decompose
- **Description:** Breaks a challenged specification into atomic tasks or compound sub-items. Compound sub-items re-enter Loop1 recursively.
- **Input:** `extended.md` + `challenge.md`
- **Output:** `plan.md` (DAG of tasks)
- **State in:** `challenged:pass` → **State out:** `decomposed:atomic` (→ Loop2) | `decomposed:compound` (→ Loop1 re-entry)
- **Connections:** ari-challenge → **ari-decompose** → Loop2 (atomic) | Loop1 re-entry (compound)
- **Escalation:** every 100 atomic tasks → `escalated:decompose` → human checkpoint
- **Archetype hint:** Free-form or Swarm B. Judgment-heavy decomposition that may benefit from diverse perspectives on granularity.

---

## Loop2 — Execution Loop (runs once per atomic task)

### ari-setup
- **Description:** Creates an isolated git worktree for an atomic task. Initializes artifact structure in the worktree.
- **Input:** Task from `plan.md`
- **Output:** Git worktree + `tasks/<task_id>/setup.md`
- **State in:** `decomposed:atomic` → **State out:** `setup`
- **Connections:** Loop1 graduation → **ari-setup** → ari-plan
- **Archetype hint:** Workflow. Strict mechanical sequence (create branch, create worktree, init files).

### ari-plan
- **Description:** Three sequential sub-phases (design → code → docs), each with embedded QR gates (max 5 iterations per sub-phase). Produces locked implementation plan.
- **Sub-phases:**
  - **Design:** Architecture decisions, approach, constraints, risks, rejected alternatives
  - **Code:** File-level change specs with behavioral intents traced to decisions
  - **Docs:** Documentation amendments — inline comments, module docs, README updates
- **Input:** Task definition + worktree
- **Output:** `tasks/<task_id>/implementation-plan.md`
- **State in:** `setup` → **State out:** `plan-design:done` → `plan-code:done` → `plan-docs:done`
- **Connections:** ari-setup → **ari-plan** → ari-execute | ← ari-review (on major)
- **Archetype hint:** Workflow. Strict three-sub-phase sequence with QR gate loops. Progressive severity deescalation.

### ari-execute
- **Description:** Applies the locked plan to actual files. Code and docs implementation each have their own QR gate (max 5 iterations). Wave-based dependency ordering.
- **Input:** `implementation-plan.md`
- **Output:** Code changes + `tasks/<task_id>/execution-log.md`
- **State in:** `plan-docs:done` (first pass) or `reviewed:minor` (re-execute) → **State out:** `executed`
- **Connections:** ari-plan → **ari-execute** → ari-review | ← ari-review (on minor)
- **Archetype hint:** Workflow. Strict plan application with embedded QR gates and wave ordering.

### ari-review
- **Description:** Holistic final acceptance review (distinct from embedded QR gates). Checks spec compliance, code quality, documentation quality. Produces deterministic verdict.
- **Input:** Diff + plan + acceptance criteria
- **Output:** `tasks/<task_id>/review.md` (verdict: pass | minor | major)
- **State in:** `executed` → **State out:** `reviewed:pass` | `reviewed:minor` | `reviewed:major`
- **Connections:** ari-execute → **ari-review** → ari-document (pass) | ari-execute (minor) | ari-plan (major)
- **Archetype hint:** Swarm B or Workflow. Multi-perspective review (code, docs, spec compliance) with deterministic verdict.

### ari-document
- **Description:** Produces final project documentation, changelog, knowledge artifacts. Marks the task as completed.
- **Input:** Approved code + all artifacts
- **Output:** Project docs + `tasks/<task_id>/documentation.md`
- **State in:** `reviewed:pass` → **State out:** `documented` → `completed`
- **Connections:** ari-review → **ari-document** → COMPLETED
- **Archetype hint:** Free-form or Workflow. Documentation generation with structured output requirements.

---

## Cross-Cutting

### ari-retro
- **Description:** Never invoked directly. Tier 1 runs inline after each skill (<500 tokens). Tier 2 runs after Loop1 passes and Loop2 tasks (5 parallel subagents, <4000 tokens). Captures knowledge for compounding.
- **Tier 1 Input:** Skill's own session context + prior retro-log entries
- **Tier 1 Output:** YAML entry appended to `retro-log.yaml`
- **Tier 2 Input:** All Tier 1 captures + all artifacts + `_index.json`
- **Tier 2 Output:** `.ari-artifacts/knowledge/<scope>/<YYYYMMDD>/retro.md` + updated `_index.json`
- **Archetype hint:** Swarm B (Tier 2). Five parallel subagents with single-writer orchestrator.
