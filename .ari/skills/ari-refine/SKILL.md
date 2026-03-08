---
name: ari-refine
description: Refine a classified request into expert-level specification language. Use when the user explicitly invokes /ari-refine or passes a request ID as arguments.
disable-model-invocation: false
argument-hint: [--request-id REQ-...]
---

# ari-refine

Elevate a classified request from raw user language to a precise, expert-level specification. This is the first skill in Loop1's Specification Loop.

## 1. Input handling

Extract the request ID from `$ARGUMENTS`. Accept `--request-id REQ-...` or a bare `REQ-...` pattern.

Read `.ari-artifacts/state/requests.json`.

If `.ari-artifacts/` doesn't exist, fail: "No pipeline state found. Run `/ari-new` to capture a request first."

Find the matching request entry. If not found, fail: "Request not found in pipeline state."

Validate the request status:
- `defined` — proceed (first pass)
- `challenged:revise` — proceed (revision pass)
- `new` — fail: "Request not yet classified. Run `/ari-define <request_id>` first."
- `refined`, `extended`, `challenged:pass`, or any later state — fail: "Already refined. Must go through `/ari-challenge` to re-enter refinement."

## 2. Mode detection

Determine the refinement mode:

**First pass** (status = `defined`):
- `iteration` = 1
- `prior_state` = `defined`

**Revision pass** (status = `challenged:revise`):
- `prior_state` = `challenged:revise`
- Read `.ari-artifacts/artifacts/<request_id>/retro-log.yaml` if it exists. Count entries where `skill: ari-refine`. Set `iteration` = count + 1.
- If `iteration` > 5, **stop**: "Refinement iteration limit reached (5). This request needs human review to resolve the challenge-refine cycle. Please review the challenge feedback in `challenge.md` and the current specification in `refined.md`, then either adjust manually or run `/ari-new` with a reframed request."

## 3. Read inputs

**Always read:**
- `.ari-artifacts/artifacts/<request_id>/request.md` — the raw user request
- `.ari-artifacts/artifacts/<request_id>/definition.md` — type and complexity classification. **Required.** If missing, fail: "Definition artifact not found. Run `/ari-define <request_id>` first. Type and complexity are required for calibrated refinement."

Parse `type` and `complexity` from `definition.md` frontmatter.

**On revision pass, also read:**
- `.ari-artifacts/artifacts/<request_id>/challenge.md` — challenge feedback to address. If missing, fail: "Pipeline integrity error: status is `challenged:revise` but `challenge.md` is missing."
- `.ari-artifacts/artifacts/<request_id>/refined.md` — prior refined specification to revise
- `.ari-artifacts/artifacts/<request_id>/extended.md` — prior extended specification (optional context). If present, use as **read-only context** to:
  - Avoid contradicting previously accepted `[EXT]` gaps
  - Understand the full specification context when addressing challenge feedback
  - Preserve assumptions that gap analysis validated
  Do NOT copy `[EXT]` content into `refined.md` — that blurs the refine/extend boundary. Extensions remain ari-extend's domain.
- `.ari-artifacts/artifacts/<request_id>/gaps-log.yaml` — prior gap history (optional context). If present, scan for `carried` and `new` entries from the most recent iteration to understand what gaps were previously accepted.

## 4. Core refinement

Refine the raw request into an expert-level specification guided by these principles:

1. **Preserve intent** — The user's original intent is sacrosanct. Never reinterpret what they asked for. When uncertain, state the assumption explicitly rather than silently reframing.

2. **Elevate precision** — Replace vague language with domain-specific terminology. "Make it faster" → "Reduce p95 latency below 200ms." "Better error handling" → "Surface actionable error messages with recovery paths."

3. **Clarify ambiguities** — Where the request is ambiguous, state assumptions explicitly. Mark them as assumptions so ari-extend and ari-challenge can verify.

4. **Structure logically** — Make implicit structure explicit. Group related requirements. Separate functional from non-functional. Order by dependency.

5. **Do NOT add scope** — This is ari-extend's job. Refinement clarifies what was asked, not what should have been asked. Do not add requirements the user didn't express or imply. If you spot a gap, do not fill it — ari-extend will find it.

