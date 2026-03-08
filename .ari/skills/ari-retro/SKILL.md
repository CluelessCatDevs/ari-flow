---
name: ari-retro
description: Tier 2 retrospective — synthesize knowledge from a completed Loop1 pass or Loop2 task using 5 parallel analyzer subagents. Also supports --curate for Layer 2/3 knowledge promotion. Use when a breadcrumb from ari-decompose or ari-document directs you here, or when explicitly invoked.
disable-model-invocation: false
argument-hint: <request-id> [--task <task-id>] | --curate
---

# ari-retro

Tier 2 retrospective. Dispatch 5 parallel analyzer subagents against the Tier 1 captures and artifacts from a completed pipeline scope, synthesize findings into a structured `retro.md`, update the knowledge index, and stage Layer 2/3 promotion candidates.

Two modes:
- **Retro mode** (`/ari-retro <request-id> [--task <task-id>]`): Run Tier 2 analysis
- **Curate mode** (`/ari-retro --curate`): Process accumulated promotion candidates

---

## 1. Mode selection

Parse `$ARGUMENTS`:
- If `--curate` is present → jump to **Phase C1** (Curation mode)
- Otherwise → continue to Phase 2 (Retro mode)

---

## Retro Mode

---

## 2. Input handling

Extract request ID from `$ARGUMENTS`. Accept `--request-id REQ-...`, bare `REQ-...`, or positional `REQ-...`. If `--task <task-id>` is present, record it.

Read `.ari-artifacts/state/requests.json`.

If `.ari-artifacts/` doesn't exist, fail: "No pipeline state found. Run `/ari-new` to capture a request first."

Find the matching request entry. If not found, fail: "Request `<id>` not found in pipeline state."

---

## 3. Scope detection

Determine scope from the request's current state and arguments:

| Condition | Scope | Covers |
|-----------|-------|--------|
| `--task <task_id>` provided and task status is `completed` | **Loop2** | The completed Loop2 task |
| Status is `decomposed:atomic` or `decomposed:compound` (no `--task`) | **Loop1** | The just-completed Loop1 pass |
| Status is `completed` and request has tasks (no `--task`) | **Loop2** (auto-detect) | Find the most recently completed task |
| Status is `challenged:abort` or `aborted` | **Loop1** (aborted) | Whatever Tier 1 entries exist — knowledge from failures is the most valuable |
| Any other status without `--task` | **Invalid** | Fail with guidance |

On invalid scope, fail: "Request status is `<status>`. Tier 2 retro runs after `/ari-decompose` (Loop1) or `/ari-document` (Loop2)."

Record: `scope_type` (loop1 | loop2), `scope_id` (request_id for Loop1, task_id for Loop2).

---

## 4. Load context bundle

### 4a. Tier 1 captures

Read `.ari-artifacts/artifacts/<request_id>/retro-log.yaml`.

Filter entries by scope:
- **Loop1:** All entries where `loop: loop1` for this request
- **Loop2:** All entries where `task_id: <task_id>`

If no Tier 1 entries found: warn "No Tier 1 captures found for this scope. Proceeding with artifact-only analysis." Continue — Tier 2 can still analyze artifacts directly, though findings will be less grounded.

### 4b. Artifacts

Build the artifact path list based on scope:

**Loop1 artifacts** (all under `.ari-artifacts/artifacts/<request_id>/`):
- `request.md`, `definition.md`, `refined.md`, `extended.md`, `challenge.md`, `plan.md`

**Loop2 artifacts** (all under `.ari-artifacts/artifacts/<request_id>/tasks/<task_id>/`):
- `setup.md`, `implementation-plan.md`, `execution-log.md`, `review.md`, `documentation.md`

