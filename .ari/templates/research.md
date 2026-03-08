---
id: {{research_id}}
topic: "{{topic}}"
created_at: {{iso_timestamp}}
request_id: {{request_id_or_null}}
dimensions_covered: [conceptual, practical, current, contrarian, local]
overall_confidence: {{overall_confidence}}
sources_consulted: {{sources_consulted}}
iterations: {{iterations}}
youtube_available: {{youtube_available}}
---

# Research: {{topic}}

## Key Insights

{{#each key_insights}}
- **{{title}}** — {{summary}} `[{{confidence}}]`
{{/each}}

## Detailed Findings

### Conceptual
{{conceptual_findings}}

### Practical
{{practical_findings}}

### Current
{{current_findings}}

### Contrarian
{{contrarian_findings}}

### Local
{{local_findings}}

## Contradictions and Open Questions

### Contradictions
{{#each contradictions}}
- **{{claim_a}}** vs **{{claim_b}}** — {{context}}
{{/each}}

### Open Questions
{{#each open_questions}}
- {{question}}
{{/each}}

## Source Bibliography

| # | Source | Type | TRAAP Score | Confidence | Key Claim |
|---|--------|------|-------------|------------|-----------|
{{#each sources}}
| {{index}} | [{{title}}]({{url}}) | {{type}} | {{traap_score}}/5 | {{confidence}} | {{key_claim}} |
{{/each}}

## Methodology

- **Dimensions searched:** {{dimensions_list}}
- **Research angles:** {{angles_count}}
- **Subagents dispatched:** {{subagents_count}}
- **Gap-fill iterations:** {{iterations}}/3
- **Coverage assessment:**
  - Conceptual: {{conceptual_coverage}}
  - Practical: {{practical_coverage}}
  - Current: {{current_coverage}}
  - Contrarian: {{contrarian_coverage}}
  - Local: {{local_coverage}}
