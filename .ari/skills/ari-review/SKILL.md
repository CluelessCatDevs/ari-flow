---
name: ari-review
description: Holistic final acceptance review of an executed task. Runs deterministic pre-checks (build, lint, test), then dispatches three parallel reviewer subagents for spec compliance, code quality, and documentation quality. Produces a deterministic verdict (pass, minor, major). Use when the user explicitly invokes /ari-review or passes a task ID as argument.
disable-model-invocation: false
argument-hint: --task-id REQ-...
---

# ari-review

Holistic final acceptance review — distinct from embedded QR gates. First runs deterministic pre-checks (build, lint, test suite) as a mechanical baseline. If pre-checks pass, three independent reviewer subagents (spec compliance, code quality, documentation quality) evaluate the executed task in parallel and produce a deterministic verdict that gates whether the task proceeds to documentation, re-executes, or re-plans.

**State transition:** `executed` → `reviewed:pass` | `reviewed:minor` | `reviewed:major`

---

## 1. Input handling

Extract the task ID from `$ARGUMENTS`. Accept `--task-id REQ-...` or a bare `REQ-...` pattern.

Read `.ari-artifacts/state/requests.json`.

If `.ari-artifacts/` doesn't exist, fail: "No pipeline state found. Run `/ari-new` to capture a request first."

Find the matching task entry. If not found, fail: "Task not found in pipeline state."

Validate the task status:
- `executed` — proceed
- `new`, `defined`, `refined`, `extended`, `challenged:*`, `decomposed:*` — fail: "Task not yet executed. Current status: `<status>`."
- `setup` — fail: "Task not yet planned. Run `/ari-plan <task_id>` first."
- `plan-design:done`, `plan-code:done`, `plan-docs:done` — fail: "Task not yet executed. Run `/ari-execute <task_id>` first."
- `reviewed:pass`, `documented`, `completed` — fail: "Task already reviewed. Run `/ari-document <task_id>` to proceed."
- `reviewed:minor` — fail: "Task was sent back for re-execution. Run `/ari-execute <task_id>` first, then re-review."
- `reviewed:major` — fail: "Task was sent back for re-planning. Run `/ari-plan <task_id>` first, then re-execute and re-review."

---

## 2. Read inputs

**Required — always read:**
- `.ari-artifacts/artifacts/<request_id>/tasks/<task_id>/implementation-plan.md` — the locked plan. If missing, fail: "Implementation plan not found."
- `.ari-artifacts/artifacts/<request_id>/tasks/<task_id>/execution-log.md` — execution details. If missing, fail: "Execution log not found. Run `/ari-execute <task_id>` first."

Parse `complexity` from the plan's frontmatter (or fall back to request-level `definition.md`).

**Context — read if present:**
- `.ari-artifacts/artifacts/<request_id>/extended.md` — original acceptance criteria
- `.ari-artifacts/artifacts/<request_id>/definition.md` — type and complexity classification

**Git diff — capture the actual changes:**

Run `git diff main...HEAD` (or the appropriate base branch) in the task's worktree to capture the full diff of changes. This is primary input for all three reviewers.

If the diff is empty, fail: "No code changes found. Either the execution produced no changes or the worktree is not set up correctly."

**Iteration tracking:**
Read `.ari-artifacts/artifacts/<request_id>/tasks/<task_id>/retro-log.yaml` if it exists. Count entries where `skill: ari-review`. Set `iteration` = count + 1.

**Deescalation calibration:**
Based on `iteration`, determine the current severity threshold:
- Iterations 1-2: block on ALL severities (critical, major, minor, cosmetic)
- Iteration 3: drop cosmetic (block on critical, major, minor)
- Iteration 4+: critical ONLY (major, minor, cosmetic become informational)

Record `deescalation_threshold` for inclusion in reviewer prompts and the artifact.

---

## 3. Deterministic pre-checks

Run build, lint, and test suite in the task's worktree **before** dispatching reviewers. These are mechanical verification — no AI judgment needed.

