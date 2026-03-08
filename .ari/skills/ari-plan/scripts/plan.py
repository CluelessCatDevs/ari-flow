#!/usr/bin/env python3
"""ari-plan — 8-step workflow for implementation planning.

Produces a locked implementation plan through three sequential sub-phases
(design, code, docs), each with embedded QR gates using dedicated reviewer
subagents.

Steps:
  1: LOAD         — State validation, read artifacts, detect re-entry/resume
  2: DESIGN-WORK  — Architecture decisions, approach, constraints, risks
  3: DESIGN-QR    — Dispatch design reviewer subagent, route on verdict
  4: CODE-WORK    — File-level change specifications (strict diff)
  5: CODE-QR      — Dispatch code reviewer subagent(s), route on verdict
  6: DOCS-WORK    — Documentation amendments
  7: DOCS-QR      — Dispatch docs reviewer subagent, route on verdict
  8: FINALIZE     — Write implementation-plan.md, update state, retro, breadcrumb

Usage:
    python3 plan.py --step 1 --task-id REQ-20260218-001
"""

import argparse
import sys
import textwrap
from pathlib import Path

# ─── Shared workflow infrastructure ──────────────────────────────────────────
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "lib"))
from workflow.step import format_step, build_invoke, escape_xml  # noqa: E402
from workflow.types import (  # noqa: E402
    deescalation_note,
    deescalation_rules,
    blocking_severities,
)

SCRIPT_PATH = ".ari/skills/ari-plan/scripts/plan.py"
AGENT_DIR = ".ari/skills/ari-plan/agents"
TEMPLATE_PATH = ".ari/templates/implementation-plan.md"


def _invoke(step: int, task_id: str, extra_args: str = "") -> str:
    """Build an <invoke> command for a plan step."""
    return build_invoke(SCRIPT_PATH, step, "task-id", task_id, extra_args)


# ─── Step 1: LOAD ───────────────────────────────────────────────────────────


