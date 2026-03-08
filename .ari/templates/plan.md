---
id: {{request_id}}
request_id: {{request_id}}
created_at: {{iso_timestamp}}
status: {{decomposed_status}}
type: {{type}}
complexity: {{complexity}}
verdict: {{verdict}}
decomposition_depth: {{depth}}
parent_item_id: {{parent_id_or_null}}
total_sub_items: {{count_or_0}}
atomic_task_count: {{running_total}}
escalation_triggered: {{true_or_false}}
prior_learnings: {{count}}
---

# Decomposition Plan

## Verdict

**{{ATOMIC_OR_COMPOUND}}** — {{rationale}}

## Agent Deliberation

### PM Assessment
**Vote:** {{pm_vote}}
{{pm_rationale}}

### UX Assessment
**Vote:** {{ux_vote}}
{{ux_rationale}}

### Dev Assessment
**Vote:** {{dev_vote}}
{{dev_rationale}}

## Sub-Items

### Dependency DAG

| ID | Name | Depends On | Wave |
|----|------|------------|------|
{{dag_table_rows}}

### Wave Execution Order

{{wave_list}}

### Sub-Item Details

{{sub_item_sections}}
