---
name: ari-research
description: Comprehensive multi-source research on any topic. Combines web search, YouTube transcripts, and local file exploration into a structured research artifact with per-source TRAAP evaluation and per-finding confidence levels.
disable-model-invocation: false
argument-hint: [topic] [--request-id REQ-...]
---

# ari-research

Multi-source research with parallel subagents, source evaluation, and structured synthesis.

Read `references/source-evaluation.md` before starting — it defines the TRAAP framework and confidence rubric used throughout this skill.

---

## 1. Input Handling

**Topic:** Use `$ARGUMENTS` if provided (strip any `--request-id` flag first). If no topic given, ask: "What topic would you like me to research?"

**Mode detection:**
- If `--request-id REQ-...` is present: **pipeline-linked mode**. Extract the request ID. Artifact will be stored alongside other request artifacts.
- Otherwise: **standalone mode**. Artifact will be stored in the knowledge base.

**YouTube transcript detection (check in this order):**

1. Read the `.env` file and check for a `SUPADATA_API_KEY` value. If present and non-empty → `youtube: supadata`.
2. Else, check if the `get_transcript` tool is available in the current session → `youtube: mcp`.
3. Otherwise → `youtube: unavailable`.

Record the result. Do NOT ask the user to install anything — gracefully degrade.

**Transcript cache:** When `youtube: supadata`, transcripts are cached in `.yt-transcripts/<video_id>.md`. Subagents check this cache before making API calls. This reduces latency and API costs across research sessions.

---

## 2. Topic Decomposition

Analyze the topic across **five research dimensions**:

| Dimension | Focus | Example angles |
|-----------|-------|---------------|
| **CONCEPTUAL** | Foundational concepts, definitions, theory | "What is X?", "How does X work?" |
| **PRACTICAL** | Real-world implementations, case studies, benchmarks | "Who uses X?", "X vs Y performance" |
| **CURRENT** | Latest developments, state of the art, trends | "X in 2026", "latest X developments" |
| **CONTRARIAN** | Criticisms, limitations, alternatives, failure modes | "X drawbacks", "why not X", "X alternatives" |
| **LOCAL** | Relevant code, docs, config, prior research in workspace | (handled by local explorer subagent) |

**Generate 3-5 research angles** (never more than 7). Each angle should:
- Map to one or more dimensions
- Have 1-2 specific search queries
- Be distinct from other angles (no overlap)

**If more than 7 angles emerge:** the topic is too broad. Ask the user to narrow the scope before proceeding.

**Present the research plan to the user:**
```
Research Plan for: [topic]

Angles:
1. [angle label] — [search queries] (dimensions: CONCEPTUAL, PRACTICAL)
2. [angle label] — [search queries] (dimensions: CURRENT)
3. ...

YouTube transcripts: [supadata (API + cache) / mcp (get_transcript) / unavailable — web metadata fallback]
Estimated subagents: [N]

Proceed? (y/narrow scope/abort)
```

Wait for user confirmation before proceeding. This is a **mandatory human checkpoint**.

---

## 3. Parallel Research Dispatch

### 3a. Generate dispatch specification

Run the dispatch script:

```bash
python3 .ari/skills/ari-research/scripts/dispatch_subagents.py \
    --topic "<topic>" \
    --angles <N> \
    --youtube <supadata|mcp|unavailable> \
    --angle-labels "<label1>,<label2>,..." \
    --angle-queries "<query1>,<query2>,..."
```

The script outputs XML with structured prompts for each subagent.

### 3b. Launch subagents

For each `<subagent>` in the dispatch output, launch a Task subagent:

- **Web research subagents** (`type="web_research"`): Use `subagent_type: "general-purpose"`. These use WebSearch and WebFetch.
- **YouTube Supadata subagents** (`type="youtube_supadata"`): Use `subagent_type: "general-purpose"`. These check the `.yt-transcripts/` cache first, then fetch via Supadata API if needed. Transcripts are saved to `.yt-transcripts/<video_id>.md` for future reuse.
- **YouTube MCP subagents** (`type="youtube_transcript"`): Use `subagent_type: "general-purpose"`. These use the `get_transcript` MCP tool.
- **YouTube fallback subagents** (`type="youtube_fallback"`): Use `subagent_type: "general-purpose"`. These use WebSearch with `site:youtube.com` and WebFetch.
- **Local explorer** (`type="local_explorer"`): Use `subagent_type: "Explore"` with thoroughness "very thorough".