def step_1_load(task_id: str) -> str:
    """LOAD — State validation, read artifacts, detect re-entry/resume."""
    actions = textwrap.dedent(f"""\
        Task ID: {task_id}

        PART A — Pipeline state validation

        1. Read `.ari-artifacts/state/requests.json`.
           If `.ari-artifacts/` doesn't exist → STOP: "No pipeline state found."

        2. Find the entry matching `{task_id}`.
           If not found → STOP: "Task `{task_id}` not found in pipeline state."

        3. Extract `request_id`:
           - If `parent_id` is null or absent → request_id = `{task_id}`
           - Otherwise → request_id = `parent_id`

        4. Check the status field to determine entry mode:
           - `rebased` → NORMAL entry. Proceed from design sub-phase.
           - `setup` → STOP: "Task not yet pre-planned. Run `/ari-pre-plan {task_id}` first."
           - `plan-design:done` → RESUME. Design passed. Skip to code sub-phase.
           - `plan-code:done` → RESUME. Code passed. Skip to docs sub-phase.
           - `reviewed:major` → RE-ENTRY from ari-review. Analyze review feedback.
           - `new` → STOP: "Task not yet through Loop1."
           - `defined` → STOP: "Task not yet refined."
           - `refined` → STOP: "Task not yet extended."
           - `extended` → STOP: "Task not yet challenged."
           - `challenged:*` → STOP: "Task not yet decomposed."
           - `decomposed:*` → STOP: "Task not yet set up. Run `/ari-setup` first."
           - `plan-docs:done` → STOP: "Already planned. Run `/ari-execute {task_id}` to continue."
           - Any other → STOP: "Unexpected status for planning."

        PART B — Read input artifacts

        Artifact base path: `.ari-artifacts/artifacts/<request_id>/tasks/{task_id}/`

        5. Read `setup.md` — parse frontmatter for worktree_path, branch, base info, dependencies, rebase strategy.
           If missing → STOP: "Setup artifact not found."

        6. Read the task specification:
           - If request_id == {task_id} (atomic, no parent):
             Read `.ari-artifacts/artifacts/{task_id}/extended.md`
           - Otherwise (compound sub-item):
             Read `.ari-artifacts/artifacts/<request_id>/{task_id}/request.md`

        7. Read `.ari-artifacts/artifacts/<request_id>/definition.md` — parse `type` and `complexity` from frontmatter.

        PART C — Re-entry analysis (only if status = reviewed:major)

        8. If RE-ENTRY:
           Read `.ari-artifacts/artifacts/<request_id>/tasks/{task_id}/review.md`.
           Analyze the review findings to determine which sub-phases need rework:
           - Design issues (architecture, decisions, constraints) → restart from DESIGN
           - Code issues only (file specs, patterns, coverage) → restart from CODE
           - Docs issues only (temporal contamination, missing docs) → restart from DOCS
           Record: re_entry_target = design | code | docs

        PART D — Rebase verification (safety check)

        9. If setup.md shows `rebase_strategy` is NOT `none`:
           Verify the rebase was performed by `/ari-pre-plan`:
           `git -C <worktree_path> log --oneline -1`
           If the worktree branch is still at the original base_commit:
           → STOP: "Worktree not rebased. Run `/ari-pre-plan {task_id}` first."

        PART E — Codebase context

        10. Explore the worktree to understand the codebase:
            - Read the project's README or main entry point
            - Identify key directories and patterns
            - Note conventions (naming, file structure, error handling)
            This context informs design decisions in the next step.

        PART F — Summary

        Record for subsequent steps:
        - task_id: {task_id}
        - request_id: <from step 3>
        - artifact_path: .ari-artifacts/artifacts/<request_id>/tasks/{task_id}/
        - worktree_path: <from setup.md>
        - complexity: <from definition.md>
        - entry_mode: normal | resume | re-entry
        - re_entry_target: design | code | docs (if re-entry)
        - task_spec: <summary of what needs to be built>""")

    invoke_design = _invoke(2, task_id)
    invoke_code = _invoke(4, task_id)
    invoke_docs = _invoke(6, task_id)
    invoke_reentry_design = _invoke(2, task_id, "--reentry")
    invoke_reentry_code = _invoke(4, task_id, "--reentry")
    invoke_reentry_docs = _invoke(6, task_id, "--reentry")

    invoke_after = textwrap.dedent(f"""\
        <invoke_after>
          <if_normal>{invoke_design}</if_normal>
          <if_resume_code>{invoke_code}</if_resume_code>
          <if_resume_docs>{invoke_docs}</if_resume_docs>
          <if_reentry_design>{invoke_reentry_design}</if_reentry_design>
          <if_reentry_code>{invoke_reentry_code}</if_reentry_code>
          <if_reentry_docs>{invoke_reentry_docs}</if_reentry_docs>
        </invoke_after>

        Choose based on entry mode:
        - NORMAL (status was setup) → <if_normal>
        - RESUME from plan-design:done → <if_resume_code>
        - RESUME from plan-code:done → <if_resume_docs>
        - RE-ENTRY targeting design → <if_reentry_design>
        - RE-ENTRY targeting code → <if_reentry_code>
        - RE-ENTRY targeting docs → <if_reentry_docs>""")

    return format_step(1, 8, "State Validation + Context Loading", "LOAD",
                       actions, invoke_after, "ari-plan", show_mandate=True)


# ─── Step 2: DESIGN-WORK ────────────────────────────────────────────────────


