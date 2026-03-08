---
id: {{task_id}}
request_id: {{request_id}}
created_at: {{iso_timestamp}}
status: setup
wave: {{wave_number}}
base_branch: {{base_branch_name}}
base_commit: {{base_commit_sha}}
branch: ari/{{request_id}}/{{task_id}}
worktree_path: .worktrees/{{task_id}}/
depends_on: [{{dependency_task_ids}}]
dependency_branches: [{{dependency_branches}}]
rebase_strategy: {{none|linear|fan-in}}
---

# Task Setup: {{task_id}}

## Task Summary

{{task_summary}}

## Worktree

- **Path**: `.worktrees/{{task_id}}/`
- **Branch**: `ari/{{request_id}}/{{task_id}}`
- **Base**: `{{base_branch_name}}` @ `{{base_commit_sha}}`

## Dependencies

{{dependencies_section}}

## Rebase Protocol

{{rebase_protocol_section}}

## Scope

{{scope_section}}

## Acceptance Criteria

{{acceptance_criteria_section}}
