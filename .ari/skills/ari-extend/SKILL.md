---
name: ari-extend
description: Find gaps in a refined specification and enrich it with missing requirements, edge cases, constraints, and non-functional concerns. Use when the user explicitly invokes /ari-extend or passes a request ID as arguments.
disable-model-invocation: false
argument-hint: [--request-id REQ-...]
---

# ari-extend

Explore a refined specification to discover missing requirements, underspecified behaviors, edge cases, constraints, and non-functional gaps. This is the second skill in Loop1's Specification Loop, sitting between ari-refine and ari-challenge.

**State transition:** `refined` → `extended`

---

## 1. Input handling

Extract the request ID from `$ARGUMENTS`. Accept `--request-id REQ-...` or a bare `REQ-...` pattern.

Read `.ari-artifacts/state/requests.json`.

If `.ari-artifacts/` doesn't exist, fail: "No pipeline state found. Run `/ari-new` to capture a request first."

Find the matching request entry. If not found, fail: "Request not found in pipeline state."

Validate the request status:
- `refined` — proceed
- `new` — fail: "Request not yet classified. Run `/ari-define <request_id>` first."
- `defined` — fail: "Request not yet refined. Run `/ari-refine <request_id>` first."
- `extended`, `challenged:pass`, `challenged:revise`, or any later state — fail: "Already extended. Run `/ari-challenge <request_id>` to proceed."

---

## 2. Read inputs

**Required — always read:**
- `.ari-artifacts/artifacts/<request_id>/request.md` — the raw user request
- `.ari-artifacts/artifacts/<request_id>/definition.md` — type and complexity classification. If missing, fail: "Definition artifact not found. Run `/ari-define <request_id>` first."
- `.ari-artifacts/artifacts/<request_id>/refined.md` — the refined specification. If missing, fail: "Refined artifact not found. Run `/ari-refine <request_id>` first."

Parse `type` and `complexity` from `definition.md` frontmatter.

**Optional — read if present:**
- `.ari-artifacts/artifacts/<request_id>/research.md` — prior research that may inform gap analysis
- `.ari-artifacts/artifacts/<request_id>/extended.md` — prior extended specification from a previous iteration. If present, extract all `[EXT]`-marked items and their accepted/rejected status from the Extension Summary.
- `.ari-artifacts/artifacts/<request_id>/gaps-log.yaml` — append-only gap history. If present, load the most recent iteration's entries to understand what was previously found, accepted, and resolved.

---

## 3. Vision discovery (optional)

Search the **target project root** (the codebase root, not `.ari/`) for a `product-vision/` folder:

1. Glob for `**/product-vision/**/*` (any file type — markdown, text, images, whatever the founder put there). The folder may live at project root or nested inside subdirectories like `docs/`, `references/`, `notes/`, etc.
2. If any matches are found, read up to 5 files (prioritize `.md` and `.txt`; skip binary). Synthesize a vision context — max 500 tokens capturing purpose, target users, strategic direction, and any constraints or principles.
3. If no `product-vision/` folder exists anywhere in the project, skip silently. Do not warn, do not fail. Vision is additive context, not a requirement.
4. Record:
   - `vision_available` — `true` if the folder was found and contained files, `false` otherwise
   - `vision_summary` — the synthesized context (empty string if not available)

The vision context is passed to subagents in step 5 so they can identify gaps relative to the product's stated intent — not just against technical completeness.

---

## 4. Knowledge query

Check if `.ari-artifacts/knowledge/_index.json` exists. If it does:
1. Load the index
2. Match entries by tags, type, or keywords from the current request
3. Load the top 3 matching retro entries (max 1500 tokens total)
4. Use these as prior learnings to inform gap analysis — patterns that recurred before are likely relevant now

If the index doesn't exist or no entries match, proceed without prior learnings. Do not fail or warn — knowledge is additive, not required.

---

## 5. Team sizing and dispatch

Scale the analysis team based on `complexity` from `definition.md`:

### Trivial / Small — Single-pass (0 subagents)

Perform gap analysis directly in the main agent. Use the vision context (if available from step 3) to inform what matters for this product. Focus on:
- Obvious missing acceptance criteria
- Unstated assumptions
- Basic edge cases (empty input, null, boundary values)
- Misalignment with product vision (if vision was discovered)

