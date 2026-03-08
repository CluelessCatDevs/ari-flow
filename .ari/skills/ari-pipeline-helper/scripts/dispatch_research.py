#!/usr/bin/env python3
"""Generate structured subagent dispatch instructions for ari-pipeline-helper.

This script is NOT a workflow orchestrator (Pattern B). It handles one mechanical
step: generating identical-structure subagent prompts for the four research
subagents. The main SKILL.md (Pattern A) drives the overall flow.

Usage:
    python3 .ari/skills/ari-pipeline-helper/scripts/dispatch_research.py \
        --step "ari-plan" \
        --archetype "Planning"
"""

import argparse
import json
import sys
import textwrap


# Maps archetypes to their primary and secondary repo paths
ARCHETYPE_REPOS = {
    "Specification": {
        "primary": [
            "02-Workflows-and-Knowledge-Guides/EveryInc--compound-engineering-plugin",
            "02-Workflows-and-Knowledge-Guides/tony--claude-code-riper-5",
        ],
        "key_repo": "02-Workflows-and-Knowledge-Guides/EveryInc--compound-engineering-plugin",
        "search_terms": ["spec", "refine", "requirement", "gap", "extend"],
    },
    "Challenge/Review": {
        "primary": [
            "01-Agent-Skills/obra--superpowers",
            "02-Workflows-and-Knowledge-Guides/OneRedOak--claude-code-workflows",
        ],
        "key_repo": "01-Agent-Skills/obra--superpowers",
        "search_terms": ["review", "challenge", "validate", "checklist", "verdict"],
    },
    "Decomposition": {
        "primary": [
            "02-Workflows-and-Knowledge-Guides/EveryInc--compound-engineering-plugin",
            "02-Workflows-and-Knowledge-Guides/tony--claude-code-riper-5",
        ],
        "key_repo": "02-Workflows-and-Knowledge-Guides/EveryInc--compound-engineering-plugin",
        "search_terms": ["decompose", "breakdown", "task", "subtask", "DAG", "atomic"],
    },
    "Planning": {
        "primary": [
            "02-Workflows-and-Knowledge-Guides/EveryInc--compound-engineering-plugin",
            "01-Agent-Skills/vercel-labs--agent-skills",
        ],
        "key_repo": "02-Workflows-and-Knowledge-Guides/EveryInc--compound-engineering-plugin",
        "search_terms": ["plan", "architecture", "design", "decision", "change spec", "QR"],
    },
    "Execution": {
        "primary": [
            "02-Workflows-and-Knowledge-Guides/EveryInc--compound-engineering-plugin",
            "01-Agent-Skills/vercel-labs--agent-skills",
        ],
        "key_repo": "01-Agent-Skills/vercel-labs--agent-skills",
        "search_terms": ["execute", "implement", "wave", "apply", "code generation"],
    },
    "Documentation": {
        "primary": [
            "02-Workflows-and-Knowledge-Guides/EveryInc--compound-engineering-plugin",
        ],
        "key_repo": "02-Workflows-and-Knowledge-Guides/EveryInc--compound-engineering-plugin",
        "search_terms": ["document", "changelog", "knowledge", "capture", "README"],
    },
    "Retrospective": {
        "primary": [
            "02-Workflows-and-Knowledge-Guides/EveryInc--compound-engineering-plugin",
            "01-Agent-Skills/obra--superpowers",
        ],
        "key_repo": "02-Workflows-and-Knowledge-Guides/EveryInc--compound-engineering-plugin",
        "search_terms": ["retro", "knowledge", "compound", "failure", "memory", "learn"],
    },
}

# Always included in searches
UNIVERSAL_REPO = "08-Tooling-Config-Managers/solatis--claude-config"
AWESOME_CC_BASE = "/Users/bobbelcher/Documents/GitHub/awesome-cc"
ARI_SKILLS_BASE = "/Users/bobbelcher/Documents/GitHub/ari-skills"


