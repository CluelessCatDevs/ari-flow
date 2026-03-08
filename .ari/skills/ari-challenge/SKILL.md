---
name: ari-challenge
description: Challenge an extended specification for validity, completeness, quality, feasibility, and product vision alignment. Use when the user explicitly invokes /ari-challenge or passes a request ID as arguments.
disable-model-invocation: false
argument-hint: [--request-id REQ-...]
---

# ari-challenge

Challenge an extended specification using three independent adversarial perspectives — product, engineering, and specification quality — to produce a deterministic verdict (pass, revise, or abort) that gates whether the spec proceeds to decomposition. This is the third skill in Loop1's Specification Loop, sitting between ari-extend and ari-decompose.

**State transition:** `extended` → `challenged:pass` | `challenged:revise` | `challenged:abort`

---

## 1. Input handling

Extract the request ID from `$ARGUMENTS`. Accept `--request-id REQ-...` or a bare `REQ-...` pattern.

Read `.ari-artifacts/state/requests.json`.

If `.ari-artifacts/` doesn't exist, fail: "No pipeline state found. Run `/ari-new` to capture a request first."

Find the matching request entry. If not found, fail: "Request not found in pipeline state."

Validate the request status:
- `extended` — proceed
- `new` — fail: "Request not yet classified. Run `/ari-define <request_id>` first."
- `defined` — fail: "Request not yet refined. Run `/ari-refine <request_id>` first."
- `refined` — fail: "Request not yet extended. Run `/ari-extend <request_id>` first."
- `challenged:pass`, `challenged:revise`, `challenged:abort`, or any later state — fail: "Already challenged. Run `/ari-decompose <request_id>` to proceed, or `/ari-refine <request_id>` if revising."

---

## 2. Read inputs

**Required — always read:**
- `.ari-artifacts/artifacts/<request_id>/extended.md` — the primary input. If missing, fail: "Extended artifact not found. Run `/ari-extend <request_id>` first."
- `.ari-artifacts/artifacts/<request_id>/definition.md` — type and complexity classification. If missing, fail: "Definition artifact not found. Run `/ari-define <request_id>` first."

Validate `extended.md` integrity:
- Parse `gaps_accepted` from frontmatter
- If `gaps_accepted > 0`, scan body for `[EXT]` markers
- If no `[EXT]` markers found but `gaps_accepted > 0`, warn: "Extended artifact appears stale or corrupted — expected [EXT] markers for <N> accepted gaps. Consider re-running `/ari-extend <request_id>`."
- Proceed regardless (warning only, not blocking)

Parse `type` and `complexity` from `definition.md` frontmatter.

**Context — read if present:**
- `.ari-artifacts/artifacts/<request_id>/refined.md` — needed by the specification challenger for cross-reference
- `.ari-artifacts/artifacts/<request_id>/request.md` — original intent
- `.ari-artifacts/artifacts/<request_id>/gaps-log.yaml` — gap history for iteration awareness. If present, pass the latest iteration's summary to challengers so they can distinguish newly added gaps from carried-forward ones.

**Iteration tracking:**
Read `.ari-artifacts/artifacts/<request_id>/retro-log.yaml` if it exists. Count entries where `skill: ari-challenge`. Set `iteration` = count + 1.

If `iteration` > 5, **stop**: "Challenge-refine cycle limit reached (5). This request needs human review to break the cycle. Please review `challenge.md` and `refined.md`, then either adjust manually or run `/ari-new` with a reframed request."

---

## 3. Vision discovery

Search the **target project** (the codebase root, not `.ari/`) for product vision, using a priority-ordered discovery chain:

1. **Primary: `product-vision/` folder.** Glob for `**/product-vision/**/*` (any file type — markdown, text, images, whatever the founder put there). The folder may live at project root or nested inside subdirectories like `docs/`, `references/`, `notes/`, etc. If matches are found, read up to 5 files (prioritize `.md` and `.txt`; skip binary). This is the canonical location for product vision.
2. **Fallback: individual vision files.** If no `product-vision/` folder, glob for: `PRODUCT.md`, `VISION.md`, `PRD*`, `README.md` (root only), `CLAUDE.md` (root only), `docs/product*`. Read the top 3 matches.
3. **Last resort: metadata.** If nothing found above, try package metadata (`package.json` description, `pyproject.toml` description, etc.) or deduce from the request context itself.
4. Synthesize a vision summary — max 500 tokens capturing purpose, target users, strategic direction, and success criteria.
5. Record:
   - `vision_source` — which document(s) the vision was derived from (e.g., `"product-vision/"`, `"PRODUCT.md"`, `"deduced"`, or `"none"`)
   - `vision_available` — `true` if explicit vision documents were found (either `product-vision/` folder or individual files), `false` otherwise

