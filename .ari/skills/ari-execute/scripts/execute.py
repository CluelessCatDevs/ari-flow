#!/usr/bin/env python3
"""ari-execute — 7-step workflow for plan execution.

Applies a locked implementation plan to actual files through two phases
(code, docs), each with embedded QR gates. Uses an orchestrator pattern
with subagent executors for context hygiene and parallel wave execution.

Steps:
  1: LOAD          — State validation, read plan, detect entry mode
  2: RECONCILE     — Classify file specs as applied/pending (crash recovery)
  3: CODE-EXECUTE  — Dispatch code executor subagents per wave
  4: CODE-QR       — Deterministic checks + QR review, route on verdict
  5: DOCS-EXECUTE  — Dispatch docs executor subagents per wave
  6: DOCS-QR       — QR review, route on verdict
  7: FINALIZE      — Write execution-log.md, update state, retro, breadcrumb

Usage:
    python3 execute.py --step 1 --task-id REQ-20260218-001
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

SCRIPT_PATH = ".ari/skills/ari-execute/scripts/execute.py"
AGENT_DIR = ".ari/skills/ari-execute/agents"
TEMPLATE_PATH = ".ari/templates/execution-log.md"


def _invoke(step: int, task_id: str, extra_args: str = "") -> str:
    """Build an <invoke> command for an execute step."""
    return build_invoke(SCRIPT_PATH, step, "task-id", task_id, extra_args)


# ─── Step 1: LOAD ───────────────────────────────────────────────────────────


def step_1_load(task_id: str) -> str:
    """LOAD — State validation, read plan, detect entry mode."""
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
           - `plan-docs:done` → NORMAL entry. Full execution from code phase.
           - `code-applied` → RESUME. Code phase done. Skip to docs phase.
           - `reviewed:minor` → RE-ENTRY from ari-review. Re-execute with feedback.
           - `executing` → CRASH RECOVERY. Partial execution detected.
           - `executed` → STOP: "Already executed. Run `/ari-review {task_id}` to continue."
           - `plan-design:done` | `plan-code:done` → STOP: "Planning not complete. Run `/ari-plan {task_id}`."
           - `setup` → STOP: "Not yet planned. Run `/ari-plan {task_id}` first."
           - Any other → STOP: "Unexpected status for execution."

        PART B — Read input artifacts

        Artifact base path: `.ari-artifacts/artifacts/<request_id>/tasks/{task_id}/`

        5. Read `implementation-plan.md` — parse frontmatter and full content.
           If missing → STOP: "Implementation plan not found."
           Extract:
           - File specifications (code section): file path, action, decision ref, wave, intent, diff/content
           - Documentation amendments (docs section): file path, type, content
           - Complexity classification
           - Wave count and wave assignments

        6. Read `setup.md` — parse worktree_path, branch info.
           If missing → STOP: "Setup artifact not found."

        7. Read the task specification:
           - If request_id == {task_id} (atomic, no parent):
             Read `.ari-artifacts/artifacts/{task_id}/extended.md`
           - Otherwise (compound sub-item):
             Read `.ari-artifacts/artifacts/<request_id>/{task_id}/request.md`

        PART C — Re-entry analysis (only if status = reviewed:minor)

        8. If RE-ENTRY:
           Read `.ari-artifacts/artifacts/<request_id>/tasks/{task_id}/review.md`.
           Extract the review findings. Identify which files need rework.
           Record: re_entry_files = list of files flagged in review.

        PART D — Crash recovery detection (only if status = executing)

        9. If CRASH RECOVERY:
           Note: partial code changes may exist in the worktree.
           Reconciliation (step 2) will determine which file specs were
           already applied and which need execution.

        PART E — Summary

        Record for subsequent steps:
        - task_id: {task_id}
        - request_id: <from step 3>
        - artifact_path: .ari-artifacts/artifacts/<request_id>/tasks/{task_id}/
        - worktree_path: <from setup.md>
        - complexity: <from implementation-plan.md>
        - entry_mode: normal | resume | re-entry | crash-recovery
        - wave_count: <from implementation-plan.md>
        - code_file_specs: <count>
        - docs_amendments: <count>
        - re_entry_files: <list, if re-entry>""")

    invoke_normal = _invoke(3, task_id)
    invoke_crash = _invoke(2, task_id)
    invoke_resume = _invoke(5, task_id)
    invoke_reentry = _invoke(3, task_id, "--fix-mode")

    invoke_after = textwrap.dedent(f"""\
        <invoke_after>
          <if_normal>{invoke_normal}</if_normal>
          <if_crash_recovery>{invoke_crash}</if_crash_recovery>
          <if_resume_docs>{invoke_resume}</if_resume_docs>
          <if_reentry>{invoke_reentry}</if_reentry>
        </invoke_after>

        Choose based on entry mode:
        - NORMAL (status was plan-docs:done) → <if_normal>
          Before invoking: update state to `executing` in requests.json.
        - CRASH RECOVERY (status was executing) → <if_crash_recovery>
        - RESUME (status was code-applied) → <if_resume_docs>
        - RE-ENTRY from reviewed:minor → <if_reentry>
          Before invoking: update state to `executing` in requests.json.
          Write the review findings to `tasks/{task_id}/code-qr-findings.md`
          so the fix-mode step can read them.""")

    return format_step(1, 7, "State Validation + Context Loading", "LOAD",
                       actions, invoke_after, "ari-execute", show_mandate=True)


