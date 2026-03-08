# ari-refine — Design Rationale

## Why Pattern A (no script)?

Refinement is pure judgment — there's no branching logic, no conditional tool invocation, no iteration that benefits from script orchestration. The agent reads inputs, applies principles, and writes a specification. A Python workflow wrapper would add complexity without adding control. Pattern A (instruction-based, high freedom) lets the LLM use its full reasoning capability on what is fundamentally a writing task.

## Why preserve intent over adding scope?

The most common specification failure mode is scope creep — the refiner "helpfully" adds requirements the user never asked for. This creates a specification that passes challenge review but doesn't match the user's actual need. ari-refine's strict no-add policy prevents this. Gap-finding is ari-extend's job, with its own dedicated process and user confirmation. Separating "clarify what was asked" from "identify what's missing" keeps each skill focused and auditable.

## Why scale output to complexity?

A Trivial request ("fix the typo in the README") refined into six detailed sections with sub-structure is worse than the raw request — it obscures a simple intent behind unnecessary formality. Conversely, an Epic request needs full treatment to be actionable. The complexity classification from ari-define is load-bearing: it tells ari-refine how much structure to impose. This prevents both over-engineering simple requests and under-specifying complex ones.

## Why require definition.md (no graceful degradation)?

Type and complexity are not optional context — they're calibration parameters. Without `type`, the refinement doesn't know whether to frame the spec as a bug report or a feature proposal. Without `complexity`, it doesn't know whether to produce two sections or six. Graceful degradation (defaulting to Medium/Feature) would produce generic output that defeats the purpose of the pipeline. Failing clearly and directing to `/ari-define` is better than producing a mediocre specification.

## Why track iterations via retro-log.yaml?

The challenge-refine cycle needs an iteration counter to enforce the limit (5). Two options: add an `iteration` field to `requests.json`, or count prior ari-refine entries in `retro-log.yaml`. The retro-log approach avoids schema bloat in requests.json (which is shared across all skills) and piggybacks on existing per-request infrastructure. The iteration count is a derived value — storing it would create a synchronization burden.

## Why iteration limit of 5?

An unbounded challenge-refine loop can spin indefinitely on edge cases where the challenge criteria and the refinement approach are misaligned. Five iterations is generous — most requests should converge in 1-2 passes. If five passes can't resolve it, the problem is likely in the request framing, not the specification quality. Human escalation breaks the loop with fresh perspective.

## Edge cases

- **Missing files** — `request.md` and `definition.md` are required; absence fails with a directive to the upstream skill. `challenge.md` is required on revision pass; absence is a pipeline integrity error (something set the status without producing the artifact).
- **Malformed frontmatter** — If `definition.md` frontmatter is missing `type` or `complexity`, fail with a clear message directing back to `/ari-define`. Do not guess defaults.
- **Iteration limit** — At iteration 5+, stop and escalate. Do not attempt a "best effort" pass — the loop has failed and needs human judgment.
- **Sub-item refinement** — Works identically to top-level refinement. The artifact path uses the sub-item's own ID. The retro-log entry uses the appropriate `decomposition_depth` and `parent_item_id`.
- **Large raw requests** — Some users paste entire documents as raw input. Refinement should distill, not reproduce. Focus on extracting the core intent and structuring it, even if this means the refined spec is shorter than the raw input.
- **Multi-intent requests** — If ari-define flagged secondary intents in its signals, refinement should note them in the spec but not expand them. ari-extend handles gap-filling; ari-decompose handles splitting.
