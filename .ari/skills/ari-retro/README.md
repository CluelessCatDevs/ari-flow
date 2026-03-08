# ari-retro — Design Rationale

## Why Swarm B (dedicated subagents), not other patterns?

Same decisive question as ari-challenge: **do the workers need to communicate with each other?**

The 5 analyzer perspectives (narrative, patterns, prior knowledge, failures, classification) are evaluating *different dimensions* of the same evidence. The Context Analyzer reconstructs what happened; the Prevention Strategist analyzes what went wrong — they don't need to debate, and mid-analysis communication would risk anchoring (if the Solution Extractor hears about a failure first, it may discount the same pattern as effective).

The orchestrator (SKILL.md Phase 6) sees all perspectives simultaneously and reconciles contradictions — that's where synthesis belongs.

**Why not a dispatch script?** Unlike ari-research where search queries are parameterized, the 5 analyzer personas are architecturally distinct with different evaluation frameworks. Individual agent files express this better than a Python script generating prompts from parameters.

## Why 5 subagents?

The spec defines 5 roles based on the Compound Engineering knowledge compounding model:

| Analyzer | Asks | Why separate |
|----------|------|-------------|
| Context Analyzer | What happened? | Narrative reconstruction requires reading artifacts end-to-end |
| Solution Extractor | What worked? | Positive pattern extraction is a different lens than failure analysis |
| Related Docs Finder | What do we already know? | Corpus search needs focused attention on _index.json and prior retros |
| Prevention Strategist | What went wrong and how do we prevent it? | Failure analysis with the 7-category taxonomy |
| Category Classifier | Where does this knowledge belong? | Routing to 3 layers requires assessing severity, tags, and target locations |

Merging any two (e.g., Solution Extractor + Prevention Strategist) would create a conflicted lens — the same agent would be asked to find both positive and negative patterns simultaneously, which degrades both.

## Why no hard token/time budgets?

The spec originally defined `<4000 tokens, <60 seconds` for Tier 2. This was dropped because:

1. **Unenforceable.** LLMs cannot reliably count their own tokens. Enforcement would require external monitoring that interrupts mid-analysis — producing truncated garbage instead of concise output.
2. **Premature.** No empirical data on actual Tier 2 costs until we run it.
3. **Counterproductive.** Budget pressure produces vague, compressed output — the opposite of what Tier 2 needs.

**Structural constraints replace budgets.** Each agent file defines a fixed output schema with sentence limits per section. The template shape constrains length without requiring token counting. If bloat becomes a real problem, a "retro quality" monitoring dimension can be added — tracked in the deferred backlog.

## Why write-order matters

Phase 7 (write retro.md) MUST complete before Phase 8 (update _index.json):
- **Missing index entry** → recoverable: re-scan knowledge/ directory and rebuild
- **Dangling index entry** → corrupts search: skills load a nonexistent file, fail silently or inject garbage into "Prior Learnings"

Same principle for curation: _promotions.md and _readme-updates.md are staging files. Actual SKILL.md and README.md modifications happen only through human-reviewed application.

## Why curation is a separate mode, not a separate skill

Curation is tightly coupled to the knowledge architecture that ari-retro owns. A separate `ari-retro-curate` skill would need to understand the same _index.json schema, the same retro.md structure, the same Layer 2/3 routing logic. Keeping it in the same SKILL.md with a mode switch (`--curate`) avoids duplication and ensures the curation logic evolves alongside the retro logic.

## Why scope auto-detection?

In V1 (manual pipeline), the user invokes `/ari-retro <request-id>` when prompted by a breadcrumb. The skill infers whether this is a Loop1 or Loop2 retro from the request's state. This avoids requiring the user to know which scope type applies — the breadcrumb says "run /ari-retro REQ-..." and the skill figures out the rest.

The `--task <task-id>` flag exists for disambiguation when a request has multiple completed tasks and the user wants to retro a specific one.

## `_index.json` schema rationale

The schema is designed as an **interface contract** between ari-retro (writer) and every other skill (reader at startup).

Fields serve the retrieval query `recency x severity x tag overlap`:
- `created_at` → recency scoring
- `severity` → severity scoring
- `tags` + `target_skills` → tag overlap scoring
- `summary` → injected context (skills load top 3 matching retros, inject max 1500 tokens as "Prior Learnings")
- `path` → for loading the full retro.md if deeper context is needed

The `effective_patterns` and `prevention_rules` arrays enable curation to scan the index without reading every retro.md file.

## Edge cases

- **First-ever Tier 2 retro** — No _index.json exists. Created in Phase 8. Related Docs Finder has nothing to search — returns "No prior knowledge." This is expected.
- **Aborted request retro** — Proceeds with Loop1 scope using whatever Tier 1 entries exist. Failure knowledge is the most valuable kind.
- **No Tier 1 entries** — Warns but proceeds. Subagents analyze artifacts directly. Findings will lack grounding in self-reported surprises/critiques.
- **1-2 subagent failures** — Proceeds with available analyzers. Missing perspectives noted in Methodology section.
- **3+ subagent failures** — Skill fails. Not enough perspectives for meaningful synthesis.
- **Multiple retros on same day** — Path includes scope_id, so `knowledge/<scope1>/20260220/retro.md` and `knowledge/<scope2>/20260220/retro.md` don't collide. Multiple retros for the same scope on the same day would overwrite — but that's intentional (re-running a retro replaces, doesn't accumulate).
- **Curation with no candidates** — Reports "no candidates meeting promotion thresholds" and exits cleanly.

## Failure modes

- **Low-quality Tier 1 propagation** — If Tier 1 captures are vague ("None" in surprise, generic self-critique), Tier 2 synthesis amplifies noise. Mitigation: Phase 4d quality-checks Tier 1 inputs and passes the assessment to all subagents, who should flag this in their findings.
- **Sycophantic analysis** — Subagents may produce formulaic findings without substance. Mitigation: each agent file includes anti-sycophancy instructions and requires grounding in specific Tier 1 entries or artifact references.
- **Corpus bloat over time** — _index.json grows indefinitely. No auto-pruning in V1. Mitigation: structural output constraints keep individual retros bounded; curation promotes recurring patterns to Layer 2/3, reducing reliance on Layer 1 search.
- **Stale prevention rules** — Layer 2 failure memories may become outdated as the codebase evolves. V1 has no staleness detection. Mitigation: deferred to backlog — add `last_matched` timestamp to _index.json entries and deprioritize unmatched rules.
- **Curation false positives** — Rules that appear in 3+ retros may still be wrong (consistent misdiagnosis). Mitigation: RED-GREEN validation is specified in the full pipeline spec but deferred in V1. Curation stages candidates for human review.