Skip subagent dispatch entirely. Proceed to step 6.

### Medium — Focused team (2 subagents)

Launch **2 subagents in parallel** using the Task tool in a single message:

**1. Codebase Explorer** (`subagent_type: "Explore"`, thoroughness: "very thorough")
Prompt must include the full refined spec and instruct the subagent to:
- Search the codebase for files, patterns, and modules affected by this request
- Identify architectural constraints the spec doesn't mention
- Find existing implementations that overlap with or conflict with the request
- Note coding conventions, patterns, and abstractions that the spec should respect
- Return findings as a structured list: `[category] finding description (file:line evidence)`

**2. Requirements Analyst** (`subagent_type: "general-purpose"`)
Prompt must include the full refined spec, the raw request, any research.md contents, and the vision summary (if available from step 3). Instruct to:
- Identify requirements implied by the request but absent from the spec
- Find underspecified behaviors (what happens when X?)
- List edge cases not covered by acceptance criteria
- Check that each acceptance criterion is testable and unambiguous
- Identify assumptions that should be stated explicitly
- If vision context is provided, flag any gaps where the spec diverges from or ignores stated product intent
- Return findings as a structured list: `[category] finding description (reasoning)`

### Large / Epic — Full team (4 subagents)

Launch **4 subagents in parallel** using the Task tool in a single message:

**1. Codebase Explorer** — same as Medium, above.

**2. Requirements Analyst** — same as Medium, above.

**3. Non-Functional Reviewer** (`subagent_type: "general-purpose"`)
Prompt must include the full refined spec. Instruct to:
- Assess security implications (auth, input validation, data exposure, injection vectors)
- Assess performance implications (latency targets, throughput, resource usage)
- Assess reliability concerns (error handling, retries, graceful degradation, data consistency)
- Assess accessibility requirements if UI-facing
- Assess observability needs (logging, metrics, alerting)
- Return findings as a structured list: `[category] finding description (impact assessment)`

**4. Knowledge Scout** (`subagent_type: "Explore"`, thoroughness: "very thorough")
Prompt must include the request summary and any prior learnings from step 4. Instruct to:
- Search the codebase for TODOs, FIXMEs, and HACKs related to the affected area
- Find comments indicating known limitations or technical debt
- Look for related tests that might reveal implicit requirements
- Check for prior art (similar features, past attempts, deprecated implementations)
- Return findings as a structured list: `[category] finding description (file:line evidence)`

---

## 6. Gap analysis and consolidation

### 6a. Collect findings

Gather all findings — from the main agent (Trivial/Small) or from subagent results (Medium/Large/Epic).

If any subagent failed or returned empty results, note the gap in coverage but do not re-dispatch. Proceed with available findings.

### 6b. Categorize

Assign each finding to exactly one gap category:

| Category | Code | Description |
|----------|------|-------------|
| Missing Requirement | `MISSING_REQ` | A requirement implied by the request but absent from the spec |
| Underspecified Behavior | `UNDERSPEC` | A behavior mentioned but not defined precisely enough to implement |
| Edge Case | `EDGE_CASE` | A boundary condition or unusual input not addressed |
| Constraint | `CONSTRAINT` | A technical, architectural, or business constraint the spec should acknowledge |
| Non-Functional Gap | `NFR_GAP` | A non-functional concern (security, performance, reliability, etc.) not addressed |
| Assumption | `ASSUMPTION` | An implicit assumption that should be stated explicitly |

### 6c. Assign severity

Rate each finding:

| Severity | Criteria |
|----------|----------|
| `critical` | Would cause implementation failure, security vulnerability, or data loss if missed |
| `notable` | Would cause rework, poor UX, or technical debt if missed |
| `minor` | Nice to have; omission is acceptable for initial implementation |

### 6d. Deduplicate

If multiple findings describe the same gap (common when subagents explore overlapping territory):
- Keep the most specific version
- Merge supporting evidence from all sources
- Preserve the highest severity rating

### 6e. Delta reconciliation (when prior gaps exist)

If `gaps-log.yaml` or prior `extended.md` was loaded:

1. **Carry forward:** Prior accepted gaps still valid against revised `refined.md` → retain with status `carried`. Do not re-present these for user approval — they were already accepted.
2. **Resolve:** Prior accepted gaps now explicitly addressed by revised `refined.md` → mark as `resolved`. Report these for awareness but do not include in `extended.md`.
3. **Add:** New gaps found in revised content that don't match any prior entry → mark as `new`. These go through the normal human checkpoint.
4. **Conflict:** Prior accepted gaps that contradict the revision → flag for user review as `conflicted`.

If no prior gaps exist (first run), skip this step entirely.

### 6f. Sort

Sort findings: `critical` first, then `notable`, then `minor`. Within each severity, group by category.

---

## 7. Human checkpoint

**This checkpoint is mandatory.** Gap-finding inherently adds scope, and the user must decide which gaps belong in the specification.

Present findings to the user, distinguishing carried gaps from new findings:

**First run (no prior gaps):**

```
Gap Analysis for <request_id> (<type> / <complexity>)
Team: <team_size> (<subagent_count> subagents)
Findings: <total_count> (<critical_count> critical, <notable_count> notable, <minor_count> minor)

CRITICAL:
1. [MISSING_REQ] <description>
2. [NFR_GAP] <description>

NOTABLE:
3. [UNDERSPEC] <description>
4. [EDGE_CASE] <description>

MINOR:
5. [ASSUMPTION] <description>

Accept: all / select by number (e.g., 1,2,4) / none / abort
```

**Re-run (prior gaps exist):**

```
Gap Analysis for <request_id> (iteration <N>, <type> / <complexity>)
Team: <team_size> (<subagent_count> subagents)

CARRIED FORWARD (<count> prior accepted gaps still valid):
  [Listed for reference — already accepted, no action needed]
  1. [MISSING_REQ] <description>
  ...

RESOLVED BY REVISION (<count>):
  [Prior gaps now addressed — will be removed from extended.md]
  1. [UNDERSPEC] <description> — resolved by: <what changed in refined.md>
  ...

CONFLICTED (<count>, if any):
  [Prior gaps that conflict with revision — requires decision]
  1. [CONSTRAINT] <description> — conflict: <what changed>
  ...

NEW FINDINGS (<count>):
  CRITICAL:
  1. [MISSING_REQ] <description>
  NOTABLE:
  2. [EDGE_CASE] <description>
  MINOR:
  3. [ASSUMPTION] <description>

Accept new findings: all / select by number / none / abort
Conflicted gaps: keep / drop / select by number
```

User only needs to decide on **new** and **conflicted** findings. Carried gaps are preserved automatically.

**User responses:**
- **all** — Accept all new findings. Proceed to step 8.
- **select by number** — Accept only the listed new findings. Proceed to step 8 with the selected subset.
- **none** — Accept zero new findings. Proceed to step 8 — carried gaps are still preserved.
- **abort** — Stop. Do not update state. Do not write artifacts. Report: "Extension aborted. Request remains in `refined` state."

---

## 8. Write extended.md

Write `.ari-artifacts/artifacts/<request_id>/extended.md` using the template from `.ari/templates/extended.md`.

### Frontmatter

Fill in:
- `id` — the request ID
- `request_id` — the request ID
- `created_at` — current ISO 8601 timestamp
- `status` — `extended`
- `type` — from definition.md
- `complexity` — from definition.md
- `team_size` — `"single-pass"`, `"focused"`, or `"full"`
- `gaps_found` — total count of findings before user selection
- `gaps_accepted` — count of user-accepted findings
- `vision_available` — from step 3 (`true` or `false`)
- `prior_learnings` — count of retro entries loaded in step 4 (0 if none)
- `iteration` — extension iteration count (1 for first run, incremented on re-run)
- `gaps_carried` — count of gaps carried from prior iteration
- `gaps_resolved` — count of prior gaps now addressed by revision
- `gaps_new` — count of newly discovered gaps in this iteration

### Body

Start from the content of `refined.md` and enrich it with **all active gaps** (carried + newly accepted):

1. **Weave all active gaps into their natural sections.** A missing acceptance criterion goes in the Acceptance Criteria section. A constraint goes in Context & Constraints. A non-functional gap goes in Non-Functional Requirements (create this section if it doesn't exist for Trivial/Small/Medium specs that didn't originally have it).

