---
name: review-product-vision
description: Comprehensive parallel review of the product vision documentation using an agent team. Four teammates audit consistency, structure, technology versions, and design/archive freshness simultaneously with direct inter-agent collaboration. Use when the user explicitly invokes /review-product-vision.
disable-model-invocation: false
argument-hint: [--docs-path docs/product-vision/product]
---

# review-product-vision

Comprehensive audit of the product vision documentation set using an **agent team** — four parallel teammates with direct inter-agent messaging for cross-cutting concerns, coordinated through a shared task list. The lead (this session) creates the team, spawns teammates, monitors progress, and synthesizes findings into a final report.

**Requires:** `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` in settings.json env.

---

## 1. Input handling and prerequisites

### 1a. Resolve documentation path

If `$ARGUMENTS` contains `--docs-path <path>`, use that path. Otherwise default to `docs/product-vision/product`.

Verify the path exists and contains documentation files. If not found, fail: "Product vision docs not found at `<path>`. Pass `--docs-path <path>` to specify."

### 1b. Check agent teams enabled

Verify `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS` is set to `1` in the project or user settings. If not enabled, fail: "Agent teams are not enabled. Add `\"CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS\": \"1\"` to the `env` section of `.claude/settings.json`."

### 1c. Discover documentation structure

Read the root `CLAUDE.md` and `README.md` in the docs path to understand:
- Directory layout and file organization
- Authority hierarchy (which documents override which on conflicts)
- Naming conventions
- Cross-reference patterns

Build a file inventory by globbing `**/*.md`, `**/*.json`, `**/*.jsx` (and any other file types present). Record total file count.

### 1d. Discover authority hierarchy

Read the docs README for the authority hierarchy. Typical structure (top-down, conflicts resolved by higher authority):
1. Feature specifications (e.g., `alpha-spec/`)
2. Vision document (e.g., `game_design_document.md`)
3. Architectural decisions (e.g., `decisions/`)
4. Knowledge base (e.g., `knowledge/`)

Record this hierarchy — it is passed to every teammate.

### 1e. Discover technology stack

Grep all files for technology/framework references. Build a preliminary list of technologies mentioned (framework names, version numbers, tool names). This list seeds the Tech Version Auditor's work.

---

## 2. Create the team

Use TeamCreate to create a team named `product-vision-review`.

---

## 3. Create tasks

Create all tasks upfront using TaskCreate so teammates can self-claim. Group by reviewer domain.

### Consistency Reviewer tasks

**Task 1: Terminology audit**
Compare resource names, building names, entity names, and domain terms across all authoritative documents. Flag any term used inconsistently (different names for the same concept, or same name for different concepts).

**Task 2: Authority hierarchy compliance**
For each lower-authority document (knowledge cards, decisions), verify its content matches the corresponding higher-authority source (feature specs, vision doc). Flag conflicts where a lower-authority doc contradicts a higher one.

**Task 3: Decision alignment**
Verify each architectural decision document correctly constrains its referenced feature specification. Check that decision rationale is consistent with the spec behavior it constrains.

**Task 4: Cross-reference validation**
Check that all frontmatter `related:` IDs, inline references, and cross-document links point to real, existing documents. Flag references to document IDs that don't exist in this documentation set.

**Task 5: Scope narrowing audit**
Document where the vision document is broader than the feature specs (e.g., more resources, more features, wider scope). Flag any narrowing that isn't explicitly documented or explained.

### Structure & Links Auditor tasks

**Task 6: Link validation**
Check every `[text](path.md)` markdown link resolves to an existing file at that relative path. Report broken links with the source file, line number, and target path.

**Task 7: Index completeness**
Verify each CLAUDE.md and `_index.md` file lists every file and subdirectory in its directory. Flag missing entries and orphan files not referenced from any index.

**Task 8: Naming convention check**
Verify all files follow the documented naming conventions (zero-padded kebab-case for specs, decision ID format, knowledge card ID format, etc.). Flag violations.

**Task 9: Frontmatter validation**
Check all markdown files for required frontmatter fields (id, type, status, related — or whatever schema the docs define). Flag missing or malformed fields.

**Task 10: Misplaced file scan**
Flag files that appear to be in the wrong directory (e.g., markdown files in an images folder, active content in archive, empty directories).

### Tech Version Auditor tasks

**Task 11: Build version matrix**
Web-search every technology and framework referenced in the documentation for its current LTS or stable version. Build a comprehensive table: Technology | Documented Version | Current Stable/LTS | Gap Severity.

