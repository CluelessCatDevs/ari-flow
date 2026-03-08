# ari-research — Design Rationale

## Why Pattern A with a dispatch script?

Research is inherently exploratory and judgment-heavy. Every session differs in which sources matter, how deep to go, which angles to pursue. This is the quintessential Pattern A (instruction-based) profile — the agent needs freedom to adapt.

The one exception is subagent dispatch: generating N identical-structure prompts is mechanical. A Python script prevents prompt drift across subagents (each gets exactly the same TRAAP instructions, output format, and token limits). This is not Pattern B — the script handles one step, not the full workflow.

## Why five dimensions?

The five-dimension framework (Conceptual, Practical, Current, Contrarian, Local) forces breadth. Without it, research naturally tunnels into whatever angle the first few search results happen to cover. The CONTRARIAN dimension specifically counteracts anchoring bias — it requires actively searching for criticisms and alternatives.

The LOCAL dimension exists because useful context often already exists in the workspace. Prior research in `.ari-artifacts/knowledge/`, relevant code, configuration files — these provide grounding that web sources cannot.

## Why TRAAP evaluation?

Source evaluation is critical for research quality but agents tend to treat all sources equally. TRAAP (Timeliness, Relevance, Authority, Accuracy, Purpose) provides a structured framework that forces per-source assessment. The numerical score (0-5) enables comparison and the confidence rubric turns source quality into finding quality.

The framework comes from information literacy research and is widely used in academic settings.

## Why per-finding confidence levels?

Research without confidence levels is misleading. A single blog post and three peer-reviewed papers should not carry equal weight. The four-level system (low, medium, high, verified) maps directly to source corroboration:
- `verified`: 3+ independent sources, at least 2 authoritative
- `high`: 2 independent sources corroborate
- `medium`: single authoritative source
- `low`: single weak source or conflicting evidence

## Why gap-fill iteration?

First-pass research rarely covers all dimensions evenly. The gap-fill loop (max 3 iterations) targets the weakest dimensions with focused searches. Key constraints:
- Main agent only (no subagents) — keeps overhead proportional to the gap
- Max 3 iterations — prevents infinite research loops
- Must report remaining gaps — the artifact acknowledges what it doesn't know

## Why a mandatory human checkpoint?

The research plan checkpoint (step 2) serves two purposes:
1. The user can redirect research angles before subagent costs are incurred
2. It catches overly broad topics (>7 angles) before they consume excessive context

## YouTube integration: three-tier strategy

YouTube transcripts are valuable for technical topics (conference talks, tutorials, expert opinions). The skill uses a three-tier strategy for transcript access:

1. **Supadata API (primary):** If `SUPADATA_API_KEY` is set in `.env`, subagents call the Supadata REST API (`GET https://api.supadata.ai/v1/transcript?url=...&text=true`). Transcripts are cached in `.yt-transcripts/<video_id>.md` — subagents check the cache before making API calls. This reduces latency and API costs across research sessions. For long videos (>20 min), the API returns a job ID for async processing; subagents poll until complete.

2. **MCP get_transcript (secondary):** If no Supadata key but the `get_transcript` MCP tool is available, subagents use it directly. No caching in this path.

3. **Web metadata fallback (tertiary):** If neither is available, subagents search `site:youtube.com` and scrape video pages for descriptions and metadata. Findings from this path are marked `low` confidence.

Transcripts are always analyzed inside subagents to prevent context overflow — a single transcript can be 25K+ tokens. The `.yt-transcripts/` cache is gitignored (transcripts can be large and may contain copyrighted text).

## Edge cases and failure modes

**Topic too broad:** If decomposition produces >7 angles, the skill asks the user to narrow scope. This prevents context overflow from too many subagents.

**All subagents fail:** If web search returns no results (rare), the skill falls back to local exploration only and reports `thin`/`none` coverage for web-dependent dimensions.

**Conflicting sources:** Contradictions are a feature, not a failure. They're logged in the artifact's Contradictions section with both sources cited. The skill does not resolve contradictions — it surfaces them for human judgment.

**Prior research exists:** The local explorer checks `.ari-artifacts/knowledge/research/` for prior work on the topic. Existing research is incorporated as a LOCAL finding, not duplicated.