6. **Scale to complexity** — Match output depth to the `complexity` from `definition.md`:
   - **Trivial/Small**: Be terse. A Trivial request refined into 6 detailed sections is worse than the raw request.
   - **Medium**: Moderate detail. Cover the essentials without exhaustive enumeration.
   - **Large/Epic**: Full treatment. Sub-structure sections, enumerate edge cases, specify constraints.

**On revision pass, additionally:**

1. **Process challenge feedback systematically.** Read the **Revision Guidance** section of `challenge.md` first — it contains prioritized, actionable feedback. Then review **Consolidated Issues** for full context.
   - Walk through each issue in severity order (critical → major → minor)
   - For each issue: decide whether to address it in `refined.md`, defer it to Out of Scope with rationale, or flag disagreement in Revision Notes
   - Do NOT skip issues silently — every consolidated issue must be acknowledged in Revision Notes

2. **Preserve unchallenged content.** Parts of the prior `refined.md` that were not challenged are preserved. Do not re-derive from scratch — iterate on the existing specification.

3. **Write Revision Notes.** Add a Revision Notes section documenting:
   - Each challenge point addressed, with a one-line summary of the change
   - Any challenge points deferred or disagreed with, and why
   - If `extended.md` or `gaps-log.yaml` are available: note any tensions between challenge feedback and previously accepted gaps, and how they were resolved

4. **Respect gap context.** When `extended.md` or `gaps-log.yaml` are available, treat them as awareness context:
   - If a challenge point conflicts with a previously accepted `[EXT]` gap, note the tension in Revision Notes and resolve explicitly
   - Do not silently revert decisions that ari-extend and the user already agreed on

## 5. Write refined.md

Write `.ari-artifacts/artifacts/<request_id>/refined.md` using the template from `.ari/templates/refined.md`.

Fill in the frontmatter:
- `id` — the request ID
- `request_id` — the request ID
- `created_at` — current ISO 8601 timestamp
- `status` — `refined`
- `type` — from definition.md
- `complexity` — from definition.md
- `iteration` — from step 2
- `prior_state` — from step 2

**Body sections scaled by complexity:**

**Trivial / Small:**
- Problem Statement
- Acceptance Criteria

**Medium:**
- Problem Statement
- Context & Constraints
- Acceptance Criteria
- Out of Scope
- Dependencies & Assumptions

**Large / Epic:**
- Problem Statement (with sub-structure)
- Context & Constraints
- Acceptance Criteria (enumerated, testable)
- Out of Scope (explicit boundaries)
- Dependencies & Assumptions
- Non-Functional Requirements

**Iteration 2+ (any complexity):**
- All applicable sections above, plus:
- Revision Notes (what changed, which challenge points were addressed, what was preserved)

## 6. State update

Read `.ari-artifacts/state/requests.json`, find the entry matching the request ID, and update:
- `status` → `"refined"`
- `updated_at` → current ISO 8601 timestamp

Write the updated file back.

## 7. Tier 1 retro

Append a YAML entry to `.ari-artifacts/artifacts/<request_id>/retro-log.yaml`. Create the file if it doesn't exist (start with an empty YAML list).

Budget: <500 tokens, <5 seconds. Use only session context — do not read additional files.

```yaml
- id: <uuid>
  timestamp: <ISO 8601>
  skill: ari-refine
  loop: loop1
  task_id: null
  duration_seconds: <estimated>
  status: <success|failure|partial>
  decomposition_depth: 0
  parent_item_id: null
  outcome_summary: "<max 2 sentences — what happened>"
  surprise: "<max 2 sentences — what deviated from expectation>"
  decisions_under_uncertainty:
    - "<judgment call 1>"
    - "<judgment call 2>"
  self_critique: "<max 2 sentences — did you skip, rush, or rationalize?>"
  tags:
    - "<tag>"
```

## 8. Breadcrumb

Report completion:

```
Refined <request_id> (iteration <N>, <type> / <complexity>).
Artifact: .ari-artifacts/artifacts/<request_id>/refined.md

Next: /ari-extend <request_id>
```
