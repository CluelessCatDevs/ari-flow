# ari-extend — Design Rationale

## Why Swarm B (subagents), not Swarm A (agent teams)?

The spec asks: "An llm (team?) explores the request... If team: What personas should be required? How much freedom should the ai have to create its own team?" Both Swarm patterns address this. The decisive question from the official docs: **do the workers need to communicate with each other?**

Gap-finding is embarrassingly parallel. Each perspective (codebase patterns, requirements completeness, non-functional concerns, prior knowledge) explores independently. The Codebase Explorer doesn't need to know what the Requirements Analyst found until consolidation. No mid-workflow coordination is needed.

Agent Teams shine when workers need to challenge each other — but ari-challenge is the dedicated adversarial step. Adding inter-agent debate in ari-extend duplicates ari-challenge's function and front-loads validation that should happen downstream.

Cross-referencing is the orchestrator's job. When the Codebase Explorer finds constraint X and the Requirements Analyst identifies gap Y, the main agent is better positioned to connect them — it sees all perspectives simultaneously. Subagent consolidation creates this natural synthesis point.

Additional factors favoring subagents:
- **Human checkpoint replaces debate.** Presenting gaps by severity for user acceptance provides the adversarial filter that Agent Team debate would provide — but with human judgment.
- **Stability.** Agent Teams require an experimental feature flag (`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1`) and Opus 4.6. Subagents are a stable, native feature.
- **Token efficiency.** Agent Teams use 3x+ tokens (each teammate is a separate Claude instance). For a read-only analysis task, the extra cost isn't justified.
- **Task profile.** Agent Teams are best for "complex work requiring discussion and collaboration." Gap-finding is read-only analysis with independent perspectives. The official docs call subagents ideal for "focused tasks where only the result matters."

**When would Swarm A become the right choice?** If ari-extend evolves to include mid-analysis validation (e.g., the Requirements Analyst immediately validates a gap against actual code before reporting), or if gap-finding requires iterative refinement where perspectives build on each other. Layer 2 knowledge promotion can flag this pattern if it emerges.

## Why not pure Pattern A (single agent, no subagents)?

A single agent doing all gap analysis sequentially works for small requests but has two problems at scale: (1) context window saturation — a Large/Epic spec plus full codebase exploration plus requirements analysis exceeds productive context; (2) perspective anchoring — a single agent that finds codebase constraints first will anchor on those and underweight non-functional concerns. Parallel subagents with dedicated perspectives produce more diverse and complete findings.

## Why scale team by complexity?

A Trivial request ("fix the typo in the README") doesn't need four subagents exploring security implications and architectural constraints. Conversely, an Epic request benefits from the full team because the gap surface area is large and the cost of missing a gap is high. Complexity from `definition.md` is the natural scaling signal — it's already computed and load-bearing.

| Complexity | Team | Rationale |
|------------|------|-----------|
| Trivial/Small | Single-pass (0 subagents) | Quick focused check, no overhead |
| Medium | Focused (2 subagents) | Codebase + Requirements cover the most common gap types |
| Large/Epic | Full (4 subagents) | Adds NFR and Knowledge perspectives for thorough coverage |

## Why mandatory human checkpoint?

Gap-finding inherently adds scope. Without human review, the pipeline would silently expand every request — even when the user intentionally kept the scope narrow. The checkpoint ensures:
1. The user sees what was found and controls what enters the spec
2. Minor gaps can be deferred without blocking the pipeline
3. The user can reject all gaps and still proceed (the spec transitions to `extended` with 0 accepted gaps)
4. Abort is always available — no state change, no artifact written

This is consistent with ari-research's mandatory human checkpoint on the research plan.

## Why integrated spec (extended.md) vs. separate gap document?

Two options: (a) write a separate `gaps.md` and keep `refined.md` unchanged, or (b) produce `extended.md` that is an enriched version of `refined.md` with gaps woven in.

Option (b) wins because ari-challenge needs a single document to validate. If gaps are in a separate file, the challenger must cross-reference two documents, increasing the chance of missed contradictions. An integrated spec with `[EXT]` markers gives ari-challenge one document to review while preserving traceability (any `[EXT]` line was added by ari-extend, not the user or ari-refine).