Read each artifact that exists. Note any missing artifacts — not all may exist (e.g., aborted requests won't have `plan.md`).

### 4c. Knowledge index

Read `.ari-artifacts/knowledge/_index.json` if it exists. If not, note: this is the first Tier 2 retro.

### 4d. Quality-check Tier 1 inputs

Scan the loaded Tier 1 entries for quality signals:
- Entries where `surprise` is "None", "N/A", "nothing unexpected", "as expected", or fewer than 10 words → flag as **low-quality**
- Entries where `self_critique` doesn't reference a specific phase, step, or decision → flag as **low-quality**
- Entries where `decisions_under_uncertainty` is empty → flag as **low-quality**

Record: `tier1_quality` (all-good | mixed | low-quality), `flagged_entries` (list of entry IDs with reasons).

---

## 5. Dispatch analyzers

Launch all 5 analyzer subagents **in parallel** using the Task tool in a single message. Each subagent is a dedicated agent file in `agents/`.

Pass each subagent the same context header followed by the full Tier 1 entries:

```
## Scope
Type: <loop1|loop2>
Request ID: <request_id>
Task ID: <task_id or "N/A">

## Tier 1 Captures
<full retro-log.yaml entries for scope, inline>

## Tier 1 Quality Assessment
Quality: <all-good|mixed|low-quality>
Flagged entries: <list with reasons, or "None">

## Artifact Paths
<list of artifact file paths to read — subagent will read these itself>

## Knowledge Index
<_index.json contents, or "First retro — no prior knowledge.">
```

**Subagent roles:**

| Subagent | Agent File | What it produces |
|----------|-----------|-----------------|
| Context Analyzer | `agents/context-analyzer.md` | `narrative`, `divergences`, `revision_analysis` |
| Solution Extractor | `agents/solution-extractor.md` | `effective_patterns` with applicability ratings |
| Related Docs Finder | `agents/related-docs-finder.md` | `related_retros`, `recurring_themes`, `contradictions` |
| Prevention Strategist | `agents/prevention-strategist.md` | `failures`, `near_misses`, `process_gaps` with prevention rules |
| Category Classifier | `agents/category-classifier.md` | `categories`, `tags`, `severity`, `layer_routing` |

### Subagent failure handling

If **1-2 of 5** subagents fail: proceed with the successful ones. Note the missing perspective in the Methodology section.

If **3 or more** fail: **fail the skill**. Report: "Retro failed — <N> of 5 analyzers did not return results. Retry with `/ari-retro <request_id>`."

---

## 6. Synthesize

Collect all subagent outputs. As orchestrator, merge into a unified retro.

### 6a. Determine severity

Use the Category Classifier's severity rating as the primary signal. Override upward (never downward) if:
- Prevention Strategist found a failure with root cause → at least `notable`
- Prevention Strategist found 2+ failures → at least `notable`
- Any subagent found a contradiction with existing knowledge → at least `notable`

Final severity: `routine` | `notable` | `critical`

### 6b. Reconcile contradictions

When subagents produce conflicting assessments:
- Document both positions without resolving
- Mark as a disagreement in the retro
- Example: Prevention Strategist flags a pattern as a failure, Solution Extractor flags the same pattern as effective → document the tension, note the evidence for each view

### 6c. Compile retro.md

Use the template from `.ari/templates/retro.md`. Fill in all frontmatter fields and body sections from the merged subagent outputs:

1. **Narrative** — from Context Analyzer
2. **Divergences** — from Context Analyzer
3. **Effective Patterns** — from Solution Extractor
4. **Failures and Near-Misses** — from Prevention Strategist
5. **Process Gaps** — from Prevention Strategist
6. **Related Knowledge** — from Related Docs Finder
7. **Layer Routing** — from Category Classifier (Layer 2 candidates + Layer 3 candidates)
8. **Methodology** — analyzers dispatched, scope, artifacts reviewed, Tier 1 quality assessment, any missing perspectives

---

## 7. Write retro.md

Determine the output path:
```
.ari-artifacts/knowledge/<scope_id>/<YYYYMMDD>/retro.md
```

Where `<scope_id>` = request_id (Loop1) or task_id (Loop2), `<YYYYMMDD>` = today's date.

Create directories if they don't exist. Write `retro.md`.

---

## 8. Update _index.json

Read `.ari-artifacts/knowledge/_index.json`. If it doesn't exist, initialize:

```json
{
  "version": 1,
  "entries": []
}
```

Append a new entry:

```json
{
  "path": "knowledge/<scope_id>/<YYYYMMDD>/retro.md",
  "scope": "<scope_id>",
  "scope_type": "<loop1|loop2>",
  "request_id": "<request_id>",
  "created_at": "<ISO 8601>",
  "tags": ["<from Category Classifier>"],
  "categories": ["<from Category Classifier>"],
  "severity": "<routine|notable|critical>",
  "summary": "<2-sentence summary from Context Analyzer narrative>",
  "effective_patterns": ["<pattern names from Solution Extractor>"],
  "prevention_rules": ["<rule summaries from Prevention Strategist>"],
  "target_skills": ["<skills referenced in prevention rules>"]
}
```

Write the updated `_index.json`.

**Write order is critical:** retro.md FIRST (Phase 7), then _index.json (Phase 8). A missing index entry is recoverable (re-index from files). A dangling index entry pointing to a missing file corrupts search.

---

## 9. Curation trigger check

Count total entries in `_index.json`. If the count is a multiple of 5, set `curation_due: true`.

---

## 10. Breadcrumb

**Loop1 retro:**
```
Tier 2 retro complete: <request_id> (Loop1 pass)

Severity: <severity>
Artifact: .ari-artifacts/knowledge/<scope_id>/<YYYYMMDD>/retro.md
Index: .ari-artifacts/knowledge/_index.json updated

Findings:
- Effective patterns: <count>
- Prevention rules: <count>
- Layer 2 candidates: <count>
- Layer 3 candidates: <count>

<if curation_due: "Curation recommended: This is Tier 2 retro #<N>. Run /ari-retro --curate to process Layer 2/3 promotion candidates.">

Next steps depend on decomposition outcome:
- Atomic tasks → /ari-setup <task-id>
- Compound sub-items → /ari-refine <sub-item-id> (Loop1 re-entry)
```

**Loop2 retro:**
```
Tier 2 retro complete: <task_id> (Loop2 task)

Severity: <severity>
Artifact: .ari-artifacts/knowledge/<scope_id>/<YYYYMMDD>/retro.md
Index: .ari-artifacts/knowledge/_index.json updated

Findings:
- Effective patterns: <count>
- Prevention rules: <count>
- Layer 2 candidates: <count>
- Layer 3 candidates: <count>

<if curation_due: "Curation recommended: This is Tier 2 retro #<N>. Run /ari-retro --curate to process Layer 2/3 promotion candidates.">

Task pipeline complete. If more tasks remain, proceed to next task.
```

---

## Curation Mode

---

## C1. Scan knowledge corpus

Read `.ari-artifacts/knowledge/_index.json`.

If no entries exist, report: "No Tier 2 retros found. Nothing to curate." Stop.

For each entry, read the referenced `retro.md` file and extract:
- Prevention rules from the **Failures and Near-Misses** section (with target_skill, severity, rule text)
- Layer 3 candidates from the **Layer Routing** section (with target_directory, finding, root_cause, prevention)

---

## C2. Group and threshold

### Layer 2 candidates (skill-embedded failure memories)

Group prevention rules by `target_skill` + normalized `rule_text` (match on semantic similarity — same root cause and prevention, not exact string match):
- For each group, count occurrences across **different request_ids**
- Record the maximum severity across occurrences

Apply promotion thresholds:

| Condition | Action |
|-----------|--------|
| Severity `critical` (any count) | Mark as **auto-promote candidate** |
| 3+ occurrences from different requests | Mark as **auto-promote candidate** |
| Exactly 2 `notable` occurrences from different requests | Mark as **human-review candidate** |
| Below threshold | Skip — not yet mature enough |

### Layer 3 candidates (folder-level README knowledge)

Group by target directory:
- Collect all findings per directory
- Record maximum severity

Apply routing:

| Condition | Action |
|-----------|--------|
| Severity `critical` | Mark as **auto-apply candidate** |
| Otherwise | Mark as **human-review candidate** |

---

## C3. Write staging files

### _promotions.md

Write `.ari-artifacts/knowledge/_promotions.md`:

```markdown
# Layer 2 Promotion Candidates

Generated: <ISO 8601>
Retros scanned: <count>

## Auto-Promote Candidates

<These meet the threshold for direct promotion to SKILL.md Failure Memories table>

### <target_skill> — <rule summary>
- Occurrences: <count> across <N> requests
- Max severity: <severity>
- Evidence: <list of retro paths>
- Category: <failure taxonomy code>
- Proposed Failure Memories entry:
  | Category | What Happened | Prevention Rule | Detection Signal | Severity |
  |----------|---------------|-----------------|------------------|----------|
  | <code> | <description> | <rule> | <signal> | <severity> |

## Human-Review Candidates

<Emerging patterns — review before promoting>

### <target_skill> — <rule summary>
- Occurrences: <count> across <N> requests
- Max severity: <severity>
- Evidence: <list of retro paths>
```

### _readme-updates.md

Write `.ari-artifacts/knowledge/_readme-updates.md`:

```markdown
# Layer 3 README Update Candidates

Generated: <ISO 8601>

## Auto-Apply Candidates

### <target_directory>/README.md
- Problem: <description>
- Root cause: <root cause>
- Prevention: <prevention rule>
- Source: <retro path>

## Human-Review Candidates

### <target_directory>/README.md
- Problem: <description>
- Root cause: <root cause>
- Prevention: <prevention rule>
- Source: <retro path>
```

If no candidates exist for a section, omit that section entirely.

---

## C4. Curation breadcrumb

```
Curation complete.

Retros scanned: <count>

Layer 2 (skill-embedded):
- Auto-promote candidates: <count>
- Human-review candidates: <count>
- Staged in: .ari-artifacts/knowledge/_promotions.md

Layer 3 (folder README):
- Auto-apply candidates: <count>
- Human-review candidates: <count>
- Staged in: .ari-artifacts/knowledge/_readme-updates.md

Next steps:
- Review _promotions.md — approve or reject each candidate
- Review _readme-updates.md — approve or reject each candidate
- To apply approved Layer 2 promotions: add entries to the target skill's Failure Memories table in SKILL.md
- To apply approved Layer 3 updates: add entries to the target README.md ## ari-knowledge section
```