# ─── Step 2: RECONCILE ──────────────────────────────────────────────────────


def step_2_reconcile(task_id: str) -> str:
    """RECONCILE — Classify file specs against worktree state."""
    actions = textwrap.dedent(f"""\
        Task ID: {task_id}

        This step runs only on CRASH RECOVERY (status was `executing`).
        The worktree may have partial code changes from a prior interrupted session.

        PART A — Git diff analysis

        1. In the worktree (path from setup.md), run:
           `git -C <worktree_path> diff --name-only`
           to list all modified files.

        2. For each file specification in implementation-plan.md, classify:

           a) Check if the file appears in the git diff:
              - NOT in diff → `pending` (not yet applied)
              - In diff → needs deeper check (step b)

           b) For files in the diff, compare the actual changes against the plan:
              - Read the current file content
              - Compare against the plan's expected diff/content
              - If the changes match the plan → `applied`
              - If the changes partially match or differ → `ambiguous`

        PART B — Ambiguous file verification

        3. For each `ambiguous` file, dispatch a Task subagent:
           - subagent_type: "general-purpose"
           - Prompt: "Read file <path> in worktree <worktree_path>.
             Compare its current content against this planned change:
             <include the file spec from implementation-plan.md>.
             Determine: was this planned change fully applied? Report:
             APPLIED (change is present and correct),
             PARTIAL (some changes applied, some missing),
             NOT_APPLIED (change not present or incorrect)."

        4. Dispatch ALL ambiguous file checks in parallel.

        PART C — Classification summary

        5. Record the classification for each file spec:
           - `applied` — skip during execution
           - `pending` — execute normally
           - `partial` — execute (agent will apply remaining changes)
           - `not_applied` — execute normally

        6. Determine which waves need execution:
           - A wave needs execution if ANY of its file specs is pending/partial/not_applied
           - A wave can be skipped if ALL its file specs are applied

        7. Report classification summary:
           "Reconciliation complete: <N> applied, <M> pending, <P> partial.
            Waves to execute: <list>. Waves to skip: <list>."

        Record: reconciliation_results (per-file classification, waves to execute)""")

    invoke_after = textwrap.dedent(f"""\
        <invoke_after>
          {_invoke(3, task_id)}
        </invoke_after>

        Proceed to code execution with the reconciliation results.
        The CODE-EXECUTE step will use these results to skip already-applied files.""")

    return format_step(2, 7, "Crash Recovery Reconciliation", "RECONCILE",
                       actions, invoke_after, "ari-execute")


# ─── Step 3: CODE-EXECUTE ───────────────────────────────────────────────────