def step_2_design_work(task_id: str, qr_iteration: int,
                       reentry: bool) -> str:
    """DESIGN-WORK — Architecture decisions, approach, constraints, risks."""
    iteration_context = ""
    if qr_iteration > 1:
        iteration_context = textwrap.dedent(f"""\

        ── QR RETRY (iteration {qr_iteration}) ──
        This is a retry. The design reviewer found issues in the previous iteration.
        Review the findings from the DESIGN-QR step above and address each one.
        Do NOT discard previous work — revise the specific areas flagged by the reviewer.
        {deescalation_note(qr_iteration)}
        """)
    elif reentry:
        iteration_context = textwrap.dedent("""\

        ── RE-ENTRY FROM ARI-REVIEW ──
        This is a re-plan triggered by ari-review returning reviewed:major.
        Read the review findings from review.md (loaded in step 1).
        Revise the design to address the review's design-level concerns.
        Preserve decisions that were NOT flagged — do not restart from scratch.
        """)

    actions = textwrap.dedent(f"""\
        Task ID: {task_id}
        Sub-phase: DESIGN (iteration {qr_iteration}/5){iteration_context}

        Produce the DESIGN section of the implementation plan. Work in the
        task's worktree (path from setup.md).

        PART A — Architecture Decisions (ADR format)

        For each non-trivial decision:

        ### Decision: <title>

        **Context:** What forces are at play? What constraints exist?
        **Options considered:**
        1. <option A> — <pros/cons>
        2. <option B> — <pros/cons>
        3. <option C> — <pros/cons> (if applicable)
        **Chosen:** <option>
        **Rationale:** Why this option over the others.
        **Consequences:** What this decision enables and constrains going forward.

        Minimum decisions to document:
        - Overall approach (how to implement the task)
        - Key technical choices (libraries, patterns, data structures)
        - Integration approach (how new code connects to existing code)

        PART B — Approach

        A concise description of the implementation approach:
        - What will be built
        - How it connects to existing code
        - The sequence of changes

        PART C — Constraints

        List ALL constraints:
        - From the task spec (acceptance criteria, scope boundaries)
        - From the codebase (existing patterns, conventions, dependencies)
        - From the architecture (API contracts, data schemas, performance)
        - From the environment (language version, framework version)

        PART D — Risks & Mitigations

        | Risk | Likelihood | Impact | Mitigation |
        |------|-----------|--------|------------|

        Include at minimum:
        - Integration risks (conflicts with existing code)
        - Behavioral risks (edge cases, error conditions)
        - Performance risks (if applicable)

        PART E — Rejected Alternatives

        For each major decision, briefly note what was NOT chosen and why.
        This prevents future revisiting of already-evaluated approaches.

        OUTPUT: Present the complete design section. This will be reviewed
        by a QR subagent in the next step.""")

    invoke = (f"<invoke_after>\n  "
              f"{_invoke(3, task_id, f'--qr-iteration {qr_iteration}')}"
              f"\n</invoke_after>")

    return format_step(2, 8, "Design Sub-Phase", "DESIGN-WORK", actions,
                       invoke, "ari-plan")


# ─── Step 3: DESIGN-QR ──────────────────────────────────────────────────────


