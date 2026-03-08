---
id: {{request_id}}
request_id: {{request_id}}
created_at: {{iso_timestamp}}
status: {{status}}
verdict: {{verdict}}
type: {{type}}
complexity: {{complexity}}
iteration: {{iteration}}
challengers: [product, engineering, specification]
vision_source: {{vision_source}}
vision_available: {{vision_available}}
---

# Challenge Report: {{request_id}}

## Verdict Summary

**Verdict: {{verdict}}**

{{verdict_rationale}}

## Vision Context

**Source:** {{vision_source}}
**Available:** {{vision_available}}

{{vision_summary}}

## Product Challenge

{{product_challenge_findings}}

## Engineering Challenge

{{engineering_challenge_findings}}

## Specification Challenge

{{specification_challenge_findings}}

## Consolidated Issues

Issues deduplicated across challengers, sorted by severity.

### Critical

{{critical_issues}}

### Major

{{major_issues}}

### Minor

{{minor_issues}}

## Disagreements

{{challenger_disagreements}}

## Revision Guidance

{{revision_guidance}}

## Abort Rationale

{{abort_rationale}}

## Methodology

- **Challengers dispatched:** product, engineering, specification
- **Vision source:** {{vision_source}}
- **Vision available:** {{vision_available}}
- **Complexity calibration:** {{complexity}}
- **Iteration:** {{iteration}}
