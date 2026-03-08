#!/usr/bin/env python3
"""Generate structured subagent dispatch instructions for ari-research.

This script is NOT a workflow orchestrator (Pattern B). It handles one mechanical
step: generating identical-structure subagent prompts from a list of research
angles. The main SKILL.md (Pattern A) drives the overall research flow.

Usage:
    python3 .ari/skills/ari-research/scripts/dispatch_subagents.py \
        --topic "WebSocket vs SSE" \
        --angles 3 \
        --youtube supadata|mcp|unavailable \
        [--angle-labels "Performance,Browser support,Scalability"] \
        [--angle-queries "websocket vs sse performance,..."]
"""

import argparse
import sys
import textwrap


TRAAP_INSTRUCTION = textwrap.dedent("""\
    For EVERY source you use, evaluate using TRAAP:
    - Timeliness (0-1): Is it current enough?
    - Relevance (0-1): Directly addresses this angle?
    - Authority (0-1): Credible author/source?
    - Accuracy (0-1): Verifiable, consistent?
    - Purpose (0-1): Objective, not promotional?
    Report: source title, URL, type, TRAAP score (0-5), key claim.""")

OUTPUT_FORMAT = textwrap.dedent("""\
    Structure your output as:
    ## Findings for: {angle_label}
    ### Key Claims
    - [claim] `[confidence]` — [source]
    ### Sources
    | Source | Type | TRAAP | Key Claim |
    |--------|------|-------|-----------|
    | [title](url) | type | N/5 | claim |
    ### Gaps
    - [what could not be found or confirmed]""")


def web_research_prompt(topic: str, angle_label: str, angle_query: str) -> str:
    """Generate prompt for a web research subagent."""
    return textwrap.dedent(f"""\
        Research the following topic from a specific angle.

        TOPIC: {topic}
        ANGLE: {angle_label}
        SEARCH QUERIES TO START WITH: {angle_query}

        Instructions:
        1. Use WebSearch to find 3-5 high-quality sources for this angle.
        2. Use WebFetch to read the most promising 2-3 results in full.
        3. Extract concrete claims, data points, and examples.
        4. {TRAAP_INSTRUCTION}
        5. Identify what you could NOT find (gaps).

        {OUTPUT_FORMAT.format(angle_label=angle_label)}

        Keep total output under 4000 tokens.""")


def youtube_supadata_prompt(topic: str, angle_label: str, angle_query: str) -> str:
    """Generate prompt for a YouTube research subagent using Supadata API with local caching."""
    return textwrap.dedent(f"""\
        Research the following topic via YouTube video transcripts using the Supadata API.

        TOPIC: {topic}
        ANGLE: {angle_label}
        SEARCH QUERIES: {angle_query} site:youtube.com

        Instructions:
        1. Use WebSearch with "site:youtube.com" to find 2-3 relevant videos.
        2. For each video, extract the video ID from the URL (the `v=` parameter).
        3. Check if a cached transcript exists: use Glob for `.yt-transcripts/<video_id>.md`.
        4. If cached, read it with the Read tool — skip the API call.
        5. If NOT cached, fetch via Supadata API:
           a. Read the `.env` file to get the SUPADATA_API_KEY value.
           b. Use Bash: curl -s -H "x-api-key: KEY" "https://api.supadata.ai/v1/transcript?url=https://www.youtube.com/watch?v=VIDEO_ID&text=true"
           c. If the JSON response contains a "jobId" field (async processing for long videos), poll:
              curl -s -H "x-api-key: KEY" "https://api.supadata.ai/v1/transcript/JOB_ID"
              Retry every 3 seconds until status is "completed" (max 10 retries).
           d. Save the transcript to `.yt-transcripts/<video_id>.md` with this format:
              ---
              video_id: VIDEO_ID
              url: https://www.youtube.com/watch?v=VIDEO_ID
              fetched_at: ISO_8601_TIMESTAMP
              lang: LANGUAGE_CODE
              ---
              TRANSCRIPT_CONTENT
        6. Analyze transcripts for concrete claims, demonstrations, and expert opinions.
        7. {TRAAP_INSTRUCTION}
        8. Note: video sources are type "video". Authority = speaker credentials.

        IMPORTANT: Create the `.yt-transcripts/` directory if it doesn't exist before saving.

        {OUTPUT_FORMAT.format(angle_label=angle_label)}

        Keep total output under 4000 tokens.""")


