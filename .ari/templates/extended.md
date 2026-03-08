---
id: {{request_id}}
request_id: {{request_id}}
created_at: {{iso_timestamp}}
status: extended
type: {{type}}
complexity: {{complexity}}
team_size: {{team_size}}
gaps_found: {{gaps_found}}
gaps_accepted: {{gaps_accepted}}
prior_learnings: {{prior_learnings_count}}
---

# {{title}}

## Problem Statement

{{problem_statement}}

## Context & Constraints

{{context_and_constraints}}

## Acceptance Criteria

{{acceptance_criteria}}

### Edge Cases

{{edge_cases}}

## Out of Scope

{{out_of_scope}}

## Dependencies & Assumptions

{{dependencies_and_assumptions}}

## Non-Functional Requirements

{{non_functional_requirements}}

## Extension Summary

**Team:** {{team_size}} ({{subagent_count}} subagents)
**Gaps found:** {{gaps_found}} ({{critical_count}} critical, {{notable_count}} notable, {{minor_count}} minor)
**Gaps accepted:** {{gaps_accepted}} of {{gaps_found}}

### Accepted Gaps

| # | Category | Severity | Description |
|---|----------|----------|-------------|
| {{accepted_gaps_table}} |

### Rejected Gaps

| # | Category | Severity | Description |
|---|----------|----------|-------------|
| {{rejected_gaps_table}} |
