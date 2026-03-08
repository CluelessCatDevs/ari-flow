# ari skill package

| Path | What | When to read |
|------|------|-------------|
| `skills/` | Individual skill directories | Invoking or modifying a skill |
| `skills/ari-new/` | Request capture skill | User wants to start a new request |
| `skills/ari-define/` | Request classification skill | User wants to classify a captured request |
| `skills/ari-refine/` | Request refinement skill | Refining a request to expert language |
| `skills/ari-extend/` | Specification gap-finding skill | Finding gaps in a refined specification |
| `skills/ari-challenge/` | Specification challenge skill | Challenging an extended spec for validity, feasibility, and vision alignment |
| `skills/ari-decompose/` | Request decomposition skill | Decomposing a challenged spec into atomic or compound sub-items |
| `skills/ari-setup/` | Worktree scaffolding skill | Setting up isolated git worktrees for atomic tasks (Loop1→Loop2 bridge) |
| `skills/ari-pre-plan/` | Dependency integration skill | Rebasing worktrees onto dependency branches (linear or fan-in integration) before planning |
| `skills/ari-plan/` | Implementation planning skill | Planning an atomic task through design→code→docs sub-phases with QR gates |
| `skills/ari-execute/` | Plan execution skill | Applying a locked implementation plan to code and docs with wave-based execution and QR gates |
| `skills/ari-review/` | Final acceptance review skill | Holistic review of executed task — pre-checks, spec compliance, code quality, docs quality with deterministic verdict |
| `skills/ari-document/` | Final documentation skill | Producing project docs, changelog, and task summary for a reviewed task (terminal Loop2 step) |
| `skills/ari-retro/` | Tier 2 retrospective and knowledge curation skill | Running Tier 2 retro after loop completions, or curating Layer 2/3 promotions |
| `skills/ari-research/` | Multi-source research skill | User wants to research a topic with web, YouTube, and local sources |
| `skills/ari-pipeline-helper/` | Pipeline step design partner | Building or extending a pipeline step skill (researches repos, recommends skill type, drafts files) |
| `skills/ari-cli-dispatch/` | External AI CLI wrapper (claude, codex, gemini) | Dispatching tasks to other AI coding agents |
| `skills/review-product-vision/` | Product vision parallel review (agent team) | Auditing product vision docs for consistency, structure, tech versions, and freshness |
| `skills/skill-creator/` | Skill creation guide | Creating or updating a skill that extends Claude's capabilities |
| `skills/workflow-skill-creator/` | Helper for creating Python workflow skills | Building a skill with script-driven step orchestration |
| `references/model-matrix.md` | Model assignment matrix for all skills and subagents | Choosing which model/CLI to use for a skill or subagent |
| `templates/` | Artifact templates | Creating or modifying artifact formats |
| `lib/workflow/` | Shared workflow infrastructure | format_step(), build_invoke(), QRState, deescalation — used by all workflow scripts |
| `backlog/deferred.md` | Deferred ideas and monitoring list | Reviewing parked design decisions during retros |
| `README.md` | Architecture and design decisions | Understanding package design |
