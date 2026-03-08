# ari-plan — Design Rationale

## Why Workflow (Pattern B)

Planning has strict sequential constraints (design before code, code before docs) and embedded QR loops that must not drift. A free-form skill would risk skipping sub-phases or losing QR state across iterations. The script enforces the sequence and tracks iteration state via CLI args.

## 8-Step Structure

```
1: LOAD → 2: DESIGN-WORK → 3: DESIGN-QR ─┐
                ↑                          │
                └──── (FAIL, iter < 5) ────┘
                                           │
           (PASS or force) ────────────────┘
                                           ↓
           4: CODE-WORK → 5: CODE-QR ─────┐
                ↑                          │
                └──── (FAIL, iter < 5) ────┘
                                           │
           (PASS or force) ────────────────┘
                                           ↓
           6: DOCS-WORK → 7: DOCS-QR ─────┐
                ↑                          │
                └──── (FAIL, iter < 5) ────┘
                                           │
           (PASS or force) ────────────────┘
                                           ↓
                        8: FINALIZE
```

## QR Mechanism: Subagent Reviewers

Each QR step dispatches a dedicated reviewer subagent (not self-critique). This avoids sycophancy — the worker and reviewer are separate agents with no shared conversational bias. The reviewer agent files live in `agents/` and define evaluation dimensions, severity calibration, and output format.

### Why Not Self-Critique

Self-critique (same agent reviews its own output) suffers from anchoring bias. The agent that wrote the design will rationalize its own decisions. A fresh subagent with only the artifact as input provides genuinely independent review.

### Adaptive Code QR

Design and docs use a single reviewer (few interdependent items). Code uses adaptive review:
- **5 or fewer file specs**: Single reviewer evaluates all specs holistically
- **More than 5 file specs**: Parallel reviewers with batched items, findings merged

This mirrors the solatis planner's approach where parallel decompose/verify was justified for large item counts.

## Progressive Severity Deescalation

Prevents infinite QR loops on diminishing-return issues:
- **Iterations 1-2**: Block on ALL severities (critical, major, minor, cosmetic)
- **Iteration 3**: Drop cosmetic (informational only)
- **Iteration 4+**: Block on critical ONLY (major, minor, cosmetic informational)
- **Iteration 5**: Force-proceed regardless

Deescalation rules are injected into reviewer prompts via `deescalation_rules()` from the shared lib.

## Complexity Concordance

QR reviewers include a complexity concordance check: does the observed planning effort match the classified complexity from `definition.md`? If a "trivial" task produces extensive design decisions, the reviewer flags potential underclassification. This surfaces issues without requiring phase-skipping logic.

## Strict Diff Pattern

Code specifications use a structured change format inspired by solatis/claude-config:
- Context lines serve as authoritative anchors (survive line-number drift)
- Line numbers are approximate hints, not exact targets
- Each change spec traces back to a design decision (intent coverage)
- Behavioral intent accompanies each change (what and why, not just where)

## Re-Entry from ari-review

When ari-review returns `reviewed:major`, step 1 detects the state and analyzes `review.md` to determine which sub-phases need rework. It routes directly to the appropriate work step rather than re-running all sub-phases.

## Intermediate State Saves

State updates at QR pass (plan-design:done, plan-code:done) enable crash recovery. If the session is interrupted, re-invoking ari-plan detects the intermediate state and resumes from the correct sub-phase.

## Decisions Not Made Here

See `.ari/backlog/deferred.md` for deferred ideas including:
- Full 4-step QR pattern (decompose → verify → route)
- Complexity-based sub-phase skipping
- Human checkpoint escalation on max QR iterations