## Why fixed team roles, not dynamic/AI-chosen?

Fixed roles cover the canonical gap-finding dimensions (codebase reality, requirements completeness, non-functional concerns, prior knowledge) and are predictable and auditable. Dynamic team selection risks:
- **Anchoring bias** — The AI picks obvious perspectives and misses non-obvious ones
- **Scope creep** — Spawning 6 subagents for a Medium request
- **Non-reproducibility** — Different team compositions on the same input produce incomparable results

Domain-specific needs (e.g., "this request needs a database migration reviewer") can be addressed via Layer 2 knowledge promotion rather than dynamic team composition.

## Why vision discovery in ari-extend?

Gap analysis without product context finds technical gaps. Gap analysis with product context also finds *intent* gaps — cases where the spec is technically complete but misses what the product actually cares about. For example, a spec might handle error states correctly but ignore the product's principle of "never show raw error messages to end users."

The vision folder (`product-vision/`) is explored here and the summary is passed to subagents. This keeps the architecture clean: the orchestrator discovers vision once, subagents receive it as input, and findings can reference product intent without each subagent independently exploring the folder.

Vision is recorded in the `extended.md` frontmatter (`vision_available`) and retro log so downstream skills (especially ari-challenge) know whether vision-informed gap analysis occurred.

## Why not pass vision to all subagents equally?

The Requirements Analyst gets the vision summary because requirements gaps are most likely to surface vision misalignment. The Codebase Explorer and Knowledge Scout are looking at code and history — vision doesn't meaningfully change what they're searching for. The Non-Functional Reviewer operates on technical dimensions (security, performance, reliability) that are vision-independent. Keeping vision context focused avoids diluting subagent attention.

## Edge cases

- **No gaps found** — Possible for well-specified Trivial/Small requests. Proceed normally: `extended.md` is identical to `refined.md` (plus frontmatter changes and Extension Summary with 0 gaps). State still transitions to `extended`.
- **Subagent failure** — If a subagent times out or returns an error, note the coverage gap in the Extension Summary but proceed with available results. Do not re-dispatch — the human checkpoint will surface any concerns about incomplete analysis.
- **No knowledge base** — If `_index.json` doesn't exist or returns no matches, proceed without prior learnings. Knowledge is additive, not required.
- **User rejects all gaps** — Valid. The spec transitions to `extended` with 0 accepted gaps. The Extension Summary documents what was found and rejected, providing an audit trail for ari-challenge.
- **User aborts** — No state change, no artifact written. The request remains `refined` and can be re-extended later.
- **Sub-item extension** — Works identically to top-level extension. The artifact path uses the sub-item's own ID. The retro-log entry uses the appropriate `decomposition_depth` and `parent_item_id`.
- **Missing research.md** — Optional input. Its absence does not affect gap analysis — subagents work from the refined spec and codebase.
- **Extremely large refined specs** — For Large/Epic requests with long refined specs, subagent prompts include the full spec. This is intentional — subagents need complete context to find gaps. The Task tool handles context management.

## Failure modes

- **Anchor on first findings** — The main agent may anchor on the first subagent's results and underweight later subagents during consolidation. Mitigation: the consolidation step (5) processes all findings before deduplication, and the sort-by-severity ensures critical findings surface regardless of source order.
- **Gap inflation** — Subagents are incentivized to find gaps (that's their job) and may inflate minor observations into notable findings. Mitigation: the human checkpoint (step 6) filters inflated gaps, and the severity criteria in step 5c are specific enough to constrain over-rating.
- **Rationalized skip** — The main agent may skip subagent dispatch for Medium/Large requests to save time, rationalizing that "this request is straightforward." Mitigation: team sizing is deterministic based on complexity, not agent judgment.
- **False completion** — Marking a subagent's empty response as "no gaps found" when the subagent actually failed to explore. Mitigation: step 5a explicitly requires noting subagent failures in coverage.
- **Scope laundering** — Using gap-finding to smuggle in the agent's preferred additions rather than genuine gaps. Mitigation: the `[EXT]` markers make all extensions visible, and the human checkpoint provides a scope filter.