def step_3_design_qr(task_id: str, qr_iteration: int) -> str:
    """DESIGN-QR — Dispatch design reviewer subagent, route on verdict."""
    sev = blocking_severities(qr_iteration)
    sev_str = ", ".join(sorted(sev))
    force = qr_iteration >= 5

    actions = textwrap.dedent(f"""\
        Task ID: {task_id}
        QR Iteration: {qr_iteration}/5
        {deescalation_note(qr_iteration)}

        Dispatch a **design reviewer** subagent using the Task tool:

        - subagent_type: "general-purpose"
        - Read the agent definition from: {AGENT_DIR}/qr-design-reviewer.md
        - In the prompt, include:
          1. The FULL design section produced in step 2 (all ADRs, approach, constraints, risks, rejected alternatives)
          2. The task specification (from step 1)
          3. The task complexity classification
          4. These deescalation rules:
             {deescalation_rules(qr_iteration)}
             Blocking severities: {sev_str}
          5. Instruct the reviewer to follow the output format in its agent definition

        After the subagent returns, parse its response:

        1. Extract the verdict: PASS or FAIL
        2. Extract blocking findings (findings at blocking severities)
        3. Extract informational findings
        4. Note the complexity concordance assessment

        Record: verdict, all findings, concordance note""")

    if force:
        # Max iterations reached — force proceed
        actions += textwrap.dedent("""

        NOTE: This is iteration 5 (maximum). Regardless of verdict, FORCE PROCEED
        to the code sub-phase. Log any remaining findings as informational.""")

        invoke_after = textwrap.dedent(f"""\
            <invoke_after>
              {_invoke(4, task_id)}
            </invoke_after>

            Maximum QR iterations reached. Proceeding to code sub-phase regardless of verdict.
            Update state: read `.ari-artifacts/state/requests.json`, set status to `plan-design:done`,
            set `updated_at` to current ISO 8601 timestamp. Write the file back.""")
    else:
        invoke_pass = _invoke(4, task_id)
        invoke_fail = _invoke(2, task_id,
                              f"--qr-iteration {qr_iteration + 1}")

        invoke_after = textwrap.dedent(f"""\
            <invoke_after>
              <if_pass>{invoke_pass}</if_pass>
              <if_fail>{invoke_fail}</if_fail>
            </invoke_after>

            Choose based on the reviewer's verdict:
            - PASS (no blocking findings) → <if_pass>
              Before invoking: update state in `.ari-artifacts/state/requests.json`:
              set status to `plan-design:done`, set `updated_at` to current ISO 8601. Write the file back.
            - FAIL (has blocking findings) → <if_fail>""")

    return format_step(3, 8, "Design Quality Review", "DESIGN-QR", actions,
                       invoke_after, "ari-plan")


# ─── Step 4: CODE-WORK ──────────────────────────────────────────────────────


def step_4_code_work(task_id: str, qr_iteration: int,
                     reentry: bool) -> str:
    """CODE-WORK — File-level change specifications (strict diff)."""
    iteration_context = ""
    if qr_iteration > 1:
        iteration_context = textwrap.dedent(f"""\

        ── QR RETRY (iteration {qr_iteration}) ──
        This is a retry. The code reviewer found issues in the previous iteration.
        Review the findings from the CODE-QR step above and address each one.
        Do NOT discard previous work — revise the specific file specs flagged.
        {deescalation_note(qr_iteration)}
        """)
    elif reentry:
        iteration_context = textwrap.dedent("""\

        ── RE-ENTRY FROM ARI-REVIEW ──
        This is a re-plan triggered by ari-review returning reviewed:major.
        Read the review findings from review.md (loaded in step 1).
        Revise code specs to address the review's code-level concerns.
        Preserve specs that were NOT flagged.
        """)

    actions = textwrap.dedent(f"""\
        Task ID: {task_id}
        Sub-phase: CODE (iteration {qr_iteration}/5){iteration_context}

        Produce the CODE SPECIFICATIONS section of the implementation plan.
        Base these on the design decisions from the DESIGN sub-phase.

        PART A — Identify files to change

        Using the design decisions and the codebase (in the worktree), identify
        every file that needs to be created or modified. For each file:
        - Action: create | modify | delete
        - Wave: dependency-ordered group number (see wave assignment below)
        - Decision reference: which ADR(s) drive this change
        - Intent: what this change accomplishes (behavioral, not mechanical)

        WAVE ASSIGNMENT:
        Assign each file to a wave (integer starting at 1). Waves define
        execution order — ari-execute applies Wave 1 before Wave 2, etc.
        Files within the same wave are independent and can be applied in parallel.
        Rules:
        - If file B depends on changes in file A (e.g., B imports a new symbol
          from A, or B extends a class created in A), A must be in an earlier wave.
        - Files with no cross-dependencies can share the same wave.
        - Prefer fewer waves (less overhead) but NEVER violate dependencies.
        - If all files are independent, use a single wave (Wave 1).

        Present as a summary table:

        | File | Action | Wave | Decision Ref | Intent |
        |------|--------|------|-------------|--------|

        PART B — Write file specifications (strict diff format)

        For each file, produce a detailed change specification:

        ### <file_path>

        **Action:** create | modify
        **Wave:** <wave number>
        **Decision:** <ADR reference>
        **Intent:** <what this change accomplishes and why>

        For MODIFIED files, use the strict diff format:

        ```diff
        @@ approximate line range @@
        <3+ lines of context BEFORE the change — these are authoritative anchors>
        - <lines to remove>
        + <lines to add>
        <3+ lines of context AFTER the change — these are authoritative anchors>
        ```

        **Behavioral intent:** <what this diff accomplishes — "adds validation for
        empty input" not "adds an if statement">

        STRICT DIFF RULES:
        - Context lines are AUTHORITATIVE ANCHORS — they must exist verbatim in the file.
          Read the actual file to verify. If context lines don't match, the spec is wrong.
        - Line numbers are APPROXIMATE HINTS — they help locate the region but may drift.
          The context lines are what ari-execute uses to find the right location.
        - Use 3+ context lines before and after each change block.
        - Choose context lines that are UNIQUE in the file (not generic like `}}` or `return`).
        - Each diff block should be self-contained — applying it should not break surrounding code.

        For NEW files, provide the complete file content:

        ```<language>
        <full file content>
        ```

        PART C — Verify coverage

        Cross-reference every design decision against the file specs:
        - Each decision should trace to at least one file spec
        - Each file spec should trace to at least one decision
        - Flag any gaps

        OUTPUT: Present the complete code specifications section.""")

    invoke = (f"<invoke_after>\n  "
              f"{_invoke(5, task_id, f'--qr-iteration {qr_iteration}')}"
              f"\n</invoke_after>")

    return format_step(4, 8, "Code Sub-Phase", "CODE-WORK", actions,
                       invoke, "ari-plan")