def step_3_code_execute(task_id: str, qr_iteration: int,
                        fix_mode: bool) -> str:
    """CODE-EXECUTE — Dispatch code executor subagents per wave."""
    iteration_context = ""
    if fix_mode and qr_iteration > 1:
        iteration_context = textwrap.dedent(f"""\

        ── QR FIX MODE (iteration {qr_iteration}) ──
        The code QR reviewer found issues in the previous iteration.
        Read the QR findings from: tasks/<task_id>/code-qr-findings.md
        (written by the CODE-QR step).
        Dispatch executor subagents ONLY for the files flagged in the findings.
        Each subagent receives the QR findings for its files as additional context.
        {deescalation_note(qr_iteration)}
        """)
    elif fix_mode:
        iteration_context = textwrap.dedent("""\

        ── RE-ENTRY FIX MODE ──
        This is a re-execute triggered by ari-review returning reviewed:minor.
        Read the review findings from: tasks/<task_id>/code-qr-findings.md
        (written by the LOAD step from review.md).
        Dispatch executor subagents ONLY for the files flagged in the findings.
        Each subagent receives the review findings for its files as context.
        """)

    actions = textwrap.dedent(f"""\
        Task ID: {task_id}
        Phase: CODE-EXECUTE (QR iteration {qr_iteration}){iteration_context}

        Apply code changes from the locked implementation plan to the worktree.

        PART A — Prepare execution plan

        1. Read the code specifications section of implementation-plan.md.
           Group file specs by wave number.

        2. If reconciliation was run (step 2), filter out `applied` file specs.
           Only execute file specs classified as pending/partial/not_applied.

        3. If in fix mode, read `tasks/<task_id>/code-qr-findings.md`.
           Identify the specific files that need rework.
           Only dispatch for those files.

        PART B — Wave-by-wave execution

        For each wave (in order: wave 1, then wave 2, etc.):

        4. CHECKPOINT: Create a git checkpoint before this wave:
           `git -C <worktree_path> add -A && git -C <worktree_path> commit -m "checkpoint: pre-wave-<N>"`
           (If nothing to commit, skip — no prior changes yet.)

        5. BATCH file specs within this wave:
           Group by directory or decision reference (~3-5 files per batch).
           If the wave has ≤5 files, use a single batch.

        6. DISPATCH executor subagents — ALL batches in this wave in PARALLEL:
           For each batch:
           - subagent_type: "general-purpose"
           - Read the agent definition from: {AGENT_DIR}/code-executor.md
           - In the prompt, include:
             a) The agent definition instructions
             b) The batch's file specs (full diff/content from the plan)
             c) The worktree path
             d) If fix mode: the QR findings for these specific files
           - Launch ALL batch subagents in a single message (parallel)

        7. COLLECT results from all subagents in this wave:
           For each subagent, parse its response:
           - Files successfully applied (path + confirmation)
           - Files that failed to apply (path + error description)

        8. WAVE VERIFICATION:
           a) If ALL files in the wave succeeded → continue to next wave.
           b) If ANY file failed:
              - Attempt rollback: `git -C <worktree_path> checkout .`
                to restore to checkpoint state.
              - Re-dispatch ONLY the failed files (single retry).
              - If retry also fails → STOP execution for this wave.
                Record the failure. Continue to CODE-QR with partial results.

        9. After all waves complete (or a wave stops on failure):
           Record execution results:
           - files_applied: list of successfully applied files
           - files_failed: list of files that failed (with errors)
           - waves_completed: count
           - waves_total: count

        PART C — Post-execution state

        10. Run any applicable deterministic checks in the worktree:
            - Detect project type from file extensions and config files
            - TypeScript: `npx tsc --noEmit` (if tsconfig.json exists)
            - Python: `python3 -m py_compile <changed .py files>`
            - Rust: `cargo check` (if Cargo.toml exists)
            - General: check if a lint command is configured (package.json scripts, Makefile)
            - Record check results (pass/fail + output).
            - If no applicable checks found, note "no deterministic checks available."

        11. Commit all applied changes:
            `git -C <worktree_path> add -A && git -C <worktree_path> commit -m "ari-execute: code changes applied"`""")

    invoke = (f"<invoke_after>\n  "
              f"{_invoke(4, task_id, f'--qr-iteration {qr_iteration}')}"
              f"\n</invoke_after>")

    return format_step(3, 7, "Code Execution", "CODE-EXECUTE", actions,
                       invoke, "ari-execute")