def reference_repo_explorer_prompt(step: str, archetype: str, repos: list[str], search_terms: list[str]) -> str:
    """Prompt for the Reference Repo Explorer subagent."""
    repo_paths = "\n".join(f"  - {AWESOME_CC_BASE}/{r}" for r in repos)
    terms = ", ".join(f'"{t}"' for t in search_terms)
    return textwrap.dedent(f"""\
        Search reference repos for patterns relevant to building the `{step}` pipeline skill.

        STEP: {step}
        ARCHETYPE: {archetype}

        REPOS TO SEARCH (in order of relevance):
{repo_paths}
          - {AWESOME_CC_BASE}/{UNIVERSAL_REPO}

        SEARCH TERMS: {terms}

        Instructions:
        1. Use Glob to find skill definitions, workflow configs, and relevant markdown files in each repo.
        2. Use Grep to search for the listed terms across the repos.
        3. Read the most promising files (SKILL.md, CLAUDE.md, workflow scripts, agent definitions).
        4. For each pattern found, critically evaluate:
           - Does this pattern fit the `{step}` step's function?
           - What's good about it? What would you keep?
           - What doesn't work for our pipeline's state transition model?
           - How would it need to be adapted?
        5. Pay special attention to: skill structure, orchestration approach, subagent patterns, QR gates, verdict protocols.

        Structure your output as:
        ## Reference Patterns for {step}

        ### [Repo Name] — [Pattern Name]
        - **What it does:** [brief description]
        - **File:** [path]
        - **Fits because:** [why this is relevant]
        - **Doesn't fit because:** [what would need to change]
        - **Adaptation needed:** [how to adapt for our pipeline]

        ### Summary
        - Top 3 patterns worth adopting
        - Patterns to avoid (looked relevant but don't fit)

        Keep total output under 4000 tokens.""")


def key_repo_deep_diver_prompt(step: str, archetype: str, key_repo: str, search_terms: list[str]) -> str:
    """Prompt for the Key Repo Deep-Diver subagent."""
    terms = ", ".join(f'"{t}"' for t in search_terms)
    return textwrap.dedent(f"""\
        Deep-dive into the most relevant reference repo for building the `{step}` pipeline skill.

        STEP: {step}
        ARCHETYPE: {archetype}
        REPO: {AWESOME_CC_BASE}/{key_repo}

        SEARCH TERMS: {terms}

        Instructions:
        1. Start by reading the repo's top-level README or CLAUDE.md to understand its structure.
        2. Use Glob to map the repo's file structure — look for skill definitions, workflows, scripts, templates.
        3. Find the files most relevant to the `{step}` step's function (based on archetype: {archetype}).
        4. Read those files in depth — extract concrete, reusable patterns with exact file paths.
        5. For each pattern, evaluate:
           - Is the pattern self-contained or does it depend on the repo's framework?
           - How complex is it? Could it be simplified for our use case?
           - Does it handle state transitions, error cases, iteration limits?
        6. Look specifically for: prompt templates, script patterns, agent definitions, output formats.

        Structure your output as:
        ## Deep Dive: {key_repo.split('/')[-1]}

        ### Repo Structure
        [Key directories and their purpose]

        ### Extracted Patterns
        For each relevant pattern:
        - **Pattern:** [name]
        - **File:** [exact path within repo]
        - **Code/Prompt snippet:** [the relevant excerpt, max 20 lines]
        - **Reusability:** [self-contained / needs-adaptation / framework-dependent]
        - **Relevance to {step}:** [specific connection]

        ### Recommendations
        - What to adopt (with confidence level)
        - What to skip (with reason)

        Keep total output under 4000 tokens.""")


