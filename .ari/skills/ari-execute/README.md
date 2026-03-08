# ari-execute — Design Rationale

## Why Workflow (Pattern B)

Execution has strict sequential constraints (code before docs, wave ordering, QR gates) and embedded iteration loops. A free-form skill would risk skipping verification, reordering waves, or losing QR state. The script enforces the sequence and tracks iteration state via CLI args.

## Orchestrator Pattern

Unlike ari-plan where the main agent does the work and subagents review, ari-execute uses a full orchestrator pattern: the main agent orchestrates, subagents execute.

**Rationale:** Context hygiene. When applying a 15-file plan across 3 waves, the main agent's context would accumulate all file contents, diffs, and verification results — degrading quality on later files. By dispatching executor subagents per wave batch, each subagent gets a clean context with only its relevant file specs.

**Trade-off accepted:** Subagent overhead per wave batch. This is justified because:
1. The pipeline will run fully autonomous — accuracy matters more than speed
2. Each subagent produces a clean, parseable result (applied/failed per file)
3. Failure isolation — one subagent failing doesn't corrupt the orchestrator

## Wave-Based Execution

The implementation plan provides wave annotations. Waves are dependency-ordered: Wave 1 must complete before Wave 2 starts (Wave 2 files may depend on Wave 1 changes). Within a wave, files are independent and execute in parallel via batched subagents.

**Wave source:** Implementation-plan.md (annotated by ari-plan). ari-execute does not compute waves — it reads them. This keeps the execution step mechanical and predictable.

**Git checkpoints:** Before each wave, a checkpoint commit is created. If any file in a wave fails, the wave can be rolled back to the checkpoint. This prevents inconsistent intermediate states.

## Reconciliation (Crash Recovery)

If execution is interrupted (network outage, session crash), the task's state will be `executing`. On re-invocation, the LOAD step detects this and routes to RECONCILE.

Reconciliation uses a hybrid approach:
1. **Git-diff pass:** Quickly classifies files as `applied` (in diff, matches plan) or `pending` (not in diff)
2. **Subagent verification:** For ambiguous cases (partial application, slight deviations), dispatches subagents to verify semantically

This avoids re-executing already-applied changes, which could corrupt the codebase.

## Adaptive QR (2-step vs 3-step)

- **≤3 file specs:** Single reviewer subagent evaluates all specs (2-step: work → review → route)
- **>3 file specs:** Decompose verification items, then dispatch parallel reviewers (3-step: decompose → verify → route)

The threshold is set at 3 (lower than ari-plan's 5) because execution QR checks fidelity against a locked plan — more items to verify per file (diff match, intent match, integration, completeness).

## Execution QR vs Planning QR

ari-plan's QR reviewers ask: "Is this plan good?" ari-execute's QR reviewers ask: "Was this plan applied correctly?" Different evaluation dimensions:

| Dimension | Plan QR | Execution QR |
|-----------|---------|-------------|
| Primary check | Quality of decisions/specs | Fidelity to locked spec |
| Diff review | Are context lines realistic? | Did the diff apply correctly? |
| Intent check | Is the intent well-stated? | Does the code achieve the intent? |
| Integration | Will these changes work together? | Do the applied changes work together? |

This is why ari-execute has its own reviewer agents rather than reusing ari-plan's.

## Re-entry from ari-review

When ari-review returns `reviewed:minor`, ari-execute re-enters in fix mode. Rather than surgical per-file targeting (complex mapping logic), it runs full execution with reconciliation — the reconciliation step identifies which files are already correct and which need rework. This reuses the reconciliation machinery and is more reliable than custom re-entry logic.

## State Transitions

Intermediate states enable crash recovery:
- `plan-docs:done` → `executing` (set at CODE-EXECUTE start)
- `executing` → `code-applied` (set when CODE-QR passes)
- `code-applied` → `executed` (set at FINALIZE)

## QR Findings Persistence

QR findings are written to files (`code-qr-findings.md`, `docs-qr-findings.md`) rather than relying on conversation context. This enables:
- Crash recovery between QR and fix steps
- Clean interface for fix-mode executors
- Audit trail of QR iterations
Files are deleted when QR passes.

## Dependency: Plan Wave Annotations

ari-execute requires the implementation-plan.md to include wave assignments per file spec. This is a change to ari-plan's output format — the file spec table needs a `Wave` column. Without wave annotations, ari-execute falls back to sequential file-by-file execution (no parallelism).

## Decisions Not Made Here

- Parallel subagent count limits (how many simultaneous subagents per wave)
- Hook-based deterministic checks (linter/compiler hooks at the Claude Code level)
- Complexity-based QR threshold tuning (adaptive threshold based on task complexity)