# ─── Step 4: CODE-QR ────────────────────────────────────────────────────────


def step_4_code_qr(task_id: str, qr_iteration: int) -> str:
    """CODE-QR — Deterministic check results + adaptive QR review + route."""
    sev = blocking_severities(qr_iteration)
    sev_str = ", ".join(sorted(sev))
    force = qr_iteration >= 5

    actions = textwrap.dedent(f"""\
        Task ID: {task_id}
        QR Iteration: {qr_iteration}/5
        {deescalation_note(qr_iteration)}

        PART A — Gather verification context

        1. Collect from the CODE-EXECUTE step above:
           - List of files applied (with success/failure status)
           - Deterministic check results (build/lint output, if any)
           - Any files that failed to apply

        2. Read the relevant file specs from implementation-plan.md
           (the planned changes, for comparison against what was applied).

        3. Count the total file specs that were executed in this iteration.

        PART B — Adaptive QR review

        Choose review mode based on the count of executed file specs:

        ── IF 3 OR FEWER FILE SPECS ──

        Dispatch a SINGLE code QR reviewer subagent:

        - subagent_type: "general-purpose"
        - Read the agent definition from: {AGENT_DIR}/qr-code-reviewer.md
        - In the prompt, include:
          a) The agent definition instructions
          b) ALL executed file specs from the plan (expected changes)
          c) The actual files in the worktree (tell reviewer to Read them)
          d) The worktree path
          e) Deterministic check results (if any)
          f) Deescalation rules:
             {deescalation_rules(qr_iteration)}
             Blocking severities: {sev_str}

        ── IF MORE THAN 3 FILE SPECS ──

        DECOMPOSE then VERIFY:

        Step B1 — Generate verification items:
        For each executed file spec, create verification items:
        - Did the planned diff apply correctly? (compare plan vs actual)
        - Did the change break adjacent code? (read surrounding context)
        - Does the behavioral intent hold? (compare intent vs result)
        - Are there compilation/parse errors? (from deterministic checks)
        Group items by file or decision reference (~3-5 items per batch).

        Step B2 — Dispatch PARALLEL reviewer subagents:
        For each batch of verification items:
        - subagent_type: "general-purpose"
        - Read the agent definition from: {AGENT_DIR}/qr-code-reviewer.md
        - Include the batch's items + relevant file specs + worktree path
        - Include deescalation rules (same as above)
        Launch ALL batch reviewers in a single message.

        Step B3 — Merge findings:
        Combine all blocking findings across batches.
        Combine all informational findings.
        Deduplicate.
        Overall verdict: FAIL if ANY batch has blocking findings, PASS otherwise.

        PART C — Route on verdict

        Parse the reviewer response(s):
        1. Extract verdict: PASS or FAIL
        2. Extract blocking findings (at blocking severities)
        3. Extract informational findings
        4. Note any execution failures (files that failed to apply)

        If there are files that FAILED TO APPLY, treat as automatic FAIL
        regardless of reviewer verdict.

        Record: verdict, all findings, review mode (single/adaptive),
        deterministic check results""")

    if force:
        actions += textwrap.dedent("""

        NOTE: This is iteration 5 (maximum). Regardless of verdict, FORCE PROCEED
        to the docs phase. Log any remaining findings as informational.
        If files failed to apply, log them in the execution-log as unresolved.""")

        invoke_after = textwrap.dedent(f"""\
            <invoke_after>
              {_invoke(5, task_id)}
            </invoke_after>

            Maximum QR iterations reached. Proceeding to docs phase regardless.
            Before invoking:
            1. Update state in `.ari-artifacts/state/requests.json`:
               set status to `code-applied`, set `updated_at`. Write back.
            2. Delete `tasks/{task_id}/code-qr-findings.md` if it exists.""")
    else:
        invoke_pass = _invoke(5, task_id)
        invoke_fail = _invoke(3, task_id,
                              f"--qr-iteration {qr_iteration + 1} --fix-mode")

        invoke_after = textwrap.dedent(f"""\
            <invoke_after>
              <if_pass>{invoke_pass}</if_pass>
              <if_fail>{invoke_fail}</if_fail>
            </invoke_after>

            Choose based on verdict:
            - PASS (no blocking findings, no apply failures) → <if_pass>
              Before invoking:
              1. Update state: set status to `code-applied`, set `updated_at`. Write back.
              2. Delete `tasks/{task_id}/code-qr-findings.md` if it exists.
            - FAIL (has blocking findings or apply failures) → <if_fail>
              Before invoking:
              1. Write ALL findings to `tasks/{task_id}/code-qr-findings.md`
                 (structured: file path, finding, severity, suggested fix).
                 This file is read by the fix-mode CODE-EXECUTE step.""")

    return format_step(4, 7, "Code Quality Review", "CODE-QR", actions,
                       invoke_after, "ari-execute")