### 3a. Detect commands

Determine the project's build, lint, and test commands using this priority:

1. **From the implementation plan** — Check if `implementation-plan.md` specifies test/build/lint commands (the code sub-phase often defines these).
2. **From project config** — Read `package.json` (scripts.test, scripts.build, scripts.lint), `Makefile` (test/lint/build targets), `pyproject.toml` ([tool.pytest] or scripts), `Cargo.toml`, `go.mod`, or equivalent.
3. **Common conventions** — Fall back to: `npm test` / `pytest` / `go test ./...` / `cargo test` / `make test` based on detected language.
4. **No command found** — If no test command can be determined for a given check, record it as `"not detected"` and skip that check. Do NOT fail the skill — proceed to reviewers without that pre-check.

Record which commands were detected and which were skipped.

### 3b. Run checks

Run each detected command in the task's worktree. Capture:
- Exit code (0 = pass, non-zero = fail)
- stdout/stderr output (truncate to last 200 lines if longer)
- Command that was run

Run build first, then lint, then tests — sequential, since later checks depend on earlier ones succeeding. If build fails, skip lint and tests.

### 3c. Route on results

**All checks pass (or skipped):** Proceed to step 4 (dispatch reviewers). Include the pre-check results summary in each reviewer's prompt as context.

**Any check fails:** Short-circuit — skip reviewer dispatch entirely. Jump directly to step 6 (write review.md) with:
- `verdict: minor` (test/lint/build failures are re-execution issues, not re-planning issues)
- Populate the "Deterministic Checks" section with full failure output
- Populate "Re-execution Guidance" with the specific failures and commands to reproduce
- Leave reviewer sections empty with note: "Reviewer dispatch skipped — deterministic pre-checks failed."

**Exception — build failure indicating design problem:** If the build failure is clearly structural (e.g., missing module, type system errors across multiple files, incompatible dependency versions), the orchestrator MAY upgrade the verdict to `major` if the error pattern suggests the plan's architecture is wrong. Use judgment sparingly — default to `minor`.

---

## 4. Dispatch reviewers

Launch all three reviewer subagents **in parallel** using the Task tool in a single message. Each subagent is a dedicated agent file (see `agents/` directory).

**Spec Compliance Reviewer** (`agents/spec-compliance-reviewer.md`):
```
Review this executed task for spec compliance.

## Implementation Plan
<full implementation-plan.md content>

## Execution Log
<full execution-log.md content>

## Git Diff
<full diff output>

## Acceptance Criteria
<extended.md content, or "Not available." if missing>

## Pre-check Results
<build/lint/test results summary — all passed>

## Metadata
Task ID: <task_id>
Complexity: <complexity>
Iteration: <iteration>
Deescalation: <deescalation_threshold description>
Worktree path: <worktree path>
```

**Code Quality Reviewer** (`agents/code-quality-reviewer.md`):
```
Review this executed task for code quality.

## Implementation Plan
<full implementation-plan.md content>

## Git Diff
<full diff output>

## Pre-check Results
<build/lint/test results summary — all passed>

## Metadata
Task ID: <task_id>
Complexity: <complexity>
Iteration: <iteration>
Deescalation: <deescalation_threshold description>
Worktree path: <worktree path>
```

**Docs Quality Reviewer** (`agents/docs-quality-reviewer.md`):
```
Review this executed task for documentation quality.

## Implementation Plan
<full implementation-plan.md content — specifically the docs sub-phase>

## Git Diff
<full diff output — focus on documentation file changes>

## Pre-check Results
<build/lint/test results summary — all passed>

## Metadata
Task ID: <task_id>
Complexity: <complexity>
Iteration: <iteration>
Deescalation: <deescalation_threshold description>
Worktree path: <worktree path>
```

### Subagent failure handling

If **1 of 3** subagents fails (error, timeout, empty response): proceed with the 2 successful reviewers. Note the missing perspective in the Methodology section of the artifact.