2. **Mark all additions with `[EXT]`.** Every sentence, bullet, or paragraph added by ari-extend starts with `[EXT]`. This makes extensions traceable and allows ari-challenge to distinguish original refined content from extensions.

3. **For carried gaps, preserve their original `[EXT]` text where possible.** Do not rephrase or re-derive carried gaps — they were already accepted and should remain stable.

4. **Do not include resolved gaps.** Gaps marked as `resolved` (addressed by the revision) are omitted from the body.

5. **Do not modify existing refined content.** Existing text from `refined.md` is preserved verbatim. Extensions are additions, not edits.

6. **Add Extension Summary** as the final section reflecting the full picture (carried + new + resolved). This is the audit trail:

```markdown
## Extension Summary

**Team:** <team_size> (<subagent_count> subagents)
**Gaps found:** <total> (<critical> critical, <notable> notable, <minor> minor)
**Gaps accepted:** <accepted_count> of <total>

### Accepted Gaps

| # | Category | Severity | Description |
|---|----------|----------|-------------|
| 1 | MISSING_REQ | critical | ... |
| 2 | NFR_GAP | notable | ... |

### Rejected Gaps

| # | Category | Severity | Description |
|---|----------|----------|-------------|
| 3 | EDGE_CASE | minor | ... |
```

If the user accepted all gaps, the Rejected Gaps table is omitted. If the user accepted no gaps, the Accepted Gaps table is empty and the body is identical to `refined.md` (plus frontmatter changes and the Extension Summary).

---

## 8b. Write gaps-log.yaml

Append (never overwrite) an entry to `.ari-artifacts/artifacts/<request_id>/gaps-log.yaml`. Create the file if it doesn't exist.

```yaml
- iteration: <N>
  timestamp: <ISO 8601>
  refined_md_iteration: <iteration from refined.md frontmatter>
  team_size: <single-pass|focused|full>
  gaps_total: <carried + new>
  gaps_carried: <count>
  gaps_new: <count>
  gaps_resolved: <count>
  gaps_conflicted: <count>
  findings:
    - id: GAP-<NNN>
      category: <MISSING_REQ|UNDERSPEC|EDGE_CASE|CONSTRAINT|NFR_GAP|ASSUMPTION>
      severity: <critical|notable|minor>
      status: <carried|new|resolved|rejected|conflicted>
      description: "<description>"
      resolution: "<how resolved, if status=resolved>"
```

This log is the **source of truth for gap provenance**. Consumer steps (ari-challenge, ari-refine on revision) can read it to understand gap history without parsing `extended.md`.

---

## 9. State update

Read `.ari-artifacts/state/requests.json`, find the entry matching the request ID, and update:
- `status` → `"extended"`
- `updated_at` → current ISO 8601 timestamp

Write the updated file back.

---

## 10. Tier 1 retro

Append a YAML entry to `.ari-artifacts/artifacts/<request_id>/retro-log.yaml`. Create the file if it doesn't exist (start with an empty YAML list).

Budget: <500 tokens, <5 seconds. Use only session context — do not read additional files.

```yaml
- id: <uuid>
  timestamp: <ISO 8601>
  skill: ari-extend
  loop: loop1
  task_id: null
  duration_seconds: <estimated>
  status: <success|failure|partial>
  decomposition_depth: 0
  parent_item_id: null
  team_size: <single-pass|focused|full>
  vision_available: <true|false>
  gaps_found: <count>
  gaps_accepted: <count>
  outcome_summary: "<max 2 sentences — what happened>"
  surprise: "<max 2 sentences — what deviated from expectation>"
  decisions_under_uncertainty:
    - "<judgment call 1>"
    - "<judgment call 2>"
  self_critique: "<max 2 sentences — did you skip, rush, or rationalize?>"
  tags:
    - "<tag>"
```

---

## 11. Breadcrumb

Report completion:

```
Extended <request_id> (<type> / <complexity>).
Team: <team_size> (<subagent_count> subagents)
Gaps: <gaps_accepted> accepted of <gaps_found> found
Artifact: .ari-artifacts/artifacts/<request_id>/extended.md

Next: /ari-challenge <request_id>
```
