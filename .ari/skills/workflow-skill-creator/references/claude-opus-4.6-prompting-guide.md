# Prompting Guide for Claude Opus 4.6

> Compiled 2026-02-18 from authoritative and community sources.
> Focus: phrasing, structure, and word choices — not API configuration.

---

## 1. Dial Back Aggressive Language

Opus 4.6 is **significantly more responsive** to system prompts than any prior Claude. Instructions that used to prevent undertriggering now cause **overtriggering**.

- **Before:** `CRITICAL: You MUST use this tool when...`
- **After:** `Use this tool when...`
- Remove phrases like `"If in doubt, use [tool]"` — these cause overtriggering
- Replace blanket defaults (`"Default to using [tool]"`) with targeted instructions (`"Use [tool] when it would enhance your understanding of the problem"`)

## 2. Control Over-Exploration and Overengineering

Opus 4.6 explores aggressively and tends to overengineer — creating extra files, unnecessary abstractions, or unasked-for flexibility.

### Phrases to remove

These anti-laziness prompts from older models now **over-amplify** and cause runaway thinking or rewrite loops:

- ~~"be thorough"~~
- ~~"think carefully"~~
- ~~"do not be lazy"~~
- ~~"use the think tool to plan your approach"~~

### Minimalism guidance

Add explicit constraints:

```
Keep solutions minimal. Only make changes that are directly requested.
Do not add features, refactor code, or make improvements beyond what was asked.
```

### Tame overthinking

If Claude is exploring too aggressively, use this prompt block:

```
Prioritize execution over deliberation. Choose one approach and start
producing output immediately. Do not compare alternatives or plan the
entire solution before writing. Do not exhaustively explore before
starting; begin with what you know. Write each piece of work once;
do not go back to revise or rewrite. If uncertain about a detail,
make a reasonable choice and continue. Only course-correct if you
encounter a concrete failure.
```

## 3. System Prompt Architecture

### Contract-style pattern

Structure system prompts like a clear contract with distinct sections:

| Section | Purpose |
|---|---|
| **Role** | Who Claude is (persona, expertise) |
| **Goal** | What deliverable(s) to produce |
| **Constraints** | Rules, guardrails, forbidden actions |
| **Uncertainty Handling** | "If unsure, say so and ask 1 clarifying question" |
| **Output Format** | JSON, bullet points, markdown, etc. |

### Four-block prompt pattern

Separate concerns into distinct XML blocks. This consistently outperforms monolithic prompts:

```xml
<instructions>
  Define the task, role, and rules.
</instructions>

<context>
  Background information, reference data, documents.
</context>

<task>
  The specific thing to do right now.
</task>

<output_format>
  How to structure the response (JSON schema, headings, etc.)
</output_format>
```

### Steering action vs advisory modes

**For agentic coding** (implement by default):
```xml
<default_to_action>
  By default, implement changes rather than only suggesting them.
  If the user's intent is unclear, infer the most useful likely
  action and proceed, using tools to discover any missing details
  instead of guessing.
</default_to_action>
```

**For advisory/research** (suggest by default):
```xml
<do_not_act_before_instructions>
  Do not jump into implementation unless clearly instructed.
  Default to providing information, research, and recommendations.
  Only proceed with edits when the user explicitly requests them.
</do_not_act_before_instructions>
```

## 4. Use XML Tags for Structure

Claude is **highly responsive** to structured prompting with XML tags. This remains a top technique.

- Use **descriptive tag names** that match your domain (e.g., `<coding_guidelines>`, `<tool_behavior>`, `<constraints>`)
- Combine with multishot prompting (`<examples>`) for best results
- Claude is fine-tuned to parse XML structure — tags are not decorative, they change how the model weights content

Common tags:

```xml
<context>...</context>
<task>...</task>
<output_format>...</output_format>
<examples>...</examples>
<constraints>...</constraints>
<instructions>...</instructions>
```

### Parallel tool calling

Use an XML block to steer parallel execution:

```xml
<use_parallel_tool_calls>
  If you intend to call multiple tools and there are no dependencies
  between the calls, make all independent calls in parallel.
  Prioritize calling tools simultaneously whenever actions can be
  done in parallel rather than sequentially. However, if some calls
  depend on previous results, call those sequentially. Never use
  placeholders or guess missing parameters.
</use_parallel_tool_calls>
```

To slow down (if overwhelming the system):
```
Execute operations sequentially with brief pauses between each step.
```

## 5. Multishot Examples Still Matter

- Include **3–5 diverse, relevant examples** to show Claude exactly what you want
- More examples = better performance for complex tasks
- Claude 4.x **pays close attention to details and examples** — if your examples show a behavior, Claude will replicate it *even if instructions say otherwise*
- **Examples override instructions** when they conflict — make sure they are aligned

## 6. Context Placement for Long Documents

- Place long documents (20K+ tokens) **at the top** of your prompt, before queries and instructions
- This improves quality by **up to 30%** vs query-first ordering
- Ask Claude to **quote relevant parts** of the document before answering — cuts through noise
- For very large prompts, **bottom-load** critical instructions (place them at the end as well) to ensure they aren't lost in the middle

## 7. Safety and Reversibility Guardrails

Without guidance, Opus 4.6 **will take irreversible actions** (deleting files, force-pushing, posting to external services). Add explicit guardrails:

```
For actions that are hard to reverse, affect shared systems, or could
be destructive, ask the user before proceeding.
```

Be specific about what counts as risky in your domain.

## 8. Delegation Over Iteration

Opus 4.6 rewards a **delegation mindset**:

1. Define the deliverable
2. Set the constraints
3. Provide the context
4. Let it execute