def youtube_research_prompt(topic: str, angle_label: str, angle_query: str) -> str:
    """Generate prompt for a YouTube research subagent using MCP get_transcript."""
    return textwrap.dedent(f"""\
        Research the following topic via YouTube video transcripts.

        TOPIC: {topic}
        ANGLE: {angle_label}
        SEARCH QUERIES: {angle_query} site:youtube.com

        Instructions:
        1. Use WebSearch with "site:youtube.com" to find relevant videos.
        2. For the top 2-3 videos, use the get_transcript tool to fetch transcripts.
        3. Analyze transcripts for concrete claims, demonstrations, and expert opinions.
        4. {TRAAP_INSTRUCTION}
        5. Note: video sources are type "video". Authority = speaker credentials.

        {OUTPUT_FORMAT.format(angle_label=angle_label)}

        Keep total output under 4000 tokens.""")


def youtube_fallback_prompt(topic: str, angle_label: str, angle_query: str) -> str:
    """Generate prompt for YouTube fallback (no MCP) — web search only."""
    return textwrap.dedent(f"""\
        Search for YouTube video content about this topic (without transcript access).

        TOPIC: {topic}
        ANGLE: {angle_label}

        Instructions:
        1. Use WebSearch with "{angle_query} site:youtube.com" to find relevant videos.
        2. Use WebFetch on video pages to get descriptions, metadata, and comments.
        3. Extract what you can about the video's claims from descriptions and metadata.
        4. {TRAAP_INSTRUCTION}
        5. Note: without transcript access, confidence is inherently lower. Mark findings as `low` confidence unless corroborated by description text.

        {OUTPUT_FORMAT.format(angle_label=angle_label)}

        Keep total output under 3000 tokens.""")


def local_explorer_prompt(topic: str, angle_labels: list[str]) -> str:
    """Generate prompt for the local workspace explorer subagent."""
    angles_str = ", ".join(angle_labels)
    return textwrap.dedent(f"""\
        Search the local workspace and knowledge base for information relevant to this research topic.

        TOPIC: {topic}
        RESEARCH ANGLES: {angles_str}

        Instructions:
        1. Search `.ari-artifacts/knowledge/` for any prior research on this topic or related topics.
        2. Use Glob to find relevant files in the workspace (README, docs, configs, source code).
        3. Use Grep to search for topic-related keywords across the codebase.
        4. Read relevant files and extract findings.
        5. For each finding, note the file path and what it tells us about the topic.

        Structure your output as:
        ## Local Findings
        ### Prior Research
        - [findings from .ari-artifacts/knowledge/, or "None found"]
        ### Workspace Relevance
        - [file_path]: [what it tells us about the topic]
        ### Gaps
        - [what local context is missing]

        Keep total output under 3000 tokens.""")