**Task 12: Gap analysis and migration notes**
For each technology where the documented version is outdated or end-of-life, classify the gap severity (critical/important/minor) and note key breaking changes or migration concerns.

**Task 13: Missing version specifications**
Flag technologies referenced without any version number. Recommend whether a version floor, range, or exact version should be specified.

### Design & Archive Reviewer tasks

**Task 14: Design system consistency**
Check that all design component docs reference tokens from the design token file and vice versa. Verify CSS custom property names are consistent across components. Check that the accessibility doc covers all documented components.

**Task 15: Archive completeness**
Check if any archived documents contain authoritative information not captured in current active documents. Verify that replacement documents fully supersede their archived predecessors.

**Task 16: Freshness and open questions**
Catalog all "Open Questions" sections in feature specs and flag any that appear to have been resolved (by subsequent decisions, knowledge cards, or implementation). Check document dates for staleness.

**Task 17: i18n and supplementary status**
Determine whether empty or placeholder directories (i18n, images, etc.) are intentional design or gaps. Flag any documents that reference paths in these directories that don't exist.

---

## 4. Spawn teammates

Launch all four teammates simultaneously using the Task tool with `team_name: "product-vision-review"`. Each teammate gets a distinct domain and clear file boundaries.

### Teammate 1: Consistency Reviewer

```
You are the Consistency Reviewer on the product-vision-review team.

## Your Scope
Review all authoritative documents for cross-document consistency, authority
hierarchy compliance, terminology drift, and contradiction detection.

## Authority Hierarchy (top-down — higher overrides lower on conflicts)
<insert discovered hierarchy from step 1d>

## Files in Your Scope
<insert list of spec files, vision doc, decision files, knowledge files>

## Your Tasks
Check the shared task list for tasks assigned to you or unclaimed tasks in
your domain (Tasks 1-5). Claim tasks with TaskUpdate before starting work.

## Cross-Cutting Protocol
When you find something outside your scope, message the relevant teammate
directly:
- Technology version found inline in a spec -> message "tech-version-auditor"
- Broken link discovered -> message "structure-auditor"
- Design component referencing unknown feature -> message "design-archive-reviewer"

## Output Format
For each finding, report:
- File path and line range
- Severity: critical | major | minor | informational
- Description of the issue
- Which authoritative source defines the correct version
- Suggested fix

When you complete all your tasks, mark them completed with TaskUpdate and
send a summary of your findings to the team lead.
```

**Name:** `consistency-reviewer`

### Teammate 2: Structure & Links Auditor

```
You are the Structure & Links Auditor on the product-vision-review team.

## Your Scope
Validate all internal links, check index completeness, verify naming
conventions, find orphan/misplaced files, and validate frontmatter schemas.
This is systematic, mechanical checking — you scan every file.

## Documentation Root
<insert docs path>

## Total Files
<insert file count and inventory>

## Naming Conventions
<insert discovered conventions from step 1c>

## Your Tasks
Check the shared task list for tasks assigned to you or unclaimed tasks in
your domain (Tasks 6-10). Claim tasks with TaskUpdate before starting work.

## Cross-Cutting Protocol
When you find something outside your scope, message the relevant teammate
directly:
- Content inconsistency discovered while validating links -> message "consistency-reviewer"
- Technology reference found in frontmatter -> message "tech-version-auditor"
- Design file with structural issues -> message "design-archive-reviewer"

## Output Format
For each finding, report:
- File path and line number
- Type: broken-link | missing-index | convention-violation | orphan | misplaced | frontmatter-error
- Description
- Suggested fix

When you complete all your tasks, mark them completed with TaskUpdate and
send a summary of your findings to the team lead.
```

**Name:** `structure-auditor`

### Teammate 3: Tech Version Auditor

```
You are the Tech Version Auditor on the product-vision-review team.

## Your Scope
Every technology, library, tool, and external dependency mentioned anywhere
in the documentation. Check each against its current LTS or stable version.

## Primary Files
<insert technical doc paths — architecture, testing, etc.>

## Preliminary Technology List
<insert technology list discovered in step 1e>

## Your Tasks
Check the shared task list for tasks assigned to you or unclaimed tasks in
your domain (Tasks 11-13). Claim tasks with TaskUpdate before starting work.

## Method
1. Grep all documentation files for technology/framework/tool mentions
2. Web-search each technology for its current LTS or stable version
3. Build a version matrix comparing documented vs current
4. Classify gaps: critical (EOL or major version behind), important (should
   update), minor (note for completeness)
5. For critical gaps, document key breaking changes

## Cross-Cutting Protocol
When you find something outside your scope, message the relevant teammate
directly:
- Spec text assumes behavior of an outdated version -> message "consistency-reviewer"
- Broken link in technical docs -> message "structure-auditor"
- Design system references outdated library -> message "design-archive-reviewer"

## Output Format
Produce a markdown table:
| Technology | Documented Version | Current Stable/LTS | Gap Severity | Key Changes | Files Affected |

When you complete all your tasks, mark them completed with TaskUpdate and
send your version matrix and findings to the team lead.
```