# ─── Step 5: CODE-QR ────────────────────────────────────────────────────────


def step_5_code_qr(task_id: str, qr_iteration: int) -> str:
    """CODE-QR — Dispatch code reviewer subagent(s), route on verdict."""
    sev = blocking_severities(qr_iteration)
    sev_str = ", ".join(sorted(sev))
    force = qr_iteration >= 5

    actions = textwrap.dedent(f"""\
        Task ID: {task_id}
        QR Iteration: {qr_iteration}/5
        {deescalation_note(qr_iteration)}

        ADAPTIVE REVIEW — choose review mode based on file spec count:

        Count the number of file specifications produced in step 4.

        ── IF 5 OR FEWER FILE SPECS ──

        Dispatch a SINGLE code reviewer subagent using the Task tool:

        - subagent_type: "general-purpose"
        - Read the agent definition from: {AGENT_DIR}/qr-code-reviewer.md
        - In the prompt, include:
          1. ALL file specifications from step 4
          2. The design decisions they trace to
          3. The task complexity classification
          4. Deescalation rules:
             {deescalation_rules(qr_iteration)}
             Blocking severities: {sev_str}
          5. Instruct the reviewer to follow the output format in its agent definition

        ── IF MORE THAN 5 FILE SPECS ──

        Dispatch MULTIPLE code reviewer subagents in PARALLEL (all in a single message):

        Batch the file specs into groups of ~5. For each batch:
        - subagent_type: "general-purpose"
        - Read the agent definition from: {AGENT_DIR}/qr-code-reviewer.md
        - Include the batch's file specs + related design decisions
        - Same deescalation rules and complexity info as above

        After all reviewers return, MERGE their findings:
        - Combine all blocking findings
        - Combine all informational findings
        - Deduplicate findings that appear in multiple batches
        - Aggregate the coverage matrix across batches
        - Overall verdict: FAIL if ANY batch has blocking findings, PASS otherwise

        ── AFTER REVIEW (both modes) ──

        Parse the response(s):
        1. Extract the verdict: PASS or FAIL
        2. Extract blocking findings
        3. Extract informational findings
        4. Note the coverage matrix and concordance

        Record: verdict, all findings, review mode used (single/parallel)""")

    if force:
        actions += textwrap.dedent("""

        NOTE: This is iteration 5 (maximum). Regardless of verdict, FORCE PROCEED
        to the docs sub-phase. Log any remaining findings as informational.""")

        invoke_after = textwrap.dedent(f"""\
            <invoke_after>
              {_invoke(6, task_id)}
            </invoke_after>

            Maximum QR iterations reached. Proceeding to docs sub-phase regardless of verdict.
            Update state: read `.ari-artifacts/state/requests.json`, set status to `plan-code:done`,
            set `updated_at` to current ISO 8601 timestamp. Write the file back.""")
    else:
        invoke_pass = _invoke(6, task_id)
        invoke_fail = _invoke(4, task_id,
                              f"--qr-iteration {qr_iteration + 1}")

        invoke_after = textwrap.dedent(f"""\
            <invoke_after>
              <if_pass>{invoke_pass}</if_pass>
              <if_fail>{invoke_fail}</if_fail>
            </invoke_after>

            Choose based on the reviewer's verdict:
            - PASS (no blocking findings) → <if_pass>
              Before invoking: update state in `.ari-artifacts/state/requests.json`:
              set status to `plan-code:done`, set `updated_at` to current ISO 8601. Write the file back.
            - FAIL (has blocking findings) → <if_fail>""")

    return format_step(5, 8, "Code Quality Review", "CODE-QR", actions,
                       invoke_after, "ari-plan")