# ─── Step 5: DOCS-EXECUTE ───────────────────────────────────────────────────


def step_5_docs_execute(task_id: str, qr_iteration: int,
                        fix_mode: bool) -> str:
    """DOCS-EXECUTE — Dispatch docs executor subagents per wave."""
    iteration_context = ""
    if fix_mode:
        iteration_context = textwrap.dedent(f"""\

        ── QR FIX MODE (iteration {qr_iteration}) ──
        The docs QR reviewer found issues in the previous iteration.
        Read the QR findings from: tasks/<task_id>/docs-qr-findings.md
        Dispatch executor subagents ONLY for the files/docs flagged.
        {deescalation_note(qr_iteration)}
        """)

    actions = textwrap.dedent(f"""\
        Task ID: {task_id}
        Phase: DOCS-EXECUTE (QR iteration {qr_iteration}){iteration_context}

        Apply documentation amendments from the locked implementation plan.

        PART A — Prepare docs execution

        1. Read the documentation amendments section of implementation-plan.md.
           Group amendments by wave number (same waves as code specs).

        2. If in fix mode, read `tasks/<task_id>/docs-qr-findings.md`.
           Identify the specific docs that need rework.
           Only dispatch for those files.

        PART B — Wave-by-wave docs execution

        For each wave (in order):

        3. BATCH documentation amendments within this wave:
           Group by directory or type (~3-5 amendments per batch).
           If the wave has ≤5 amendments, use a single batch.

        4. DISPATCH docs executor subagents — ALL batches in PARALLEL:
           For each batch:
           - subagent_type: "general-purpose"
           - Read the agent definition from: {AGENT_DIR}/docs-executor.md
           - In the prompt, include:
             a) The agent definition instructions
             b) The batch's documentation amendments (from the plan)
             c) The design decisions they reference (for rationale tracing)
             d) The worktree path
             e) If fix mode: the QR findings for these specific files

        5. COLLECT results from all subagents:
           Parse each response for:
           - Files successfully updated (path + confirmation)
           - Files that failed (path + error)

        6. After all waves complete:
           Record docs execution results:
           - docs_applied: list of docs files updated
           - docs_failed: list that failed
           - docs_types: counts by type (inline_comment, module_doc, api_doc,
             readme, claude_md)

        PART C — Commit docs changes

        7. Commit all documentation changes:
           `git -C <worktree_path> add -A && git -C <worktree_path> commit -m "ari-execute: documentation applied"`""")

    invoke = (f"<invoke_after>\n  "
              f"{_invoke(6, task_id, f'--qr-iteration {qr_iteration}')}"
              f"\n</invoke_after>")

    return format_step(5, 7, "Documentation Execution", "DOCS-EXECUTE",
                       actions, invoke, "ari-execute")


# ─── Step 6: DOCS-QR ────────────────────────────────────────────────────────


