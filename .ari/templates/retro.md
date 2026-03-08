---
id: {{retro_id}}
request_id: {{request_id}}
task_id: {{task_id_or_null}}
scope_type: {{loop1|loop2}}
created_at: {{iso_timestamp}}
severity: {{routine|notable|critical}}
categories:
  - {{category}}
tags:
  - {{tag}}
effective_patterns_count: {{count}}
prevention_rules_count: {{count}}
tier1_quality: {{all-good|mixed|low-quality}}
tier1_entries_analyzed: {{count}}
artifacts_analyzed: {{count}}
analyzers_succeeded: {{count_out_of_5}}
layer_routing:
  layer2_candidates: {{count}}
  layer3_candidates: {{count}}
---

# Retrospective: {{scope_id}}

## Narrative

{{narrative — 3-5 sentences reconstructing what happened, from Context Analyzer}}

## Divergences

{{divergences — max 5 bullets, each: expected vs actual with evidence, from Context Analyzer}}

## Effective Patterns

{{for each pattern: name, description (2 sentences), applicability (local|skill-level|universal), target skill, evidence — from Solution Extractor}}

## Failures and Near-Misses

{{for each: what happened (2 sentences), category code, root cause, prevention rule, target skill, detection signal, severity, evidence — from Prevention Strategist}}

## Process Gaps

{{for each: description, affected skills, prevention, severity — from Prevention Strategist}}

## Related Knowledge

{{related retros with connection type, recurring themes with occurrence count, contradictions, knowledge gaps — from Related Docs Finder}}

## Layer Routing

### Layer 2 Candidates (skill-embedded)

{{for each: target skill, rule, category, severity, detection signal — from Category Classifier}}

### Layer 3 Candidates (folder-level)

{{for each: target directory, finding, prevention — from Category Classifier}}

## Methodology

- **Scope:** {{scope_type}} — {{scope_id}}
- **Analyzers dispatched:** {{list of 5, or note missing ones}}
- **Tier 1 quality:** {{quality assessment}}
- **Artifacts reviewed:** {{count and list}}
- **Missing perspectives:** {{any failed analyzers, or "None"}}