# ─── Step 6: DOCS-WORK ──────────────────────────────────────────────────────


def step_6_docs_work(task_id: str, qr_iteration: int,
                     reentry: bool) -> str:
    """DOCS-WORK — Documentation amendments."""
    iteration_context = ""
    if qr_iteration > 1:
        iteration_context = textwrap.dedent(f"""\

        ── QR RETRY (iteration {qr_iteration}) ──
        This is a retry. The docs reviewer found issues in the previous iteration.
        Review the findings from the DOCS-QR step above and address each one.
        {deescalation_note(qr_iteration)}
        """)
    elif reentry:
        iteration_context = textwrap.dedent("""\

        ── RE-ENTRY FROM ARI-REVIEW ──
        This is a re-plan triggered by ari-review returning reviewed:major.
        Read the review findings from review.md (loaded in step 1).
        Revise documentation amendments to address the review's docs-level concerns.
        Preserve amendments that were NOT flagged.
        """)

    actions = textwrap.dedent(f"""\
        Task ID: {task_id}
        Sub-phase: DOCS (iteration {qr_iteration}/5){iteration_context}

        Produce the DOCUMENTATION AMENDMENTS section of the implementation plan.
        Base these on the design decisions and code specifications from previous sub-phases.

        PART A — Identify documentation needs

        For each file being created or modified in the code specs:

        1. **Inline comments** — Does the code need WHY comments? Only where the
           reasoning isn't obvious from the code itself. Never comment WHAT the
           code does — the code is self-documenting for that.

        2. **Module/file-level docs** — Does the file's header doc need updating?
           New files need module-level documentation. Modified files may need
           updated descriptions.

        3. **Public API docs** — If public interfaces change (new functions,
           changed signatures, new config options), update or create API documentation.

        4. **README updates** — If user-visible behavior changes, update the README
           or relevant user-facing docs.

        PART B — Write documentation amendments

        For each documentation change:

        ### <file_path> — <change_type>

        **Type:** inline_comment | module_doc | api_doc | readme | other
        **Rationale:** <which design decision drives this doc change>

        <The actual documentation content or diff>

        CRITICAL RULES:
        - NO TEMPORAL CONTAMINATION. Write as if the feature always existed.
          BAD: "Added validation for empty inputs"
          GOOD: "Validates that inputs are non-empty before processing"
        - FOCUS ON WHY. Explain reasoning, not mechanics.
          BAD: "// Check if user is authenticated"
          GOOD: "// Gate on authentication — unauthenticated requests could expose
          // internal state through error messages (see Decision: Error Handling)"
        - SOURCE RATIONALE FROM DECISIONS. Every explanation should trace to an ADR.
          Don't invent rationale that contradicts or ignores the design decisions.

        PART C — Coverage check

        For each code spec file, confirm:
        - New public interfaces have API docs
        - Non-obvious logic has WHY comments
        - User-visible changes have README updates

        Report any intentional omissions (e.g., "No docs needed for internal
        helper — logic is self-evident").

        OUTPUT: Present the complete documentation amendments section.""")

    invoke = (f"<invoke_after>\n  "
              f"{_invoke(7, task_id, f'--qr-iteration {qr_iteration}')}"
              f"\n</invoke_after>")

    return format_step(6, 8, "Docs Sub-Phase", "DOCS-WORK", actions,
                       invoke, "ari-plan")


