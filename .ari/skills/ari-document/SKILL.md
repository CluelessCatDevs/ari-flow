---
name: ari-document
description: Produce final project documentation, changelog entry, and task summary for a reviewed task. Use when the user explicitly invokes /ari-document or passes a task ID as argument.
disable-model-invocation: false
argument-hint: [task-id]
---

# ari-document

Produce final project documentation, changelog, and task summary for a task that has passed review. Verify that ari-execute's documentation amendments are complete, supplement any gaps, and mark the task as completed.

## 1. Resolve target task

If `$ARGUMENTS` matches a `REQ-*` or task ID pattern, use that as the task ID.

Otherwise, read `.ari-artifacts/state/requests.json` and find all tasks with `status: "reviewed:pass"`:
- **One match** — auto-select it
- **Multiple matches** — list them and ask the user to choose
- **No matches** — tell the user there are no `reviewed:pass` tasks and suggest `/ari-review`

## 2. Load artifact chain

Read the full artifact chain for the task. All paths relative to `.ari-artifacts/artifacts/<request_id>/`:

| Artifact | Path | Extract |
|----------|------|---------|
| Request | `request.md` | Raw request, source type |
| Definition | `definition.md` | Type (Bug/Feature/Improvement/Documentation/Other), complexity |
| Refined | `refined.md` | Expert-language specification |
| Extended | `extended.md` | Gap analysis, additional requirements |
| Challenge | `challenge.md` | Challenge verdict and rationale |
| Plan | `plan.md` | Task decomposition DAG |
| Implementation plan | `tasks/<task_id>/implementation-plan.md` | Design decisions, code specs, **docs amendments** |
| Execution log | `tasks/<task_id>/execution-log.md` | Files applied, QR results, deviations |
| Review | `tasks/<task_id>/review.md` | Review verdict, findings |

From the artifact chain, extract:
- **Task overview:** What was requested, what was built (2-3 sentences)
- **Type and complexity:** From definition.md
- **Planned doc amendments:** From implementation-plan.md docs section (amendment types: inline_comment, module_doc, api_doc, readme, claude_md)
- **Applied doc amendments:** From execution-log.md docs execution section
- **Review notes:** Any documentation-related findings from review.md

## 3. Verify and supplement documentation

Check whether ari-execute's docs phase covered all planned amendments. Work in the **worktree**.

### 3a. Check each planned amendment

For each doc amendment in the implementation plan:

| Amendment type | Verification |
|---------------|-------------|
| `claude_md` | Read the target CLAUDE.md. Confirm nav table entry exists with correct File / What / When to read columns. |
| `readme` | Read the target README.md. Confirm section exists with invisible knowledge (design decisions, constraints, gotchas — not implementation details). |
| `inline_comment` | Read the target source file. Confirm comment exists at planned location. |
| `module_doc` | Read the module's documentation file. Confirm content is present. |
| `api_doc` | Read the API documentation. Confirm endpoint/method is documented. |

### 3b. Score and supplement

- **Verified:** Amendment exists and is adequate. No action.
- **Missing:** Amendment was planned but not applied. Generate and apply it.
- **Incomplete:** Amendment exists but is inadequate. Fix it.

For any generated/fixed documentation, follow **temporal baseline rules:**
- CLAUDE.md, README.md, inline comments: Write as if the feature always existed. No temporal language ("now", "new", "added", "recently").
- Exception: Changelog (Phase 4) is explicitly temporal.

Record coverage: count of verified, supplemented, and missing amendments.

If no amendments were planned in the implementation plan, skip this phase entirely.

## 4. Generate task summary and changelog entry

### 4a. documentation.md

Compose the task summary artifact using the template from `.ari/templates/documentation.md`. Fill in all frontmatter fields and body sections from the data collected in Phase 2.

### 4b. Changelog entry

Map the definition type to a changelog category:

| Definition type | Changelog category |
|----------------|-------------------|
| Bug | Fixed |
| Feature | Added |
| Improvement | Changed |
| Documentation | Changed |
| Other | Changed |

Compose a changelog entry in Keep Changelog format:

```
### <Category>
- <1-2 sentence description of what changed and why> (`<request_id>`)
```

### 4c. CHANGELOG.md

- If `CHANGELOG.md` exists in the worktree root: prepend the entry under an `## [Unreleased]` section (create the section if absent).
- If `CHANGELOG.md` does not exist: create it with the standard Keep Changelog header and the entry under `## [Unreleased]`.

## 5. Present for confirmation

Show the user:

```
Documentation Summary for <task_id>:

Task: <task overview>
Type: <type> / <complexity>

Documentation coverage:
- Verified: <N> amendments
- Supplemented: <N> amendments
- Unresolved: <N> amendments

Changelog entry:
### <Category>
- <description> (`<request_id>`)

Files to write:
- .ari-artifacts/artifacts/<request_id>/tasks/<task_id>/documentation.md
- CHANGELOG.md
<any supplemental doc files>

Proceed with writing?
```

If the user adjusts, apply their changes directly — do not re-confirm.

## 6. Write artifacts

After user confirms:

1. Write `.ari-artifacts/artifacts/<request_id>/tasks/<task_id>/documentation.md`
2. Write/update `CHANGELOG.md` in the worktree
3. Write any supplemental documentation from Phase 3

Update `.ari-artifacts/state/requests.json` — find the task entry and set:
- `status` → `"documented"`
- `updated_at` → current ISO 8601 timestamp

## 7. Commit and finalize

Stage only the files written in Phase 6 (documentation.md, CHANGELOG.md, any supplemental docs). Commit to the worktree branch:

```
git commit -m "docs(<request_id>): final documentation for <task_id>"
```

Then update `.ari-artifacts/state/requests.json`:
- `status` → `"completed"`
- `updated_at` → current ISO 8601 timestamp

## 8. Tier 1 retro

Append a YAML entry to `.ari-artifacts/artifacts/<request_id>/retro-log.yaml`:

```yaml
- id: <uuid>
  timestamp: <ISO 8601>
  skill: ari-document
  loop: loop2
  task_id: <task_id>
  session_id: <from environment>
  duration_seconds: <estimated>
  status: <success|failure|partial>
  decomposition_depth: 0
  parent_item_id: null
  outcome_summary: "<2 sentences — what documentation was produced>"
  surprise: "<2 sentences — what deviated from expectation, or 'None'>"
  decisions_under_uncertainty:
    - "<judgment call, if any>"
  self_critique: "<2 sentences — did I miss gaps, over-document, or rubber-stamp?>"
  tags:
    - documentation
    - <type from definition>
```

## 9. Breadcrumb

```
Documented <task_id>.

Artifacts:
- .ari-artifacts/artifacts/<request_id>/tasks/<task_id>/documentation.md
- CHANGELOG.md (worktree)

Coverage: <N> verified, <N> supplemented, <N> unresolved
Commit: <hash> on branch <branch_name>

To merge:
  git checkout <base_branch> && git merge <worktree_branch>

Task status: completed
Tier 2 retro will fire automatically for this Loop2 task.
```
