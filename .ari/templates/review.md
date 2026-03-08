---
id:
request_id:
task_id:
created_at:
status:
verdict:
raw_verdict:
complexity:
iteration:
deescalation_threshold:
reviewers: [spec-compliance, code-quality, docs-quality]
prechecks_passed:
---

# Review Report: {{task_id}}

## Verdict Summary

**Verdict: {{verdict}}**

{{verdict_rationale}}

## Deterministic Checks

| Check | Command | Result | Notes |
|-------|---------|--------|-------|
| Build | {{build_command}} | {{build_result}} | |
| Lint | {{lint_command}} | {{lint_result}} | |
| Tests | {{test_command}} | {{test_result}} | |

{{precheck_failure_output}}

## Spec Compliance Review

{{spec_compliance_findings}}

## Code Quality Review

{{code_quality_findings}}

## Documentation Quality Review

{{docs_quality_findings}}

## Consolidated Issues

Issues deduplicated across reviewers, sorted by severity.

### Critical

{{critical_issues}}

### Major

{{major_issues}}

### Minor

{{minor_issues}}

### Cosmetic

{{cosmetic_issues}}

## Disagreements

{{reviewer_disagreements}}

## Spec Mismatch Alert

{{spec_mismatch_details}}

## Re-execution Guidance

{{reexecution_guidance}}

## Re-planning Guidance

{{replanning_guidance}}

## Methodology

- **Pre-checks:** build ({{build_result}}), lint ({{lint_result}}), tests ({{test_result}})
- **Reviewers dispatched:** spec-compliance, code-quality, docs-quality
- **Complexity:** {{complexity}}
- **Iteration:** {{iteration}}
- **Deescalation threshold:** {{deescalation_threshold}}
- **Raw verdict:** {{raw_verdict}}
- **Final verdict:** {{verdict}}