def step_6_docs_qr(task_id: str, qr_iteration: int) -> str:
    """DOCS-QR — QR review for documentation + route."""
    sev = blocking_severities(qr_iteration)
    sev_str = ", ".join(sorted(sev))
    force = qr_iteration >= 5

    actions = textwrap.dedent(f"""\
        Task ID: {task_id}
        QR Iteration: {qr_iteration}/5
        {deescalation_note(qr_iteration)}

        PART A — Gather docs verification context

        1. Collect from the DOCS-EXECUTE step:
           - List of docs files applied (with success/failure status)
           - Any files that failed

        2. Read the documentation amendments from implementation-plan.md.
        3. Count the total amendments executed in this iteration.

        PART B — Adaptive QR review

        Choose review mode based on amendment count:

        ── IF 3 OR FEWER AMENDMENTS ──

        Dispatch a SINGLE docs QR reviewer subagent:

        - subagent_type: "general-purpose"
        - Read the agent definition from: {AGENT_DIR}/qr-docs-reviewer.md
        - In the prompt, include:
          a) The agent definition instructions
          b) ALL executed documentation amendments from the plan
          c) The worktree path (for reading actual files)
          d) The design decisions (for rationale tracing)
          e) Deescalation rules:
             {deescalation_rules(qr_iteration)}
             Blocking severities: {sev_str}

        ── IF MORE THAN 3 AMENDMENTS ──

        DECOMPOSE then VERIFY (same adaptive pattern as CODE-QR):

        Step B1 — Generate verification items:
        - Temporal contamination scan per file
        - CLAUDE.md tabular format compliance
        - README.md completeness and IK proximity
        - Rationale tracing to design decisions
        - WHY-focused comment verification
        Group items into batches of ~3-5.

        Step B2 — Dispatch PARALLEL reviewer subagents (one per batch).
        Step B3 — Merge findings. FAIL if ANY batch has blocking findings.

        PART C — Route on verdict

        Parse response(s):
        1. Extract verdict: PASS or FAIL
        2. Extract blocking findings
        3. Extract informational findings
        4. Note temporal contamination instances specifically

        Record: verdict, all findings, temporal contamination count""")

    if force:
        actions += textwrap.dedent("""

        NOTE: This is iteration 5 (maximum). Regardless of verdict, FORCE PROCEED
        to finalization. Log remaining findings as informational.""")

        invoke_after = textwrap.dedent(f"""\
            <invoke_after>
              {_invoke(7, task_id)}
            </invoke_after>

            Maximum QR iterations reached. Proceeding to finalization.
            Delete `tasks/{task_id}/docs-qr-findings.md` if it exists.""")
    else:
        invoke_pass = _invoke(7, task_id)
        invoke_fail = _invoke(5, task_id,
                              f"--qr-iteration {qr_iteration + 1} --fix-mode")

        invoke_after = textwrap.dedent(f"""\
            <invoke_after>
              <if_pass>{invoke_pass}</if_pass>
              <if_fail>{invoke_fail}</if_fail>
            </invoke_after>

            Choose based on verdict:
            - PASS → <if_pass>
              Delete `tasks/{task_id}/docs-qr-findings.md` if it exists.
            - FAIL → <if_fail>
              Write ALL findings to `tasks/{task_id}/docs-qr-findings.md`.""")

    return format_step(6, 7, "Documentation Quality Review", "DOCS-QR",
                       actions, invoke_after, "ari-execute")


# ─── Step 7: FINALIZE ───────────────────────────────────────────────────────


