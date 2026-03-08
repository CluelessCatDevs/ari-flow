# ari-document — Design Rationale

## Why Free-form (Pattern A)

ari-document is judgment-heavy at every step: assessing what documentation exists, deciding what needs supplementing, generating content that captures intent rather than implementation. There are no embedded QR gate loops or mechanical sub-phases — the spec describes a single-pass "produce docs and mark completed" step with no backward loops.

A workflow script (Pattern B) would over-constrain the agent. Documentation scope varies per task: a trivial bug fix might only need a changelog entry, while a new feature needs README updates, CLAUDE.md entries, inline doc verification, and supplemental content. The agent must exercise judgment about scope at every phase.

Swarm patterns (A or B) were ruled out because documentation generation is sequential and interdependent — CLAUDE.md entries depend on what README sections exist, changelog entries summarize everything. Parallel generation would create consistency problems.

## Why Verify-and-Supplement

ari-plan's docs sub-phase plans documentation amendments. ari-execute applies them with QR gates. ari-review validates them. By the time ari-document runs, most project documentation should already exist.

Regenerating from scratch would duplicate ari-execute's work, risk inconsistency with already-reviewed content, and ignore QR feedback that shaped the docs. Instead, ari-document trusts the pipeline but verifies: checks that planned amendments were applied, scores coverage, and supplements gaps. Minimum intervention.

When no gaps are found (the expected common case), Phases 3a-3b complete quickly and the skill focuses on its unique outputs: documentation.md and changelog.

## Temporal Baseline Bifurcation

Two temporal rules apply:
- **Baseline docs** (CLAUDE.md, README.md, inline comments): Write as if the feature always existed. No "now supports X" or "newly added Y." This follows the convention from ari-execute's docs QR reviewer.
- **Changelog entries**: Explicitly temporal. Describe what changed, when, and why. This is the one place temporal language is correct.

## Changelog Format

Keep Changelog structure (Added/Changed/Fixed/Removed) with request ID linking. The definition type from ari-define maps naturally: Bug→Fixed, Feature→Added, Improvement→Changed, Documentation→Changed.

Request ID linking (`REQ-xxx`) provides traceability back through the full artifact chain. Any developer can follow the ID to request.md → definition.md → ... → review.md to understand the full history.

## Knowledge Artifacts Delegation

The spec says ari-document produces "knowledge artifacts." Process-level knowledge is delegated to ari-retro:
- **Tier 1** fires inline at the end of ari-document (Phase 8)
- **Tier 2** fires immediately after ari-document completes, with 5 parallel subagents

ari-document focuses on **project-facing** documentation (README, CLAUDE.md, changelog, task summary). ari-retro handles **process-facing** knowledge (what worked, what failed, patterns to extract).

## Edge Cases

**No gaps found:** Skip supplementation entirely. Most tasks should hit this path if ari-execute worked correctly.

**All amendments missing:** Indicates ari-execute's docs phase failed or was force-proceeded. ari-document generates what it can but flags this prominently in the breadcrumb and Tier 1 retro. Does not attempt full reconstruction — that's ari-execute's job.

**No CHANGELOG.md exists:** Creates one with standard Keep Changelog header. One-time bootstrap.

**No doc amendments were planned:** Some tasks (e.g., trivial bug fixes) may not have a docs sub-phase in the implementation plan. Skip Phase 3 entirely; proceed to documentation.md and changelog.

## Non-obvious Decisions

**Two state transitions in one skill.** ari-document sets `documented` after writing artifacts, then `completed` after committing. This matches the spec's two-step transition and provides a clear intermediate state.

**Lightweight confirmation, not QR gate.** The user sees what will be written but this isn't a QR gate with iteration loops. The task has already passed review. This is a courtesy check, not a quality gate.

**Commit message uses conventional format.** `docs(<request_id>): final documentation for <task_id>` — the `docs` type is appropriate since this commit contains only documentation changes.