If no vision documents are found and no vision can be deduced, set `vision_available: false`. The product challenger will downgrade vision-dependent dimensions to informational-only.

---

## 4. Dispatch challengers

Launch all three challenger subagents **in parallel** using the Task tool in a single message. Each subagent is a dedicated agent file (see `agents/` directory).

**Product Challenger** (`subagent_type: "product-challenger"`):
```
## [EXT] Authority Model
Items marked `[EXT]` in the specification are **user-approved gap findings** added by ari-extend. They are not suggestions — the user explicitly accepted them. When evaluating the spec:
- The combined document (original refined content + [EXT] additions) is the authoritative spec
- If an [EXT] item appears to conflict with original content, the [EXT] is likely a correction — challenge the original, not the extension
- Challenge [EXT] items on their own merit (feasibility, clarity, testability) but NOT for "contradicting" the original text they were designed to supplement

Challenge this specification for product/vision alignment.

## Extended Specification
<full extended.md content>

## Vision
Source: <vision_source>
Available: <vision_available>
<vision summary, or "No product vision documents found. Downgrade vision-dependent dimensions to informational-only.">

## Metadata
Type: <type>
Complexity: <complexity>
Iteration: <iteration>
```

**Engineering Challenger** (`subagent_type: "engineering-challenger"`):
```
## [EXT] Authority Model
Items marked `[EXT]` in the specification are **user-approved gap findings** added by ari-extend. They are not suggestions — the user explicitly accepted them. When evaluating the spec:
- The combined document (original refined content + [EXT] additions) is the authoritative spec
- If an [EXT] item appears to conflict with original content, the [EXT] is likely a correction — challenge the original, not the extension
- Challenge [EXT] items on their own merit (feasibility, clarity, testability) but NOT for "contradicting" the original text they were designed to supplement

Challenge this specification for technical feasibility.

## Extended Specification
<full extended.md content>

## Metadata
Type: <type>
Complexity: <complexity>
Iteration: <iteration>
```

**Specification Challenger** (`subagent_type: "specification-challenger"`):
```
## [EXT] Authority Model
Items marked `[EXT]` in the specification are **user-approved gap findings** added by ari-extend. They are not suggestions — the user explicitly accepted them. When evaluating the spec:
- The combined document (original refined content + [EXT] additions) is the authoritative spec
- If an [EXT] item appears to conflict with original content, the [EXT] is likely a correction — challenge the original, not the extension
- Challenge [EXT] items on their own merit (feasibility, clarity, testability) but NOT for "contradicting" the original text they were designed to supplement

Challenge this specification for quality and completeness.

## Extended Specification
<full extended.md content>

## Refined Specification (for cross-reference)
<full refined.md content, or "Not available." if missing>

## Metadata
Type: <type>
Complexity: <complexity>
Iteration: <iteration>
```

### Subagent failure handling

If **1 of 3** subagents fails (error, timeout, empty response): proceed with the 2 successful challengers. Note the missing perspective in the Methodology section of the artifact.

If **2 or more** subagents fail: **fail the skill**. Report: "Challenge failed — <N> of 3 challengers did not return results. Retry with `/ari-challenge <request_id>`."

---

## 5. Collect and synthesize

### 5a. Extract findings

Parse each challenger's response to extract:
- Verdict (PASS / REVISE / ABORT)
- Critical issues
- Major issues
- Minor issues
- Strengths

### 5b. Determine final verdict

Apply the deterministic verdict protocol:

| Any ABORT? | Any REVISE? | Final Verdict |
|------------|-------------|---------------|
| Yes | — | `challenged:abort` |
| No | Yes | `challenged:revise` |
| No | No | `challenged:pass` |

One ABORT from any challenger → abort. Any REVISE (with no abort) → revise. Unanimous PASS → pass.

### 5c. Deduplicate issues

When multiple challengers flag the same underlying issue:
- Merge into a single consolidated entry
- Note which challengers identified it (e.g., "Raised by: product, specification")
- Keep the highest severity rating
- Combine supporting evidence from all sources