Rather than micro-managing step-by-step, describe the outcome and boundaries. The model figures out the path.

## 9. Long-Running Tasks

For tasks that span many turns or approach context limits:

```
Your context window will be automatically compacted as it approaches
its limit, allowing you to continue working indefinitely. Therefore,
do not stop tasks early due to token budget concerns. As you approach
your token budget limit, save your current progress and state to
memory before the context window refreshes. Always be as persistent
and autonomous as possible. Never artificially stop any task early.
```

Additional tips:
- **First window**: Set up framework — write tests, create setup scripts
- **Structured state tracking**: Have Claude write state in structured format (e.g., JSON) for persistence across compaction
- **Fresh start vs compaction**: Claude 4.6 excels at discovering state from the filesystem. Sometimes a fresh context + file inspection beats compacted context.

## 10. Coding-Specific Phrasing

| Technique | Phrasing |
|---|---|
| **Read before writing** | "ALWAYS read and fully understand relevant files before proposing changes. Never speculate about file contents — read them first." |
| **Test-driven** | Write tests first, track in structured format, never delete passing tests |
| **Iterative editing** | For long files, edit incrementally rather than full rewrites |
| **Temporary scratchpad** | Claude may create temporary scripts for iteration — this improves outcomes. Add cleanup instructions if unwanted. |

### Prevent code hallucinations

```
ALWAYS read and fully understand the relevant files before proposing
any changes. Never speculate about file contents — read them first.
```

## 11. Tone and Style Overrides

The default warm tone is **overridable**:

```
Provide a purely technical, objective analysis with no pleasantries.
```

Giving Claude **explicit permission to express uncertainty** rather than guessing reduces hallucinations:

```
If unsure, say so and ask 1 clarifying question rather than guessing.
```

## 12. Positive Framing

Tell Claude what **to do**, not what **not to do**. Positive instructions are followed more reliably than prohibitions.

- **Before:** "Do not use jargon. Do not write long paragraphs."
- **After:** "Use plain language. Keep paragraphs to 2–3 sentences."

## 13. Advanced Techniques

| Technique | Description |
|---|---|
| **Reverse Prompting** | Ask Claude to ask *you* clarifying questions before generating |
| **Verification Loop** | Have Claude critique its own output, then revise |
| **Self-Consistency** | Generate multiple answers, pick the most consistent |
| **Bottom-Loading** | Place critical instructions at the *end* of very large prompts as well as the top |
| **Meta Prompting** | Use an LLM to generate/optimise prompts for another LLM |
| **Memory Injection** | Provide an initial context block with persistent preferences for the session |

---

## Summary of Phrasing Shifts from Previous Models

| Aspect | Before (3.5 / 4.5) | Now (Opus 4.6) |
|--------|---------------------|-----------------|
| System prompt language | Forceful — "MUST", "CRITICAL", "ALWAYS" | Conversational — state what to do plainly |
| Tool triggering | Needed encouragement to use tools | May overtrigger — use targeted conditions |
| Thoroughness prompts | Needed "be thorough", "think carefully" | Remove these — they cause runaway loops |
| Exploration depth | Needed encouragement | Proactive by default — may need restraining |
| Overengineering | Occasional | Common — add explicit minimalism guidance |
| Framing | Mix of positive and negative | Prefer positive framing ("do X" over "don't Y") |

---

## Sources

### Anthropic Official

- [Prompting Best Practices (Claude 4.x)](https://docs.anthropic.com/en/docs/build-with-claude/prompt-engineering/claude-4-best-practices)
- [Prompt Engineering Overview](https://docs.anthropic.com/en/docs/build-with-claude/prompt-engineering/overview)
- [Be Clear and Direct](https://docs.anthropic.com/en/docs/build-with-claude/prompt-engineering/be-clear-and-direct)
- [Migration Guide — Migrating to Claude 4](https://docs.anthropic.com/en/docs/about-claude/models/migrating-to-claude-4)
- [Introducing Claude Opus 4.6](https://www.anthropic.com/news/claude-opus-4-6)
- [Long Context Prompting Tips](https://docs.anthropic.com/en/docs/build-with-claude/prompt-engineering/long-context-tips)
- [XML Tags](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/use-xml-tags)
- [Multishot Prompting](https://docs.anthropic.com/en/docs/build-with-claude/prompt-engineering/multishot-prompting)
- [Claude Opus 4.6 System Card](https://www.anthropic.com/claude-opus-4-6-system-card)
- [Prompt Snippets (claude-code repo)](https://github.com/anthropics/claude-code/blob/main/plugins/claude-opus-4-5-migration/skills/claude-opus-4-5-migration/references/prompt-snippets.md)
- [Interactive Prompt Engineering Tutorial](https://github.com/anthropics/prompt-eng-interactive-tutorial)

### Community / Third-party

- [Cline: Make the Most of Opus 4.6](https://cline.bot/blog/meet-the-deep-thinker-make-the-most-out-claude-opus-4-6-in-cline)
- [Pantaleone: Opus 4.6 System Prompt Analysis](https://www.pantaleone.net/blog/claude-opus-4.6-system-prompt-analysis-tuning-insights-template)
- [Lance Martin — Opus 4.6 Prompting Tips (X thread)](https://x.com/RLanceMartin/status/2019483262146736386)
- [DreamHost: 5 Claude Prompt Techniques That Work](https://www.dreamhost.com/blog/claude-prompt-engineering/)
- [OpenRouter: Claude 4.6 Opus Migration Guide](https://openrouter.ai/docs/guides/guides/model-migrations/claude-4-6-opus)
- [promptbuilder.cc — Contract-Style Prompts](https://promptbuilder.cc)
- [Promptingguide.ai](https://promptingguide.ai)
