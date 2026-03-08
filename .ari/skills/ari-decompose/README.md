# ari-decompose — Design Rationale

## Purpose

Evaluate a specification that has passed the challenge gate (`challenged:pass`) and determine whether it is:
- **Atomic** — implementable as a single unit; graduates to Loop2 (setup → plan → execute → review → document)
- **Compound** — needs breakdown into sub-items; each sub-item re-enters Loop1 (refine → extend → challenge → decompose)

This is the final skill in Loop1's Specification Loop, sitting after ari-challenge and before Loop2 entry.

## Why Pattern B (workflow script)?

Decomposition involves multi-agent deliberation, conditional routing (atomic vs compound paths), structured DAG output, and a mandatory human checkpoint. These are exactly the cases where script orchestration prevents drift:

- **Conditional routing**: The ATOMIC path skips steps 4-5 entirely. Script handles this via `--verdict` argument and branching `<invoke_after>`.
- **Multi-agent dispatch**: Step 2 dispatches 3 subagents in parallel. Script ensures identical prompt structure.
- **Structured output**: DAG construction and wave computation are algorithmic — delegated to `dag.py`.
- **Turn boundary isolation**: Subagent outputs from step 2 need to flow into step 3's vote evaluation. Pattern B's step-by-step execution prevents this context from being lost.

Free-form (Pattern A) would risk skipping the human checkpoint, conflating the vote evaluation with decomposition, or producing inconsistent sub-item IDs.

## Why Swarm B (subagents), not Swarm A (Agent Teams)?

Same rationale as ari-extend:
- **Independent evaluation** — Each perspective (PM, UX, Dev) analyzes independently. No mid-workflow coordination needed.
- **Conservative voting** — Any COMPOUND vote triggers decomposition. This replaces inter-agent debate with a simple OR-gate.
- **Token efficiency** — Agent Teams use 3x+ tokens for the coordination overhead.
- **Stability** — Subagents are well-established; Agent Teams require experimental flags.

When Swarm A becomes the right choice: if decomposition needs iterative negotiation between perspectives (e.g., PM wants 3 sub-items but Dev argues 5), Agent Teams would enable that debate. For V1, the conservative OR-gate is sufficient.

## Why conservative voting (any COMPOUND triggers breakdown)?

Under-decomposition is harder to recover from than over-decomposition:
- **Under-decomposition**: Discovered mid-Loop2 that a "task" is actually 3 tasks → wasted planning, wasted execution, re-entry into Loop1 from a later stage.
- **Over-decomposition**: A sub-item turns out to be trivially small → it breezes through Loop1 quickly and the overhead is minimal (a few extra artifacts).

The conservative threshold biases toward safety. Tier 2 retros can identify if decomposition is too aggressive and adjust the agent prompts over time.

## Why ari-decompose doesn't recurse internally?

The earlier implementation (ari-flow) tried to recurse within the skill itself (steps 4 + 5 RECURSE). The current spec's model is better:

1. **Each sub-item gets its own Loop1 pass.** This means each sub-item benefits from its own refine → extend → challenge cycle, catching issues that decomposition alone would miss.
2. **Intra-request compounding.** Tier 2 retros from decomposition pass N are available when pass N+1 begins. Each recursion depth gets smarter.
3. **Simpler skill.** ari-decompose only needs to handle one level of decomposition. The pipeline handles recursion.
4. **Natural human checkpoints.** Each sub-item's challenge gate gives humans visibility into the evolving decomposition.

## Decomposition level

Each sub-item should be a **logical unit of work** that:
1. Can be specified independently (will go through its own Loop1)
2. Has clear boundaries and acceptance criteria
3. Is at most "Medium" complexity (Large/Epic sub-items get decomposed again)
4. Can be tested and delivered independently

This means:
- A Medium request → 2-5 sub-items (feature-level)
- A Large request → 3-10 sub-items (user story-level)
- An Epic request → 5-20 sub-items (task-level)

The granularity targets are guidelines, not hard limits. The agents evaluate based on the actual request content.

## Escalation at 100 tasks

The 100-task checkpoint is NOT a hard cap. If a request demands 10,000 decompositions, it gets them. The threshold exists to give humans periodic visibility into total scope:

- Counted across ALL requests (not per-request)
- Checked in step 5 (VALIDATE) after sub-items are created
- Triggers `escalated:decompose` state — human must approve before sub-items proceed
- After approval, sub-items continue normally through Loop1

## Human checkpoint design

Step 4 includes a mandatory human checkpoint before proceeding. Unlike ari-extend's gap acceptance (which adds to an existing spec), decomposition is **structural** — wrong boundaries mean wasted work across ALL sub-items. The checkpoint lets users:

- **Accept** — proceed with the proposed decomposition
- **Revise** — provide feedback to adjust boundaries, merge/split sub-items
- **Abort** — stop decomposition, request stays at `challenged:pass`

## Sub-item ID format

`REQ-YYYYMMDD-NNN-D<depth>-<parent_NN>-<seq_NN>-<slug>`

- The parent request's date and sequence are preserved (traceability)
- `D<depth>` encodes recursion depth (D1, D2, D3, ...)
- `<parent_NN>` encodes parent's position in its own parent's children
- `<seq_NN>` encodes this item's position among siblings
- `<slug>` is AI-derived for human readability

Example lineage:
```
REQ-20260218-001-auth-flow              (original)
  REQ-20260218-001-D1-01-01-user-login  (depth 1, item 1)
  REQ-20260218-001-D1-01-02-session-mgmt (depth 1, item 2)
    REQ-20260218-001-D2-02-01-token-store (depth 2, parent=item 02, seq 1)
    REQ-20260218-001-D2-02-02-refresh-flow (depth 2, parent=item 02, seq 2)
```

## DAG construction

The `dag.py` utility:
1. Scans sub-item directories (matching `D<depth>` pattern)
2. Reads `depends_on` from each request.md frontmatter
3. Builds an adjacency list (sibling-only edges)
4. Computes execution waves via topological sort
5. Detects cycles (raises ValueError)

Wave ordering determines Loop1 processing priority: items in wave 1 can be refined in parallel, wave 2 arits for wave 1 to complete, etc.

## Failure Memories

_(Empty — populated by Tier 2 retro curation after real usage)_

## Rationalization Guardrails

_(Empty — populated by Tier 2 retro curation after real usage)_