def web_best_practices_prompt(step: str, archetype: str) -> str:
    """Prompt for the Web Best Practices subagent."""
    # Map archetypes to specific web search queries
    search_queries = {
        "Specification": [
            f"software specification refinement best practices 2026",
            f"requirements gap analysis techniques 2026",
            f"expert language specification writing 2026",
        ],
        "Challenge/Review": [
            f"code review automation best practices 2026",
            f"adversarial specification review techniques 2026",
            f"quality gate patterns in CI/CD 2026",
        ],
        "Decomposition": [
            f"task decomposition best practices software engineering 2026",
            f"work breakdown structure patterns 2026",
            f"atomic task definition guidelines 2026",
        ],
        "Planning": [
            f"AI-assisted software planning patterns 2026",
            f"architecture decision record best practices 2026",
            f"implementation plan quality gates 2026",
        ],
        "Execution": [
            f"AI code generation orchestration patterns 2026",
            f"wave-based implementation strategies 2026",
            f"code generation quality assurance 2026",
        ],
        "Documentation": [
            f"automated documentation generation best practices 2026",
            f"knowledge capture patterns software engineering 2026",
            f"changelog generation automation 2026",
        ],
        "Retrospective": [
            f"automated retrospective knowledge capture 2026",
            f"failure memory patterns in AI systems 2026",
            f"knowledge compounding software development 2026",
        ],
    }

    queries = search_queries.get(archetype, [
        f"{step} best practices software engineering 2026",
        f"{archetype.lower()} automation patterns 2026",
        f"AI agent {archetype.lower()} workflow 2026",
    ])

    queries_str = "\n".join(f"  {i+1}. {q}" for i, q in enumerate(queries))

    return textwrap.dedent(f"""\
        Research best practices for building the `{step}` pipeline skill.

        STEP: {step}
        ARCHETYPE: {archetype}

        SEARCH QUERIES (perform 3-5 searches):
{queries_str}

        Instructions:
        1. Use WebSearch for each query above. Add 1-2 more queries based on initial findings.
        2. **Recency filter:** Strongly prefer sources from 2025-2026. AI tooling and agentic patterns evolve fast — discard results older than 2024 unless they describe timeless fundamentals.
        3. For the top results, use WebFetch to read the full content.
        4. Extract concrete, actionable practices — not generic advice.
        5. Focus on practices that would influence the SKILL design:
           - How should the skill structure its workflow?
           - What quality checks are essential?
           - What failure modes are common?
           - What patterns improve output quality?
        6. Evaluate each practice: is it applicable to an AI agent skill, or only to human processes?

        Structure your output as:
        ## Best Practices for {step}

        ### High-Relevance Practices
        For each practice:
        - **Practice:** [name]
        - **Source:** [title](url)
        - **Key insight:** [what this means for our skill design]
        - **Applicability:** [directly applicable / needs adaptation / informational only]

        ### Common Failure Modes
        - [failure mode] — [how to prevent in skill design]

        ### Design Recommendations
        - Top 3 practices to incorporate into {step}
        - Practices that sound good but don't apply to AI agent workflows

        Keep total output under 4000 tokens.""")


def existing_skills_scanner_prompt(step: str, archetype: str) -> str:
    """Prompt for the Existing Skills Scanner subagent."""
    return textwrap.dedent(f"""\
        Scan existing skills and the full awesome-cc collection for reusable patterns applicable to building the `{step}` pipeline skill.

        STEP: {step}
        ARCHETYPE: {archetype}

        LOCATIONS TO SCAN (in priority order):
          1. Already-built pipeline skills: {ARI_SKILLS_BASE}/.ari/skills/
          2. Full awesome-cc collection: {AWESOME_CC_BASE}/
             Key directories to search:
             - 01-Agent-Skills/ — skill definitions, agent patterns
             - 02-Workflows-and-Knowledge-Guides/ — workflow orchestration, knowledge systems
             - 08-Tooling-Config-Managers/ — config patterns, skill workflows (incl. solatis/claude-config)
             - 11-Slash-Commands/ — slash command patterns
             - 12-CLAUDE-md-Files/ — CLAUDE.md patterns, knowledge architecture
             Also check if relevant:
             - 04-Tooling-General/ — general tooling patterns
             - 07-Tooling-Orchestrators/ — orchestration patterns
             - 10-Hooks/ — hook patterns (if step involves automation triggers)

        Instructions:
        1. List all skills in `.ari/skills/` — read each CLAUDE.md to understand what they do.
        2. For skills with similar archetypes (based on step-registry.md), read their SKILL.md.
        3. Identify reusable patterns from built skills:
           - Input handling patterns (argument parsing, state validation)
           - Subagent dispatch patterns (how they launch and collect subagent results)
           - Artifact writing patterns (template usage, frontmatter conventions)
           - State update patterns (how they read/write requests.json)
           - Breadcrumb patterns (completion messages, next-step guidance)
           - Retro integration (Tier 1 capture at end of skill)
        4. Scan awesome-cc broadly. Use Glob to find SKILL.md, CLAUDE.md, AGENTS.md, and
           workflow script files across the collection. Use Grep to search for terms related
           to the step's function ({archetype.lower()}, {step.replace("ari-", "")}).
        5. For each external pattern found, assess:
           - Can it be imported/adapted, or is it too framework-specific?
           - Does it bring a novel approach not seen in our built skills?
           - Would it compose well with our pipeline's state transition model?

        Structure your output as:
        ## Existing Skills Analysis for {step}

        ### Built Skills — Reusable Patterns
        For each relevant pattern:
        - **Skill:** [skill name]
        - **Pattern:** [what's reusable]
        - **File:** [path]
        - **Adaptation:** [use as-is / modify / inspiration only]

        ### External Skills — Import Candidates
        For each candidate (from ANY awesome-cc repo):
        - **Source:** [repo path / skill name]
        - **What it does:** [brief description]
        - **Import strategy:** [adapt / compose / reference only]
        - **Fit assessment:** [why it fits or doesn't fit {step}]

        ### Template Patterns
        - Common structures across existing skills that {step} should follow
        - Deviations that would be justified for {step}

        Keep total output under 4000 tokens.""")