### 5d. Document disagreements

When challengers reach different verdicts or contradictory assessments on the same dimension:
- Document each position without resolving the disagreement
- Note the specific point of contention
- This information is for the human and for `/ari-refine` if revising — do not attempt to arbitrate

---

## 6. Write challenge.md

Write `.ari-artifacts/artifacts/<request_id>/challenge.md` using the template from `.ari/templates/challenge.md`.

### Frontmatter

Fill in:
- `id` — the request ID
- `request_id` — the request ID
- `created_at` — current ISO 8601 timestamp
- `status` — `challenged:pass`, `challenged:revise`, or `challenged:abort`
- `verdict` — `pass`, `revise`, or `abort`
- `type` — from definition.md
- `complexity` — from definition.md
- `iteration` — from step 2
- `challengers` — `[product, engineering, specification]` (or subset if one failed)
- `vision_source` — from step 3
- `vision_available` — from step 3

### Body sections

1. **Verdict Summary** — overall verdict + 2-3 sentence rationale synthesizing across all challengers
2. **Vision Context** — the discovered vision summary + source. Enables traceability.
3. **Product Challenge** — full findings from the product challenger (preserve their structure)
4. **Engineering Challenge** — full findings from the engineering challenger (preserve their structure)
5. **Specification Challenge** — full findings from the specification challenger (preserve their structure)
6. **Consolidated Issues** — deduplicated, severity-ranked. Each entry: severity, description, which challengers raised it.
7. **Disagreements** — where challengers diverged (omit section if no disagreements)
8. **Revision Guidance** (include only if verdict is `revise`) — prioritized feedback for `/ari-refine`. Order by severity, then by expected effort. This is what ari-refine will read on revision pass.
9. **Abort Rationale** (include only if verdict is `abort`) — why the spec cannot be salvaged through revision, and what would need to change at the request level.
10. **Methodology** — challengers dispatched, vision source, complexity calibration, iteration number, any missing perspectives

Omit sections that don't apply (e.g., omit Revision Guidance for pass/abort, omit Abort Rationale for pass/revise, omit Disagreements if challengers agreed).

---

## 7. State update

Read `.ari-artifacts/state/requests.json`, find the entry matching the request ID, and update:
- `status` → `"challenged:pass"`, `"challenged:revise"`, or `"challenged:abort"`
- `updated_at` → current ISO 8601 timestamp

Write the updated file back.

---

## 8. Tier 1 retro

Append a YAML entry to `.ari-artifacts/artifacts/<request_id>/retro-log.yaml`. Create the file if it doesn't exist (start with an empty YAML list).

Budget: <500 tokens, <5 seconds. Use only session context — do not read additional files.

```yaml
- id: <uuid>
  timestamp: <ISO 8601>
  skill: ari-challenge
  loop: loop1
  task_id: null
  duration_seconds: <estimated>
  status: <success|failure|partial>
  decomposition_depth: 0
  parent_item_id: null
  verdict: <pass|revise|abort>
  challengers_succeeded: <count out of 3>
  issues_critical: <count>
  issues_major: <count>
  issues_minor: <count>
  vision_available: <true|false>
  iteration: <N>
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

## 9. Breadcrumb

Report completion with verdict-specific guidance:

**On pass:**
```
Challenged <request_id> (iteration <N>, <type> / <complexity>).
Verdict: PASS — all challengers approved.
Artifact: .ari-artifacts/artifacts/<request_id>/challenge.md

Next: /ari-decompose <request_id>
```

**On revise:**
```
Challenged <request_id> (iteration <N>, <type> / <complexity>).
Verdict: REVISE — <critical_count> critical, <major_count> major, <minor_count> minor issues found.
Artifact: .ari-artifacts/artifacts/<request_id>/challenge.md

Issues require revision before proceeding to decomposition.
Next: /ari-refine <request_id>
```

**On abort:**
```
Challenged <request_id> (iteration <N>, <type> / <complexity>).
Verdict: ABORT — specification cannot be salvaged through revision.
Artifact: .ari-artifacts/artifacts/<request_id>/challenge.md

Human confirmation required. Review the abort rationale in challenge.md.
To override and force-proceed: manually set status to "extended" in requests.json and re-run /ari-challenge.
To accept abort: no further action needed — request is terminal.
```
