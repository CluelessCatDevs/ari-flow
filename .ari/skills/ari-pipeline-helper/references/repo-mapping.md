# Reference Repo Mapping

Maps step archetypes to relevant reference repos for targeted research. Repos are located in `/Users/bobbelcher/Documents/GitHub/awesome-cc/`.

**Important:** Reference repos are non-authoritative. Patterns may look relevant but not fit the pipeline's state transition model. Always evaluate critically — "this pattern from X fits because..." or "this doesn't fit because...".

---

## Archetype → Repo Matrix

| Archetype | Relevant Repos | What to look for |
|-----------|---------------|-----------------|
| **Specification** (refine, extend) | Compound Engineering (`02-*/EveryInc--compound-engineering-plugin`), RIPER (`02-*/tony--claude-code-riper-5`) | Spec refinement patterns, gap analysis workflows, expert language transformation |
| **Challenge / Review** | Superpowers (`01-*/obra--superpowers`), OneRedOak Workflows (`02-*/OneRedOak--claude-code-workflows`) | Review checklists, multi-perspective validation, adversarial patterns, verdict protocols |
| **Decomposition** | Compound Engineering (`02-*/EveryInc--compound-engineering-plugin`), RIPER (`02-*/tony--claude-code-riper-5`) | Task breakdown strategies, DAG construction, atomic vs compound decisions |
| **Planning** | Compound Engineering (`02-*/EveryInc--compound-engineering-plugin`), Vercel Agent Skills (`01-*/vercel-labs--agent-skills`) | Architecture decision patterns, change spec formats, QR gate implementations |
| **Execution** | Compound Engineering (`02-*/EveryInc--compound-engineering-plugin`), Vercel Agent Skills (`01-*/vercel-labs--agent-skills`) | Implementation patterns, wave-based execution, code generation workflows |
| **Documentation** | Compound Engineering (`02-*/EveryInc--compound-engineering-plugin`) | Doc generation patterns, knowledge capture, changelog formats |
| **Retrospective** | Compound Engineering (`02-*/EveryInc--compound-engineering-plugin`), Superpowers (`01-*/obra--superpowers`) | Knowledge compounding, failure memory, self-improvement patterns |
| **Any** (all steps) | solatis/claude-config (`08-*/solatis--claude-config`) | Skill patterns (Deep Think, etc.), visible/invisible knowledge, workflow scripts |
| **UI-related** | Vercel Agent Browser (`01-*/vercel-labs--agent-browser`), Anthropic Frontend Design (external) | Browser-based testing, UI skill patterns, visual review |

---

## Repo Quick Reference

### Compound Engineering Plugin
- **Path:** `02-Workflows-and-Knowledge-Guides/EveryInc--compound-engineering-plugin`
- **Strength:** Full SDLC pipeline, knowledge compounding, documentation-first
- **Best for:** Planning, execution, documentation, retrospective patterns
- **Watch out:** Heavy abstraction layer — may not map cleanly to our state model

### Superpowers
- **Path:** `01-Agent-Skills/obra--superpowers`
- **Strength:** Diverse SDLC skills collection, failure memory patterns
- **Best for:** Review/challenge patterns, failure taxonomy, skill organization
- **Watch out:** Skills are independent, not pipeline-connected — no state transitions

### RIPER
- **Path:** `02-Workflows-and-Knowledge-Guides/tony--claude-code-riper-5`
- **Strength:** RIPER-based workflow (Research, Innovate, Plan, Execute, Review)
- **Best for:** Specification refinement, decomposition strategy inspiration
- **Watch out:** Different lifecycle model — phases don't map 1:1 to our steps

### OneRedOak Workflows
- **Path:** `02-Workflows-and-Knowledge-Guides/OneRedOak--claude-code-workflows`
- **Strength:** Automated review workflows (code, security, design)
- **Best for:** Review checklists, multi-file review patterns, security considerations
- **Watch out:** Review-focused only — limited applicability to other steps

### Vercel Agent Skills
- **Path:** `01-Agent-Skills/vercel-labs--agent-skills`
- **Strength:** Production-grade skill patterns, clean abstractions
- **Best for:** Planning and execution patterns, skill structure conventions
- **Watch out:** Different skill format — needs adaptation, not direct copy

### Vercel Agent Browser
- **Path:** `01-Agent-Skills/vercel-labs--agent-browser`
- **Strength:** Browser-based testing and visual review
- **Best for:** UI testing skills, visual regression, screenshot comparison
- **Watch out:** Only relevant for UI-related pipeline steps

### solatis/claude-config
- **Path:** `08-Tooling-Config-Managers/solatis--claude-config`
- **Strength:** Skill workflow scripts, Deep Think pattern, visible/invisible knowledge
- **Best for:** Script-driven orchestration patterns, any skill needing workflow structure
- **Watch out:** Configuration-oriented — skill patterns need reframing for pipeline use

### Anthropic Frontend Design (external)
- **URL:** `https://github.com/anthropics/skills/blob/main/skills/frontend-design/SKILL.md`
- **Best for:** Frontend-specific skill structure, design system patterns
- **Watch out:** Single skill, not a full repo — limited transferable patterns

---

## Step → Archetype Quick Lookup

| Step | Primary Archetype | Secondary |
|------|------------------|-----------|
| ari-new | — (entry point) | — |
| ari-define | Specification | — |
| ari-refine | Specification | — |
| ari-extend | Specification | Challenge/Review |
| ari-challenge | Challenge/Review | — |
| ari-decompose | Decomposition | Planning |
| ari-setup | Execution | — |
| ari-plan | Planning | Execution |
| ari-execute | Execution | — |
| ari-review | Challenge/Review | — |
| ari-document | Documentation | — |
| ari-retro | Retrospective | — |