def step_7_finalize(task_id: str) -> str:
    """FINALIZE — Write execution-log.md, update state, retro, breadcrumb."""
    actions = textwrap.dedent(f"""\
        Task ID: {task_id}

        PART A — Assemble execution log

        Read the template from `{TEMPLATE_PATH}`.

        Compile the execution log from all phase outputs:
        - Entry mode: normal | resume | re-entry | crash-recovery
        - Reconciliation results (if applicable)
        - Code execution: waves completed, files applied, files failed
        - Code QR: iterations, verdict, mode (single/adaptive), findings addressed
        - Deterministic check results
        - Docs execution: amendments applied, types
        - Docs QR: iterations, verdict, mode, findings addressed
        - Force-proceeds (if any)
        - Plan accuracy: any deviations from the locked plan

        Fill in the template frontmatter:
        - id: {task_id}
        - request_id: <from step 1>
        - created_at: current ISO 8601 timestamp
        - status: executed
        - complexity: <from implementation-plan.md>
        - entry_mode: <from step 1>
        - reconciled: true/false
        - waves_total: <count>
        - waves_completed: <count>
        - code_qr_iterations: <count>
        - docs_qr_iterations: <count>
        - code_qr_mode: single | adaptive
        - docs_qr_mode: single | adaptive
        - force_proceeded_code: true/false
        - force_proceeded_docs: true/false
        - files_applied: <count>
        - files_created: <count>
        - files_failed: <count>

        Write to: `.ari-artifacts/artifacts/<request_id>/tasks/{task_id}/execution-log.md`

        PART B — State update

        Read `.ari-artifacts/state/requests.json`, find {task_id}, update:
        - `status` → `"executed"`
        - `updated_at` → current ISO 8601 timestamp
        Write the updated file back.

        PART C — Tier 1 retro

        Append a YAML entry to `.ari-artifacts/artifacts/<request_id>/tasks/{task_id}/retro-log.yaml`.
        Create the file if it doesn't exist.

        Budget: <500 tokens. Use ONLY session context — no additional file reads.

        ```yaml
        - id: <generate a UUID>
          timestamp: <ISO 8601>
          skill: ari-execute
          loop: loop2
          task_id: {task_id}
          session_id: null
          duration_seconds: <estimate from session start>
          status: <success|failure|partial>
          complexity: <from plan>
          entry_mode: <normal|resume|reentry|crash-recovery>
          reconciled: <true|false>
          waves_completed: <N>/<total>
          qr_iterations:
            code: <count>
            docs: <count>
          force_proceeded:
            code: <true/false>
            docs: <true/false>
          files_applied: <count>
          files_failed: <count>
          plan_accuracy: "<any deviations noted>"
          outcome_summary: "<max 2 sentences>"
          surprise: "<max 2 sentences>"
          decisions_under_uncertainty:
            - "<judgment call>"
          self_critique: "<max 2 sentences>"
          tags:
            - execute
            - <complexity>
        ```

        PART D — Breadcrumb

        Report:
          Executed {task_id} — code and documentation applied.
          Artifact: .ari-artifacts/artifacts/<request_id>/tasks/{task_id}/execution-log.md

          Execution summary:
          - Entry mode: <mode>
          - Reconciled: <yes/no>
          - Code: <N> waves, <M> files applied, <P> QR iterations
          - Docs: <M> amendments applied, <P> QR iterations
          - Files failed: <count or "none">
          - Plan accuracy: <notes or "exact match">

          Next: /ari-review {task_id}""")

    invoke_after = textwrap.dedent("""\
        WORKFLOW COMPLETE — Execution finished.
        Code and documentation applied. Next skill: ari-review.""")

    return format_step(7, 7, "Artifact Assembly + State Update", "FINALIZE",
                       actions, invoke_after, "ari-execute")


# ─── Main ────────────────────────────────────────────────────────────────────


def main():
    parser = argparse.ArgumentParser(
        description="ari-execute — 7-step plan execution workflow")
    parser.add_argument("--step", type=int, required=True,
                        choices=range(1, 8),
                        help="Step number (1-7)")
    parser.add_argument("--task-id", required=True,
                        help="Task ID (REQ-YYYYMMDD-NNN-slug or sub-item ID)")
    parser.add_argument("--qr-iteration", type=int, default=1,
                        help="QR iteration (default: 1, max: 5)")
    parser.add_argument("--fix-mode", action="store_true",
                        help="Fix mode: re-execute only QR-flagged files")
    args = parser.parse_args()

    task_id = args.task_id
    qr_iter = args.qr_iteration

    if args.step == 1:
        print(step_1_load(task_id))
    elif args.step == 2:
        print(step_2_reconcile(task_id))
    elif args.step == 3:
        print(step_3_code_execute(task_id, qr_iter, args.fix_mode))
    elif args.step == 4:
        print(step_4_code_qr(task_id, qr_iter))
    elif args.step == 5:
        print(step_5_docs_execute(task_id, qr_iter, args.fix_mode))
    elif args.step == 6:
        print(step_6_docs_qr(task_id, qr_iter))
    elif args.step == 7:
        print(step_7_finalize(task_id))


if __name__ == "__main__":
    main()