If **2 or more** subagents fail: **fail the skill**. Report: "Review failed — <N> of 3 reviewers did not return results. Retry with `/ari-review <task_id>`."

---

## 5. Collect and synthesize

### 5a. Extract findings

Parse each reviewer's response to extract:
- Verdict (PASS / MINOR / MAJOR)
- Critical issues
- Major issues
- Minor issues
- Cosmetic issues
- Strengths

### 5b. Determine final verdict

Apply the deterministic verdict protocol:

| Any MAJOR? | Any MINOR? | Final Verdict |
|------------|------------|---------------|
| Yes | — | `reviewed:major` |
| No | Yes | `reviewed:minor` |
| No | No | `reviewed:pass` |

One MAJOR from any reviewer → major. Any MINOR (with no major) → minor. Unanimous PASS → pass.

**Deescalation override:** After determining the raw verdict, apply the deescalation threshold. If the only blocking findings are below the current threshold (e.g., only minor findings on iteration 4+), upgrade the verdict to pass. Record both the raw verdict and the deescalated verdict.

### 5c. Deduplicate issues

When multiple reviewers flag the same underlying issue:
- Merge into a single consolidated entry
- Note which reviewers identified it (e.g., "Raised by: spec-compliance, code-quality")
- Keep the highest severity rating
- Combine supporting evidence from all sources

### 5d. Document disagreements

When reviewers reach different verdicts or contradictory assessments:
- Document each position without resolving the disagreement
- Note the specific point of contention
- This information is for the human and for downstream skills — do not attempt to arbitrate

### 5e. Detect spec mismatch

If the spec-compliance reviewer flags findings tagged `spec-mismatch` (original specification was wrong), include a **Spec Mismatch Alert** section in the artifact. This signals that the issue cannot be fixed by re-execution or re-planning — the original specification in Loop1 needs human triage.

---

## 6. Write review.md

Write `.ari-artifacts/artifacts/<request_id>/tasks/<task_id>/review.md` using the template from `.ari/templates/review.md`.

### Frontmatter

Fill in:
- `id` — the task ID
- `request_id` — the request ID
- `task_id` — the task ID
- `created_at` — current ISO 8601 timestamp
- `status` — `reviewed:pass`, `reviewed:minor`, or `reviewed:major`
- `verdict` — `pass`, `minor`, or `major`
- `raw_verdict` — verdict before deescalation (may differ from `verdict`)
- `complexity` — from plan or definition
- `iteration` — from step 2
- `deescalation_threshold` — current severity threshold description
- `reviewers` — `[spec-compliance, code-quality, docs-quality]` (or subset if one failed, or `[]` if short-circuited)
- `prechecks_passed` — `true` or `false`

### Body sections

1. **Verdict Summary** — overall verdict + 2-3 sentence rationale synthesizing across all reviewers (or explaining the pre-check failure)
2. **Deterministic Checks** — build/lint/test results. Commands run, exit codes, pass/fail/skipped status. On failure: include relevant output (truncated). On success: summary line per check.
3. **Spec Compliance Review** — full findings from the spec-compliance reviewer (preserve their structure). "Skipped — deterministic pre-checks failed." if short-circuited.
4. **Code Quality Review** — full findings from the code-quality reviewer (preserve their structure). "Skipped — deterministic pre-checks failed." if short-circuited.
5. **Documentation Quality Review** — full findings from the docs-quality reviewer (preserve their structure). "Skipped — deterministic pre-checks failed." if short-circuited.
6. **Consolidated Issues** — deduplicated, severity-ranked. Each entry: severity, description, which reviewers raised it, evidence references.
7. **Disagreements** — where reviewers diverged (omit section if no disagreements)
8. **Spec Mismatch Alert** (include only if spec-mismatch findings exist) — details of the specification-level issue, with note that this requires human triage and cannot be resolved within Loop2
9. **Re-execution Guidance** (include only if verdict is `minor`) — prioritized feedback for `/ari-execute`. On pre-check failure: include the failing commands and output. On reviewer findings: order by severity, then by expected effort.
10. **Re-planning Guidance** (include only if verdict is `major`) — prioritized feedback for `/ari-plan`. Identify which design decisions need revisiting.
11. **Methodology** — reviewers dispatched (or "skipped"), pre-checks run, iteration number, deescalation threshold, raw vs. deescalated verdict (if different), any missing perspectives