def generate_dispatch(
    topic: str,
    num_angles: int,
    youtube_status: str,
    angle_labels: list[str],
    angle_queries: list[str],
) -> str:
    """Generate the full XML dispatch specification."""
    parts = []

    parts.append(f'<research_dispatch topic="{_escape_xml(topic)}" '
                 f'angles="{num_angles}" youtube="{youtube_status}">')
    parts.append("")

    # Web research subagents (1 per angle)
    for i in range(num_angles):
        label = angle_labels[i]
        query = angle_queries[i]
        prompt = web_research_prompt(topic, label, query)
        parts.append(f'  <subagent type="web_research" angle="{i + 1}" label="{_escape_xml(label)}">')
        parts.append(f"    <prompt>")
        parts.append(textwrap.indent(prompt.strip(), "      "))
        parts.append(f"    </prompt>")
        parts.append(f"  </subagent>")
        parts.append("")

    # YouTube subagents (1 per angle, type depends on transcript strategy)
    for i in range(num_angles):
        label = angle_labels[i]
        query = angle_queries[i]
        if youtube_status == "supadata":
            prompt = youtube_supadata_prompt(topic, label, query)
            yt_type = "youtube_supadata"
        elif youtube_status == "mcp":
            prompt = youtube_research_prompt(topic, label, query)
            yt_type = "youtube_transcript"
        else:
            prompt = youtube_fallback_prompt(topic, label, query)
            yt_type = "youtube_fallback"
        parts.append(f'  <subagent type="{yt_type}" angle="{i + 1}" label="{_escape_xml(label)}">')
        parts.append(f"    <prompt>")
        parts.append(textwrap.indent(prompt.strip(), "      "))
        parts.append(f"    </prompt>")
        parts.append(f"  </subagent>")
        parts.append("")

    # Local explorer (1 total)
    local_prompt = local_explorer_prompt(topic, angle_labels)
    parts.append('  <subagent type="local_explorer" angle="all">')
    parts.append(f"    <prompt>")
    parts.append(textwrap.indent(local_prompt.strip(), "      "))
    parts.append(f"    </prompt>")
    parts.append("  </subagent>")
    parts.append("")

    # Summary
    total = num_angles * 2 + 1  # web + youtube + local
    parts.append(f"  <dispatch_summary>")
    parts.append(f"    Total subagents: {total}")
    parts.append(f"    Web research: {num_angles}")
    parts.append(f"    YouTube ({youtube_status}): {num_angles}")
    parts.append(f"    Local explorer: 1")
    parts.append(f"  </dispatch_summary>")
    parts.append("")
    parts.append("</research_dispatch>")

    return "\n".join(parts)


def _escape_xml(s: str) -> str:
    """Escape XML special characters in attribute values."""
    return s.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")


def main():
    parser = argparse.ArgumentParser(
        description="Generate subagent dispatch instructions for ari-research."
    )
    parser.add_argument("--topic", required=True, help="Research topic")
    parser.add_argument("--angles", type=int, required=True, help="Number of research angles (1-7)")
    parser.add_argument(
        "--youtube",
        choices=["supadata", "mcp", "unavailable"],
        required=True,
        help="YouTube transcript strategy: supadata (API+cache), mcp (get_transcript tool), unavailable (web fallback)",
    )
    parser.add_argument(
        "--angle-labels",
        help="Comma-separated angle labels (e.g., 'Performance,Scalability')",
    )
    parser.add_argument(
        "--angle-queries",
        help="Comma-separated search queries (one per angle)",
    )
    args = parser.parse_args()

    if args.angles < 1 or args.angles > 7:
        print("ERROR: --angles must be between 1 and 7", file=sys.stderr)
        sys.exit(1)

    # Parse or generate default labels
    if args.angle_labels:
        labels = [l.strip() for l in args.angle_labels.split(",")]
    else:
        labels = [f"Angle {i + 1}" for i in range(args.angles)]

    if len(labels) != args.angles:
        print(
            f"ERROR: --angle-labels has {len(labels)} items but --angles is {args.angles}",
            file=sys.stderr,
        )
        sys.exit(1)

    # Parse or generate default queries
    if args.angle_queries:
        queries = [q.strip() for q in args.angle_queries.split(",")]
    else:
        queries = [f"{args.topic} {label.lower()}" for label in labels]

    if len(queries) != args.angles:
        print(
            f"ERROR: --angle-queries has {len(queries)} items but --angles is {args.angles}",
            file=sys.stderr,
        )
        sys.exit(1)

    print(generate_dispatch(args.topic, args.angles, args.youtube, labels, queries))


if __name__ == "__main__":
    main()