**Launch ALL subagents in parallel** — use a single message with multiple Task tool calls. Do not arit for one before launching the next.

---

## 4. Collect and Deduplicate

As subagent results return, build a consolidated findings table:

### 4a. Extract structured findings
From each subagent result, extract:
- Claims with confidence levels
- Sources with TRAAP scores
- Identified gaps

### 4b. Cross-reference
- **Multi-source claims:** If 2+ subagents report the same claim independently → raise confidence to `high` (or `verified` if 3+)
- **Contradictions:** If subagents report conflicting claims → flag as contradiction, keep both with sources
- **Unique findings:** Claims from a single subagent → keep at subagent-assigned confidence

### 4c. Dimension coverage check
Map all findings to their dimensions. Assess coverage per dimension:

| Coverage | Criteria |
|----------|----------|
| `strong` | 3+ findings with `high`/`verified` confidence |
| `adequate` | 2+ findings with `medium`+ confidence |
| `thin` | 1 finding, or only `low` confidence findings |
| `none` | No findings for this dimension |

---

## 5. Gap-Fill Iteration

**If any dimension has coverage `none` or `thin` AND iteration count < 3:**

1. Identify the weakest dimensions
2. Formulate 1-2 targeted search queries for each gap
3. Execute searches directly (main agent, NOT subagents — too much overhead for gap-filling)
4. Use WebSearch and WebFetch for each query
5. Apply TRAAP evaluation to new sources
6. Update the findings table and re-assess coverage
7. Increment iteration counter

**Proceed to synthesis when:**
- All dimensions are `adequate` or `strong`, OR
- 3 gap-fill iterations have been exhausted

Report any dimensions still at `thin`/`none` — they will be flagged in the artifact.

---

## 6. Synthesis and Artifact Generation

Read the template at `.ari/templates/research.md`.

### 6a. Key Insights
Extract the **top 3-5 insights** from the consolidated findings. Each insight should:
- Synthesize across multiple sources (not just repeat one source)
- Include a confidence level
- Be actionable or decision-relevant

### 6b. Detailed Findings
Organize all findings by dimension (Conceptual, Practical, Current, Contrarian, Local). Within each dimension:
- Lead with the strongest findings (highest confidence first)
- Include specific data points, not just summaries
- Cite sources inline: `[Source Title](url) [TRAAP: N/5]`

### 6c. Contradictions and Open Questions
- List all contradictions found during cross-referencing
- List questions that emerged but could not be answered
- These are valuable outputs — do not omit them to make the research look "complete"

### 6d. Source Bibliography
Build the full source table with:
- Source title and URL
- Source type (docs, paper, article, video, repo, forum, local)
- TRAAP score
- Confidence contribution
- Key claim

### 6e. Methodology
Fill in the methodology section: dimensions searched, angles count, subagents dispatched, gap-fill iterations, per-dimension coverage assessment.

### 6f. Frontmatter

Generate the YAML frontmatter:

```yaml
---
id: research-<YYYYMMDD>-<slug>
topic: "<topic>"
created_at: <ISO 8601>
request_id: <request_id or null>
dimensions_covered: [conceptual, practical, current, contrarian, local]
overall_confidence: <low|medium|high|verified>
sources_consulted: <count>
iterations: <gap-fill iteration count>
youtube_available: <true|false>
---
```

**Overall confidence** follows the rules in `references/source-evaluation.md`:
- Any dimension `none` → overall `low`
- Any dimension `thin` → overall capped at `medium`
- Otherwise → minimum of per-dimension confidence levels

---

## 7. Artifact Storage

Write the completed research artifact:

- **Standalone mode:** `.ari-artifacts/knowledge/research/<YYYYMMDD>-<slug>/research.md`
- **Pipeline-linked mode:** `.ari-artifacts/artifacts/<request_id>/research.md`

Create directories as needed. If `.ari-artifacts/` doesn't exist, create the full directory structure:
```
.ari-artifacts/{artifacts,knowledge,state}/
```

---

## 8. Breadcrumb

Report to the user:

```
Research complete: [topic]

Artifact: [path to research.md]
Sources consulted: [count]
Overall confidence: [level]
Dimensions: conceptual [coverage] | practical [coverage] | current [coverage] | contrarian [coverage] | local [coverage]

[If any dimension is thin/none:]
Note: [dimension] coverage is [thin/none]. Consider targeted follow-up research.

Suggested next step:
- [Standalone] Run /ari-new to start a request based on these findings
- [Pipeline-linked] Continue with the next pipeline skill for REQ-...
```
