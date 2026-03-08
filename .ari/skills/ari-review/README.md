# ari-review — Design Rationale

## Why Swarm B (dedicated subagents), not other patterns?

Same reasoning as ari-challenge. The three review dimensions (spec compliance, code quality, documentation quality) evaluate **different aspects** of the same artifact. The spec-compliance reviewer asks "did you build what was planned?" while the code-quality reviewer asks "is it well-built?" — they don't compete on the same claims.

Running them in isolation prevents halo effects: strong code quality shouldn't mask spec non-compliance, and thorough documentation shouldn't compensate for a security vulnerability. Dimension-isolated judging (from Anthropic's eval best practices) is the key insight — each reviewer gets a focused rubric and cannot be influenced by another reviewer's findings.

Additional factors:
- **Consistency with ari-challenge.** Both are multi-perspective review skills with deterministic verdict protocols. Same architecture, same patterns, predictable for contributors.
- **Stability.** Subagents are stable and native. No experimental flags required.
- **Determinism.** The verdict protocol (MAJOR > MINOR > PASS) is deterministic. Debate doesn't change the protocol.

## Why deterministic pre-checks before reviewer dispatch?

ari-execute already runs tests in its embedded QR gates. But ari-review follows the "Do Not Trust the Report" principle — the execution log says tests passed, but we verify independently. Three reasons:

1. **Holistic regression detection.** ari-execute's QR gates run per-phase (code QR, docs QR). ari-review sees the combined final state. It's possible that per-phase QR passed but the combination has regressions — e.g., docs changes accidentally modifying config files, or a merge between code and docs phases introducing conflicts.

2. **Cost efficiency.** If build/lint/tests fail, there's no point dispatching 3 sonnet subagents for judgment review. The mechanical check already found the problem. Short-circuiting saves tokens and time, routing straight to re-execution with actionable failure output.

3. **Last gate before completion.** After ari-review, the task gets documented and marked completed. If tests are broken and ari-review doesn't catch it, the broken code ships. A 30-second test run is cheap insurance.

### Why default to minor on pre-check failure, not major?

Test/lint/build failures are almost always execution issues (missing implementation, syntax error, untested path) that can be fixed without changing the design. Major verdicts route to re-planning from the design sub-phase, which is overkill for "tests don't pass." The exception: structural build failures (type errors across multiple files, incompatible dependencies) that suggest the plan's architecture was wrong — the orchestrator can upgrade to major in these cases.

### Why detect commands from the plan first?

The implementation plan's code sub-phase often specifies which test/build/lint commands to use, because the planner chose them based on the project's tooling. This is more reliable than generic detection (which might miss custom scripts or monorepo configurations). The fallback chain (plan → project config → conventions) handles projects at every level of tooling maturity.

## Why no workflow script?

ari-plan and ari-execute need scripts because they have complex multi-step workflows with internal QR loops and branching. ari-review's flow is linear: validate → read → pre-check → dispatch → collect → synthesize → write → update → retro → breadcrumb. The SKILL.md orchestrator handles this directly, like ari-challenge.

If future iterations reveal that ari-review needs more complex orchestration (e.g., conditional re-dispatch of a single reviewer), a script can be extracted without changing the agents or template.

## Why three reviewers, not two or five?

Three covers the spec's explicit review order cleanly:

| Reviewer | Asks | Covers |
|----------|------|--------|
| Spec Compliance | Did you build the right thing? | Acceptance criteria, behavioral correctness, scope, plan fidelity |
| Code Quality | Is it well-built? | Correctness, security, error handling, patterns, maintainability |
| Docs Quality | Is it well-documented? | Accuracy, completeness, temporal contamination, rationale |

Two reviewers (merging code + docs) would conflate different audiences and concerns. Five reviewers (splitting security, performance, testing) would increase cost and consolidation complexity — those concerns are already embedded in code quality.

## Why reviewers get tool access

The "Do Not Trust the Report" principle (from obra/superpowers) demands it. Reviewers must independently verify by reading the actual code, not just the orchestrator-provided diff. Tool access (Read, Glob, Grep) lets each reviewer:
- Read files in the worktree to verify changes beyond the diff
- Grep for patterns to assess conformance
- Glob for related files to check completeness

This costs more tokens but is non-negotiable for a final acceptance gate.

## Why outcome-based, not path-based grading

Reviewers judge deliverables against acceptance criteria, not against whether specific implementation steps were followed. If the plan specified approach X and the executor used approach Y but achieved the same behavioral outcome, that's not a finding (though it should be noted as a plan deviation).

This prevents false negatives where valid alternative approaches are penalized.

## Deescalation across the review-execute loop

There's no hard iteration limit on the review-execute/plan loop. Instead, progressive deescalation (from lib/workflow) makes the review less strict over iterations:

| Iteration | Blocking Severities |
|-----------|-------------------|
| 1-2 | All (critical, major, minor, cosmetic) |
| 3 | Critical, major, minor (cosmetic informational) |
| 4+ | Critical only |

This prevents infinite loops while maintaining quality. By iteration 4, only critical issues (security vulnerabilities, data loss, fundamental incorrectness) block progress. The deescalated findings are still recorded in review.md for visibility.

Both the raw verdict and deescalated verdict are recorded in the artifact frontmatter for auditability.

**Note:** Deescalation applies to reviewer findings, not to deterministic pre-checks. Build/lint/test failures always block regardless of iteration — you cannot deescalate past "code doesn't compile."

## Spec mismatch detection

ari-review operates within Loop2 — it reviews execution of an atomic task. But sometimes review reveals that the original specification (from Loop1) was wrong. The spec-compliance reviewer has a dedicated `spec-mismatch` tag for this case.

When detected, the artifact includes a **Spec Mismatch Alert** section. The pipeline does NOT auto-escalate to Loop1 — this is a human triage decision. The alert provides enough context for a human to decide whether to:
- Override and accept (the spec was technically wrong but the implementation is correct)
- Escalate to Loop1 (re-refine the specification)
- Abort the task

## Edge cases

- **Empty diff** — Fail before dispatch. An executed task with no code changes is a pipeline error, not a reviewable state.
- **Pre-check failure** — Short-circuit to minor verdict. No tokens spent on reviewers. Actionable failure output in Re-execution Guidance.
- **No test command detected** — Skip that pre-check, log as informational, proceed to reviewers. Don't block the review because the project doesn't have tests.
- **Structural build failure** — Orchestrator may upgrade from minor to major if the failure pattern suggests a design problem (type errors across many files, dependency conflicts). Use judgment sparingly.
- **1 reviewer failure** — Proceed with 2. Note the missing perspective in Methodology. The deterministic protocol applies to available verdicts.
- **2+ reviewer failures** — Fail the skill. Two missing perspectives means the review is not meaningful.
- **First iteration** — Full severity blocking. All findings matter.
- **High iteration (4+)** — Only critical findings block. Pre-check failures still block.
- **Deescalation changes verdict** — Both raw and final verdicts are recorded. The breadcrumb explicitly notes deescalation so the user understands why a task with open findings is proceeding.
- **Minor verdict routing** — ari-execute reads the Re-execution Guidance section and uses it as context for re-entry.
- **Major verdict routing** — ari-plan reads the Re-planning Guidance section and restarts from the design sub-phase.
- **Spec mismatch** — Does not change the verdict. A task can have a PASS verdict with a spec mismatch alert — the implementation is correct relative to the plan, but the plan was based on a flawed spec.

## Failure modes

- **Sycophantic reviewers** — Despite adversarial framing, reviewers may default to PASS. Mitigation: strong "Do Not Trust" preamble, structured output format that makes empty issue sections conspicuous, tool access for independent verification, complexity-calibrated depth expectations.
- **False MAJOR** — A reviewer may flag MAJOR for an issue that's actually fixable by re-execution. Mitigation: clear verdict criteria distinguishing "needs re-plan" (MAJOR) from "needs re-execution" (MINOR). The key question: can this be fixed without changing the design?
- **Deescalation masking real issues** — At iteration 4+, only critical findings block. A genuinely important major issue might be deescalated. Mitigation: raw verdict is always recorded; the human can see what was deescalated and override.
- **Diff too large for context** — Very large diffs may exceed subagent context windows. Mitigation: reviewers have tool access and can read individual files. The diff serves as an index of changes; reviewers drill into specific files.
- **Conflicting reviewer findings** — One reviewer says the code is correct, another says it doesn't match the spec. Mitigation: Disagreements section documents both positions without resolution. The deterministic verdict protocol takes the most severe position.
- **Flaky tests** — Tests may fail intermittently, causing false minor verdicts. Mitigation: the Re-execution Guidance includes the failure output so the re-executor can identify flakiness. Over iterations, if the same test fails inconsistently, the pattern becomes visible in retro-log.yaml.
- **Pre-check command detection fails** — If the project has non-standard tooling, auto-detection may miss the test command. Mitigation: fall back gracefully (skip the check, note in Methodology), and the implementation plan is checked first as it likely names the correct commands.