def generate_dispatch(step: str, archetype: str) -> str:
    """Generate the full XML dispatch specification."""
    arch_config = ARCHETYPE_REPOS.get(archetype)
    if not arch_config:
        # Fallback for unknown archetypes
        arch_config = {
            "primary": [list(ARCHETYPE_REPOS.values())[0]["primary"][0]],
            "key_repo": list(ARCHETYPE_REPOS.values())[0]["key_repo"],
            "search_terms": [step.replace("ari-", ""), archetype.lower()],
        }

    repos = arch_config["primary"]
    key_repo = arch_config["key_repo"]
    search_terms = arch_config["search_terms"]

    parts = []
    parts.append(f'<pipeline_research_dispatch step="{_escape_xml(step)}" archetype="{_escape_xml(archetype)}">')
    parts.append("")

    # Subagent 1: Reference Repo Explorer
    prompt1 = reference_repo_explorer_prompt(step, archetype, repos, search_terms)
    parts.append(f'  <subagent type="reference_repo_explorer" agent_type="Explore">')
    parts.append(f'    <description>Search reference repos for {step} patterns</description>')
    parts.append(f"    <prompt>")
    parts.append(textwrap.indent(prompt1.strip(), "      "))
    parts.append(f"    </prompt>")
    parts.append(f"  </subagent>")
    parts.append("")

    # Subagent 2: Key Repo Deep-Diver
    prompt2 = key_repo_deep_diver_prompt(step, archetype, key_repo, search_terms)
    parts.append(f'  <subagent type="key_repo_deep_diver" agent_type="Explore">')
    parts.append(f'    <description>Deep-dive into {key_repo.split("/")[-1]} for {step}</description>')
    parts.append(f"    <prompt>")
    parts.append(textwrap.indent(prompt2.strip(), "      "))
    parts.append(f"    </prompt>")
    parts.append(f"  </subagent>")
    parts.append("")

    # Subagent 3: Web Best Practices
    prompt3 = web_best_practices_prompt(step, archetype)
    parts.append(f'  <subagent type="web_best_practices" agent_type="general-purpose">')
    parts.append(f'    <description>Web research on {step} best practices</description>')
    parts.append(f"    <prompt>")
    parts.append(textwrap.indent(prompt3.strip(), "      "))
    parts.append(f"    </prompt>")
    parts.append(f"  </subagent>")
    parts.append("")

    # Subagent 4: Existing Skills Scanner
    prompt4 = existing_skills_scanner_prompt(step, archetype)
    parts.append(f'  <subagent type="existing_skills_scanner" agent_type="Explore">')
    parts.append(f'    <description>Scan existing skills for {step} patterns</description>')
    parts.append(f"    <prompt>")
    parts.append(textwrap.indent(prompt4.strip(), "      "))
    parts.append(f"    </prompt>")
    parts.append(f"  </subagent>")
    parts.append("")

    # Summary
    parts.append(f"  <dispatch_summary>")
    parts.append(f"    Total subagents: 4")
    parts.append(f"    Reference Repo Explorer (Explore): searches {len(repos)} primary repos + universal repo")
    parts.append(f"    Key Repo Deep-Diver (Explore): deep-dives into {key_repo.split('/')[-1]}")
    parts.append(f"    Web Best Practices (general-purpose): 3-5 web searches")
    parts.append(f"    Existing Skills Scanner (Explore): scans built skills + external repos")
    parts.append(f"  </dispatch_summary>")
    parts.append("")
    parts.append("</pipeline_research_dispatch>")

    return "\n".join(parts)


def _escape_xml(s: str) -> str:
    """Escape XML special characters in attribute values."""
    return s.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")


def main():
    parser = argparse.ArgumentParser(
        description="Generate subagent dispatch instructions for ari-pipeline-helper."
    )
    parser.add_argument("--step", required=True, help="Pipeline step name (e.g., ari-plan)")
    parser.add_argument(
        "--archetype",
        required=True,
        help="Step archetype from repo-mapping.md (e.g., Planning, Challenge/Review)",
    )
    args = parser.parse_args()

    print(generate_dispatch(args.step, args.archetype))


if __name__ == "__main__":
    main()