Omit sections that don't apply.

---

## 7. State update

Read `.ari-artifacts/state/requests.json`, find the entry matching the task ID, and update:
- `status` → `"reviewed:pass"`, `"reviewed:minor"`, or `"reviewed:major"`
- `updated_at` → current ISO 8601 timestamp

Write the updated file back.

---

## 8. Tier 1 retro

Append a YAML entry to `.ari-artifacts/artifacts/<request_id>/tasks/<task_id>/retro-log.yaml`. Create the file if it doesn't exist (start with an empty YAML list).

Budget: <500 tokens, <5 seconds. Use only session context — do not read additional files.

```yaml
- id: <uuid>
  timestamp: <ISO 8601>
  skill: ari-review
  loop: loop2
  task_id: <task_id>
  duration_seconds: <estimated>
  status: <success|failure|partial>
  decomposition_depth: 0
  parent_item_id: null
  verdict: <pass|minor|major>
  raw_verdict: <pass|minor|major>
  deescalation_applied: <true|false>
  prechecks_passed: <true|false>
  prechecks_skipped: <true|false — true if no commands detected>
  short_circuited: <true|false — true if reviewers were skipped>
  reviewers_succeeded: <count out of 3, or 0 if short-circuited>
  issues_critical: <count>
  issues_major: <count>
  issues_minor: <count>
  issues_cosmetic: <count>
  spec_mismatch_detected: <true|false>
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
Reviewed <task_id> (iteration <N>, <complexity>).
Pre-checks: PASSED (build ✓, lint ✓, tests ✓)
Verdict: PASS — all reviewers approved.
Artifact: .ari-artifacts/artifacts/<request_id>/tasks/<task_id>/review.md

Next: /ari-document <task_id>
```

**On minor (reviewer findings):**
```
Reviewed <task_id> (iteration <N>, <complexity>).
Pre-checks: PASSED (build ✓, lint ✓, tests ✓)
Verdict: MINOR — <critical_count> critical, <major_count> major, <minor_count> minor, <cosmetic_count> cosmetic issues found.
Artifact: .ari-artifacts/artifacts/<request_id>/tasks/<task_id>/review.md

Issues require re-execution. Review feedback is in the Re-execution Guidance section.
Next: /ari-execute <task_id>
```

**On minor (pre-check failure):**
```
Reviewed <task_id> (iteration <N>, <complexity>).
Pre-checks: FAILED — <which checks failed>
Verdict: MINOR — reviewer dispatch skipped, deterministic checks must pass first.
Artifact: .ari-artifacts/artifacts/<request_id>/tasks/<task_id>/review.md

Fix the failing checks and re-execute.
Next: /ari-execute <task_id>
```

**On major:**
```
Reviewed <task_id> (iteration <N>, <complexity>).
Pre-checks: <PASSED | FAILED>
Verdict: MAJOR — fundamental issues require re-planning from the design sub-phase.
Artifact: .ari-artifacts/artifacts/<request_id>/tasks/<task_id>/review.md

Issues require re-planning. Review feedback is in the Re-planning Guidance section.
Next: /ari-plan <task_id>
```

**On pass with deescalation:**
```
Reviewed <task_id> (iteration <N>, <complexity>).
Pre-checks: PASSED (build ✓, lint ✓, tests ✓)
Verdict: PASS (deescalated from <raw_verdict>) — remaining findings are below the iteration <N> severity threshold.
Artifact: .ari-artifacts/artifacts/<request_id>/tasks/<task_id>/review.md

Next: /ari-document <task_id>
```
