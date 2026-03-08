---
id: {{task_id}}
request_id: {{request_id}}
created_at: {{iso_timestamp}}
status: {{status}}
complexity: {{complexity}}
plan_iterations:
  design_qr: {{design_qr_iterations}}
  code_qr: {{code_qr_iterations}}
  docs_qr: {{docs_qr_iterations}}
re_entry: {{false_or_from_review}}
force_proceeded:
  design: {{true_or_false}}
  code: {{true_or_false}}
  docs: {{true_or_false}}
waves: {{wave_count}}
---

# Implementation Plan: {{task_id}}

## Design

### Architecture Decisions

{{adr_sections_each_with_context_options_chosen_rationale_consequences}}

### Approach

{{approach_description}}

### Constraints

{{constraints_list}}

### Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
{{risk_table_rows}}

### Rejected Alternatives

{{rejected_alternatives_with_rationale}}

## Code Specifications

### Change Summary

| File | Action | Wave | Decision Ref | Intent |
|------|--------|------|-------------|--------|
{{file_change_summary_table}}

### File Specifications

{{file_spec_sections_with_strict_diff_format}}

## Documentation

### Documentation Amendments

{{doc_amendment_sections_each_with_file_change_type_rationale}}

## QR Summary

### Design QR
- Iterations: {{design_iterations}}/5
- Final verdict: {{pass_or_force_proceeded}}
- Findings addressed: {{count}}

### Code QR
- Iterations: {{code_iterations}}/5
- Final verdict: {{pass_or_force_proceeded}}
- Review mode: {{single_or_parallel}}
- Findings addressed: {{count}}

### Docs QR
- Iterations: {{docs_iterations}}/5
- Final verdict: {{pass_or_force_proceeded}}
- Findings addressed: {{count}}
