# ari-challenge — Design Rationale

## Why Swarm B (dedicated subagents), not Swarm A (agent teams)?

The decisive question from the docs: **do the workers need to communicate with each other?**

At first glance, challenge seems like a natural fit for Swarm A — adversarial reviewers debating each other. But the three challenge perspectives (product, engineering, specification quality) are evaluating *different dimensions*. The product challenger asks "should we?" while the engineering challenger asks "can we?" — they don't need to debate because they're not competing on the same claims.

What matters is whether their *verdicts* conflict, and that's the orchestrator's synthesis job (step 5). The orchestrator sees all three perspectives simultaneously and can document disagreements without forcing premature resolution. Mid-challenge debate would risk anchoring — if the engineering challenger hears the product challenger's concerns first, it may unconsciously bias its feasibility assessment.

Additional factors:
- **Stability.** Agent Teams require `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` and Opus 4.6. Subagents are stable and native.
- **Token efficiency.** Three parallel subagents are cheaper than three Agent Team members with ongoing conversation.
- **Determinism.** The verdict protocol (ABORT > REVISE > PASS) is deterministic. Debate doesn't change the protocol — it only risks muddying individual verdicts.

**When would Swarm A become right?** If challengers needed iterative back-and-forth — e.g., the engineering challenger saying "that product concern is moot because the architecture already handles it." But this refinement is better done in subsequent `/ari-refine` iterations where the full challenge artifact informs revision.

## Why dedicated agent files, not inline prompts?

Each challenger is a `.md` file in `agents/` with frontmatter (tools, model, memory) and a system prompt body. This is better than inline Task prompts because:

1. **Memory.** Agent files with `memory: project` accumulate project-specific knowledge across runs — the engineering challenger learns the tech stack, the product challenger learns the product vision, the specification challenger learns common spec patterns.
2. **Tool scoping.** The engineering challenger gets Bash access for codebase exploration; others don't. This is declared in frontmatter, not negotiated per-invocation.
3. **Reusability.** Agent files can be invoked by other skills or manually. The product challenger could be reused by a future `ari-validate` skill.
4. **Auditability.** Each challenger's instructions are in a single file, reviewable and versionable.

## Why three challengers, not more?

Three covers the canonical challenge dimensions cleanly:

| Challenger | Asks | Covers |
|------------|------|--------|
| Product | Should we build this? | Vision alignment, value proposition, user impact, strategic fit, opportunity cost |
| Engineering | Can we build this? | Technical feasibility, codebase fit, risk, dependencies, estimation sanity |
| Specification | Is this well-specified? | Completeness, clarity, consistency, testability, scope boundaries |

Adding more challengers (security, performance, UX) would increase cost and consolidation complexity without proportional coverage gains — those concerns are already embedded within the three perspectives (security lives in engineering, UX lives in product, performance lives in both).

## Why the orchestrator discovers vision, not the product challenger?

Three reasons:
1. **Consistency.** All challengers see the same vision summary. If the product challenger discovered its own vision, it might find different documents than what the orchestrator would reference in the artifact's Vision Context section.
2. **Efficiency.** Vision discovery happens once, not three times.
3. **Auditability.** The vision source is recorded in the artifact frontmatter, traceable to specific documents.

## Why deterministic verdict protocol?

The protocol (ABORT > REVISE > PASS) removes judgment from verdict synthesis:
- Any ABORT → abort (one fatal flaw is enough)
- Any REVISE (no abort) → revise (one significant concern is enough)
- Unanimous PASS → pass (all perspectives must agree)

This is intentionally conservative. A product PASS + engineering REVISE + specification PASS still produces REVISE. The alternative — weighting or voting — introduces ambiguity about whose judgment matters more, which is a human decision, not an AI one.

## Why sonnet for all challengers?

Challengers need good judgment and reasoning but not Opus-level depth. They're reading specs and codebase, not generating novel solutions. Sonnet provides:
- Strong analytical reasoning for finding issues
- Good calibration on severity assessment
- Lower cost per challenger (3x sonnet < 1x opus for comparable coverage)
- Fast enough for parallel dispatch without timeout concerns

If a project consistently finds that challengers miss subtle issues, upgrading individual challengers to opus is a one-line frontmatter change.

## Why `product-vision/` folder as the primary vision source?

The original vision discovery looked for individual files (`PRODUCT.md`, `VISION.md`, `PRD*`). The `product-vision/` folder supersedes these as the canonical location because:

1. **Freeform by design.** A founder's product thinking doesn't fit a single file. The folder holds whatever they throw in — notes, competitive analyses, user stories, strategic memos, even images. No schema, no format constraints.
2. **Discoverable.** A single folder name (`product-vision/`) is easier for agents to find than guessing which combination of root-level files contains vision.
3. **Separation of concerns.** `README.md` and `CLAUDE.md` serve other purposes (developer onboarding, agent configuration). Conflating them with product vision dilutes both.

The individual-file fallback remains for projects that haven't adopted the folder convention. The fallback chain is: `product-vision/` → individual files → package metadata → deduced.

## Edge cases

- **No vision documents found** — Product challenger downgrades vision-dependent dimensions (Vision Alignment, Strategic Fit) to informational-only. It can still assess Value Proposition and User Impact independently.
- **1 subagent failure** — Proceed with 2. Note the missing perspective in Methodology. The deterministic protocol still applies to the 2 available verdicts.
- **2+ subagent failures** — Fail the skill. Two missing perspectives means the challenge is not meaningful.
- **Iteration limit (5)** — Stop with human escalation. Same pattern as ari-refine. Five challenge-refine cycles without convergence suggests the request itself needs rethinking.
- **Trivial requests** — Lighter scrutiny via complexity calibration in each challenger's instructions. Product skips Opportunity Cost, Engineering skips Dependency Analysis.
- **Abort path** — Human confirmation required. The breadcrumb explains the override option (manually reset status) for cases where the human disagrees with the abort verdict.
- **Sub-item challenge** — Works identically. Artifact path uses the sub-item's ID. Vision discovery runs against the same project root.
- **Memory vs retro** — Agent memory captures project-level patterns (architecture, vision, spec habits) across all requests. Retro captures per-request learnings. Different scopes, complementary purposes.

## Failure modes

- **Sycophantic challengers** — Despite anti-sycophancy instructions, challengers may default to PASS with minor nits. Mitigation: strong adversarial framing ("assume the spec is wrong until proven right"), structured output format that makes empty Critical/Major sections conspicuous, and complexity-calibrated depth expectations.
- **False ABORT** — A challenger may ABORT on a concern that's actually addressable through revision. Mitigation: ABORT criteria are specific and extreme ("requires nonexistent technology", "spec contradicts product vision", "so contradictory revision cannot salvage"). The human override path exists for false positives.
- **Consolidation anchoring** — The orchestrator may anchor on the first challenger's results during synthesis. Mitigation: all three responses are collected before synthesis begins (parallel dispatch), and the deterministic protocol removes verdict judgment.
- **Vision hallucination** — The orchestrator may synthesize a vision from documents that don't actually express product vision. Mitigation: explicit fallback chain with `vision_source` tracking, and `vision_available: false` when no explicit vision docs exist.