# ─── Step 7: DOCS-QR ────────────────────────────────────────────────────────


def step_7_docs_qr(task_id: str, qr_iteration: int) -> str:
    """DOCS-QR — Dispatch docs reviewer subagent, route on verdict."""
    sev = blocking_severities(qr_iteration)
    sev_str = ", ".join(sorted(sev))
    force = qr_iteration >= 5

    actions = textwrap.dedent(f"""\
        Task ID: {task_id}
        QR Iteration: {qr_iteration}/5
        {deescalation_note(qr_iteration)}

        Dispatch a **docs reviewer** subagent using the Task tool:

        - subagent_type: "general-purpose"
        - Read the agent definition from: {AGENT_DIR}/qr-docs-reviewer.md
        - In the prompt, include:
          1. The FULL documentation amendments from step 6
          2. The design decisions they reference (for rationale tracing)
          3. The code specifications (for accuracy verification)
          4. Deescalation rules:
             {deescalation_rules(qr_iteration)}
             Blocking severities: {sev_str}
          5. Instruct the reviewer to follow the output format in its agent definition

        After the subagent returns, parse its response:

        1. Extract the verdict: PASS or FAIL
        2. Extract blocking findings
        3. Extract informational findings
        4. Note the temporal contamination scan results

        Record: verdict, all findings, temporal contamination instances""")

    if force:
        actions += textwrap.dedent("""

        NOTE: This is iteration 5 (maximum). Regardless of verdict, FORCE PROCEED
        to finalization. Log any remaining findings as informational.""")

        invoke_after = textwrap.dedent(f"""\
            <invoke_after>
              {_invoke(8, task_id)}
            </invoke_after>

            Maximum QR iterations reached. Proceeding to finalization regardless of verdict.""")
    else:
        invoke_pass = _invoke(8, task_id)
        invoke_fail = _invoke(6, task_id,
                              f"--qr-iteration {qr_iteration + 1}")

        invoke_after = textwrap.dedent(f"""\
            <invoke_after>
              <if_pass>{invoke_pass}</if_pass>
              <if_fail>{invoke_fail}</if_fail>
            </invoke_after>

            Choose based on the reviewer's verdict:
            - PASS (no blocking findings) → <if_pass>
            - FAIL (has blocking findings) → <if_fail>""")

    return format_step(7, 8, "Docs Quality Review", "DOCS-QR", actions,
                       invoke_after, "ari-plan")


# ─── Step 8: FINALIZE ───────────────────────────────────────────────────────


