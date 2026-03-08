---
id: {{task_id}}
request_id: {{request_id}}
created_at: {{iso_timestamp}}
status: completed
type: {{type}}
complexity: {{complexity}}
changelog_category: {{changelog_category}}
docs_verified: {{docs_verified_count}}
docs_supplemented: {{docs_supplemented_count}}
docs_unresolved: {{docs_unresolved_count}}
---

# Documentation Summary

## Task Overview

{{task_overview}}

## Changes Made

{{changes_summary}}

## Documentation Coverage

### Verified Amendments

{{verified_amendments_table}}

### Supplemented Amendments

{{supplemented_amendments_table_or_none}}

### Unresolved Gaps

{{unresolved_gaps_or_none}}

## Changelog Entry

### {{changelog_category}}
- {{changelog_description}} (`{{request_id}}`)

## Artifact Chain

| Artifact | Path |
|----------|------|
| Request | `artifacts/{{request_id}}/request.md` |
| Definition | `artifacts/{{request_id}}/definition.md` |
| Refined | `artifacts/{{request_id}}/refined.md` |
| Extended | `artifacts/{{request_id}}/extended.md` |
| Challenge | `artifacts/{{request_id}}/challenge.md` |
| Plan | `artifacts/{{request_id}}/plan.md` |
| Impl. Plan | `artifacts/{{request_id}}/tasks/{{task_id}}/implementation-plan.md` |
| Execution Log | `artifacts/{{request_id}}/tasks/{{task_id}}/execution-log.md` |
| Review | `artifacts/{{request_id}}/tasks/{{task_id}}/review.md` |
| **Documentation** | `artifacts/{{request_id}}/tasks/{{task_id}}/documentation.md` |