**Name:** `tech-version-auditor`

### Teammate 4: Design & Archive Reviewer

```
You are the Design & Archive Reviewer on the product-vision-review team.

## Your Scope
Two self-contained subsystems:
1. Design system docs — internal consistency, token coverage, accessibility
2. Archive and supplementary — freshness, content gaps, open questions, i18n

## Files in Your Scope
<insert design dir files, archive dir files, i18n dir files>

## Your Tasks
Check the shared task list for tasks assigned to you or unclaimed tasks in
your domain (Tasks 14-17). Claim tasks with TaskUpdate before starting work.

## Cross-Cutting Protocol
When you find something outside your scope, message the relevant teammate
directly:
- Component references a feature not in the specs -> message "consistency-reviewer"
- Broken link in design docs -> message "structure-auditor"
- Design token references outdated technology -> message "tech-version-auditor"

## Output Format
For each finding, report:
- File path and line number
- Type: missing-token | unused-token | inconsistency | gap | stale-date |
  should-archive | content-gap | open-question-resolved
- Description
- Suggested fix (if applicable)

When you complete all your tasks, mark them completed with TaskUpdate and
send a summary of your findings to the team lead.
```

**Name:** `design-archive-reviewer`

---

## 5. Monitor and collect

Wait for all four teammates to complete their tasks. As teammates send findings:

- Acknowledge receipt
- If a teammate is stuck or needs clarification, provide guidance
- If cross-cutting alerts from teammates reveal issues that need orchestrator resolution, note them for synthesis

Do NOT start synthesis until all teammates have completed their assigned tasks and sent their summaries.

---

## 6. Synthesize report

After all teammates complete, produce a single report file at `<docs-path>/REVIEW-REPORT.md`.

### Report structure

```markdown
---
created_at: <ISO 8601 timestamp>
docs_path: <documentation path reviewed>
total_files_reviewed: <count>
teammates: [consistency-reviewer, structure-auditor, tech-version-auditor, design-archive-reviewer]
---

# Product Vision Documentation Review

## Executive Summary
<2-3 paragraph overview: what was reviewed, overall health assessment,
critical issue count by severity>

## Technology Version Matrix
<Full table from tech-version-auditor: Technology | Documented | Current |
Gap Severity | Key Changes | Recommendation>

## Critical Issues
<Issues requiring immediate attention, sorted by severity>

## Consistency Findings
<From consistency-reviewer, organized by type:
terminology drift, authority violations, cross-reference gaps, scope narrowing>

## Structural Findings
<From structure-auditor, organized by type:
broken links, missing indexes, naming violations, orphan files, frontmatter errors>

## Design System Findings
<From design-archive-reviewer design section>

## Archive & Freshness Findings
<From design-archive-reviewer archive section, including open questions inventory>

## Cross-Cutting Issues
<Issues that surfaced through inter-teammate communication — document the
cross-cutting path (who found it, who it was routed to, resolution)>

## Recommendations
<Prioritized list of recommended actions, grouped by effort level:
quick fixes, medium effort, significant updates>
```

### Deduplication

When multiple teammates flagged the same issue:
- Merge into a single entry
- Note which teammates identified it
- Keep the highest severity rating
- Combine evidence from all sources

---

## 7. Cleanup and breadcrumb

### 7a. Shut down teammates

Send shutdown requests to all four teammates. Wait for acknowledgment.

### 7b. Clean up team

Use TeamDelete to remove the team resources.

### 7c. Breadcrumb

Report completion:

```
Reviewed product vision docs at <docs-path>.
Files reviewed: <count>
Teammates: 4 (consistency, structure, tech-versions, design/archive)

Findings: <critical_count> critical, <major_count> major, <minor_count> minor, <info_count> informational
Technology gaps: <count> outdated, <count> missing version specs

Report: <docs-path>/REVIEW-REPORT.md
```