def step_8_finalize(task_id: str) -> str:
    """FINALIZE — Write implementation-plan.md, update state, retro."""
    actions = textwrap.dedent(f"""\
        Task ID: {task_id}

        PART A — Assemble implementation plan

        Read the template from `{TEMPLATE_PATH}`.

        Compile the COMPLETE implementation plan from all sub-phase outputs:
        - Design section: ADRs, approach, constraints, risks, rejected alternatives
          (from step 2, as refined through QR iterations)
        - Code section: file change summary table + file specifications with strict diffs
          (from step 4, as refined through QR iterations)
        - Docs section: documentation amendments
          (from step 6, as refined through QR iterations)
        - QR summary: iterations per sub-phase, final verdicts, findings addressed,
          any force-proceeds

        Fill in the template frontmatter:
        - id: {task_id}
        - request_id: <from step 1>
        - created_at: current ISO 8601 timestamp
        - status: plan-docs:done
        - complexity: <from definition.md>
        - plan_iterations: design_qr/code_qr/docs_qr iteration counts
        - re_entry: false (or "from reviewed:major" if this was a re-plan)
        - force_proceeded: true/false for each sub-phase

        Write to: `.ari-artifacts/artifacts/<request_id>/tasks/{task_id}/implementation-plan.md`

        PART B — State update

        Read `.ari-artifacts/state/requests.json`, find {task_id}, update:
        - `status` → `"plan-docs:done"`
        - `updated_at` → current ISO 8601 timestamp
        Write the updated file back.

        PART C — Tier 1 retro

        Append a YAML entry to `.ari-artifacts/artifacts/<request_id>/tasks/{task_id}/retro-log.yaml`.
        Create the file if it doesn't exist (start with an empty YAML list).

        Budget: <500 tokens. Use ONLY session context — no additional file reads.

        ```yaml
        - id: <generate a UUID>
          timestamp: <ISO 8601>
          skill: ari-plan
          loop: loop2
          task_id: {task_id}
          session_id: null
          duration_seconds: <estimate from session start>
          status: success
          complexity: <from definition.md>
          qr_iterations:
            design: <count>
            code: <count>
            docs: <count>
          force_proceeded:
            design: <true/false>
            code: <true/false>
            docs: <true/false>
          re_entry: <false or source>
          file_specs_count: <number of file specifications>
          review_mode: <single or parallel (for code QR)>
          outcome_summary: "<max 2 sentences — what happened>"
          surprise: "<max 2 sentences — what deviated from expectation>"
          decisions_under_uncertainty:
            - "<judgment call>"
          self_critique: "<max 2 sentences>"
          tags:
            - plan
            - <complexity>
        ```

        PART D — Breadcrumb

        Report:
          Planned {task_id} — implementation plan locked.
          Artifact: .ari-artifacts/artifacts/<request_id>/tasks/{task_id}/implementation-plan.md

          Sub-phase summary:
          - Design: <N> QR iterations, <verdict>
          - Code: <N> QR iterations, <verdict>, <M> file specs
          - Docs: <N> QR iterations, <verdict>

          Next: /ari-execute {task_id}""")

    invoke_after = textwrap.dedent("""\
        WORKFLOW COMPLETE — Planning finished.
        Implementation plan is locked. Next skill: ari-execute.""")

    return format_step(8, 8, "Artifact Assembly + State Update", "FINALIZE",
                       actions, invoke_after, "ari-plan")


# ─── Main ────────────────────────────────────────────────────────────────────


def main():
    parser = argparse.ArgumentParser(
        description="ari-plan — 8-step implementation planning workflow")
    parser.add_argument("--step", type=int, required=True,
                        choices=range(1, 9),
                        help="Step number (1-8)")
    parser.add_argument("--task-id", required=True,
                        help="Task ID (REQ-YYYYMMDD-NNN-slug or sub-item ID)")
    parser.add_argument("--qr-iteration", type=int, default=1,
                        help="QR iteration (default: 1, max: 5)")
    parser.add_argument("--reentry", action="store_true",
                        help="Re-entry from ari-review (reviewed:major)")
    args = parser.parse_args()

    task_id = args.task_id
    qr_iter = args.qr_iteration

    if args.step == 1:
        print(step_1_load(task_id))
    elif args.step == 2:
        print(step_2_design_work(task_id, qr_iter, args.reentry))
    elif args.step == 3:
        print(step_3_design_qr(task_id, qr_iter))
    elif args.step == 4:
        print(step_4_code_work(task_id, qr_iter, args.reentry))
    elif args.step == 5:
        print(step_5_code_qr(task_id, qr_iter))
    elif args.step == 6:
        print(step_6_docs_work(task_id, qr_iter, args.reentry))
    elif args.step == 7:
        print(step_7_docs_qr(task_id, qr_iter))
    elif args.step == 8:
        print(step_8_finalize(task_id))


if __name__ == "__main__":
    main()
