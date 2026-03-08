# review-product-vision — Design Rationale

## Why Agent Teams, not subagents?

The decisive question: **do the workers need to communicate with each other?**

Yes. Cross-cutting concerns are the bottleneck in documentation review:

- The consistency reviewer finds a technology version embedded in a spec — the tech version auditor needs to know.
- The structure auditor finds a broken link to a knowledge card — the consistency reviewer should check if the content exists elsewhere.
- The tech version auditor discovers a framework is EOL — the consistency reviewer needs to flag any spec text that assumes the old version's behavior.
- The design reviewer finds a component referencing a feature not in the specs — the consistency reviewer should verify.

With subagents, all of these route back through the orchestrator. The orchestrator becomes a message relay bottleneck — it can't forward findings until subagents return, and subagents can't adjust their work based on findings from other subagents.

With agent teams, teammates message each other directly via the mailbox. The consistency reviewer gets the tech version alert in real time and can adjust its analysis. No orchestrator relay needed.

### When would subagents be better?

If the review dimensions were truly independent (like ari-challenge where product, engineering, and specification challengers evaluate different aspects without needing each other's findings). For documentation review, the dimensions are coupled — a broken link is also a consistency issue, and a version gap is also a structural gap.

## Why 4 teammates, not 3 or 5?

Four covers the review dimensions with minimal overlap:

| Teammate | Asks | Covers |
|----------|------|--------|
| Consistency Reviewer | Do the docs agree with each other? | Terminology, authority compliance, cross-references, scope |
| Structure Auditor | Are the docs well-formed? | Links, indexes, naming, frontmatter, file placement |
| Tech Version Auditor | Are the technologies current? | Version matrix, LTS gaps, migration concerns |
| Design & Archive Reviewer | Are the subsystems healthy? | Token coverage, accessibility, archive gaps, freshness |

**Why not 3?** Splitting tech versions into its own teammate is justified because it requires web search (a fundamentally different operation from reading docs) and is independent of content understanding.

**Why not 5?** Design (20 files) and archive (12 files) are both small, self-contained, and rarely cross-cut with the main spec work. Separate teammates for each would increase coordination overhead without proportional coverage gains. Combined, they're still a manageable scope.

## Why the lead discovers structure, not the teammates?

Three reasons (same logic as ari-challenge's vision discovery):

1. **Consistency.** All teammates see the same authority hierarchy, the same file inventory, the same naming conventions. If each teammate discovered these independently, they might produce conflicting assessments.
2. **Efficiency.** Structure discovery happens once, not four times.
3. **Auditability.** The discovered structure is recorded in the report metadata.

## Why tasks are created upfront?

Pre-creating the full task list enables:

1. **Self-claiming.** Teammates don't arit for the lead to assign work — they check the task list and claim available tasks. This reduces lead bottleneck.
2. **Visibility.** The lead and all teammates can see the full scope of work at any time.
3. **Progress tracking.** Task completion status shows overall review progress.
4. **Dependency management.** If future iterations add dependencies between tasks (e.g., "validate links after indexes are checked"), the task list supports blockedBy relationships.

## Why no agent files?

The ari-challenge and ari-review skills use dedicated agent files (`.md` files in `agents/`) because their subagents are reusable across skills and benefit from persistent memory. This skill's teammates are scoped to a single review session and don't need cross-session memory — the review findings are captured in the report artifact, not in agent memory.

If the skill evolves to run regularly (e.g., CI-triggered documentation audits), extracting agent files with `memory: project` would let each reviewer accumulate knowledge about common issues, false positives, and project-specific conventions.

## Why REVIEW-REPORT.md lives in the docs path?

The report is placed alongside the documentation it reviews (`<docs-path>/REVIEW-REPORT.md`) rather than in a separate artifacts directory because:

1. **Proximity.** The report references files by relative path. Placing it in the same tree makes paths natural.
2. **Visibility.** Anyone browsing the docs folder sees the latest review status.
3. **Gitability.** The report can be committed alongside doc fixes, creating a review-fix-commit cycle.

## Edge cases

- **Agent teams not enabled** — Fail immediately with instructions to enable. Don't fall back to subagents — the skill is designed for inter-agent communication.
- **Very large doc sets** — The file inventory may be large but each teammate's scope is bounded. The structure auditor scans everything shallowly; others scan their domain deeply.
- **Empty directories** — The design/archive reviewer flags these as findings, not errors.
- **No technology versions documented** — The tech version auditor still builds the matrix from technology mentions (without version numbers) and flags everything as "missing version spec."
- **Teammate failure** — If a teammate fails, the lead notes the missing perspective in the report. The review is still valuable with 3 of 4 perspectives.
- **Cross-cutting message ignored** — If a teammate sends a cross-cutting alert but the recipient has already finished, the lead captures unresolved cross-cutting items in the synthesis step.

## Failure modes

- **Teammates duplicate work** — Despite clear scope boundaries, teammates may independently flag the same issue (e.g., both consistency and structure reviewers notice a broken cross-reference). Mitigation: deduplication in synthesis step. Minor duplication is healthy — it validates findings.
- **Lead starts working instead of ariting** — The lead may try to begin synthesis before all teammates finish. Mitigation: step 5 explicitly states "do NOT start synthesis until all teammates have completed."
- **Tech version web searches fail** — Web search may be unavailable or rate-limited. Mitigation: the tech version auditor should note which technologies it could not verify and flag them for manual checking.
- **Scope creep into fixing** — This is a review skill, not a fix skill. Teammates should flag issues, not modify documentation. Mitigation: teammates are spawned as general-purpose agents (read/write capable) but their prompts instruct them to report findings, not make changes.
