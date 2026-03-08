#!/usr/bin/env python3
"""ari-setup — 4-step workflow for worktree scaffolding.

Bridges Loop1 (specification) to Loop2 (execution) by creating isolated
git worktrees for each atomic task.

Steps:
  1: VALIDATE   — Git prereqs, state validation, mode detection (single vs batch)
  2: SCAFFOLD   — Create branches + worktrees + artifact dirs
  3: DOCUMENT   — Write setup.md per task
  4: FINALIZE   — Update state, retro, breadcrumb

Usage:
    python3 setup.py --step 1 --request-id REQ-20260218-001-auth-flow
"""

import argparse
import sys
import textwrap
from pathlib import Path

# ─── Shared workflow infrastructure ──────────────────────────────────────────
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "lib"))
from workflow.step import format_step, build_invoke  # noqa: E402

SCRIPT_PATH = ".ari/skills/ari-setup/scripts/setup.py"
DAG_SCRIPT = ".ari/skills/ari-decompose/scripts/dag.py"


def _invoke(step: int, request_id: str, extra_args: str = "") -> str:
    """Build an <invoke> command for a setup step."""
    return build_invoke(SCRIPT_PATH, step, "request-id", request_id, extra_args)


# ─── Step functions ──────────────────────────────────────────────────────────


def step_1_validate(request_id: str) -> str:
    """VALIDATE — Git prereqs, state validation, mode detection."""
    actions = textwrap.dedent(f"""\
        Request ID: {request_id}

        PART A — Git prerequisites

        Run these commands and capture output:

        1. `git rev-parse --is-inside-work-tree`
           If NOT a git repo → STOP: "Not a git repository. ari-setup requires git."

        2. `git status --porcelain`
           If output is non-empty → STOP: "Working tree is dirty. Commit or stash changes before scaffolding."

        3. Capture base_branch: `git rev-parse --abbrev-ref HEAD`
        4. Capture base_commit: `git rev-parse HEAD`

        Record both values — they'll be needed in later steps.

        PART B — Pipeline state validation

        5. Read `.ari-artifacts/state/requests.json`.
           If `.ari-artifacts/` doesn't exist → STOP: "No pipeline state found. Run `/ari-new` first."

        6. Find the entry matching `{request_id}`.
           If not found → STOP: "Request `{request_id}` not found in pipeline state."

        7. Check the status field:
           - `decomposed:atomic` → mode = `single` (the request_id IS the task_id)
           - `decomposed:compound` → mode = `batch` (compound parent with atomic sub-items)
           - `new` → STOP: "Request not yet through Loop1. Run `/ari-define {request_id}` first."
           - `defined` → STOP: "Request not yet refined. Run `/ari-refine {request_id}` first."
           - `refined` → STOP: "Request not yet extended. Run `/ari-extend {request_id}` first."
           - `extended` → STOP: "Request not yet challenged. Run `/ari-challenge {request_id}` first."
           - `challenged:pass` → STOP: "Request not yet decomposed. Run `/ari-decompose {request_id}` first."
           - `challenged:revise` → STOP: "Request needs revision. Run `/ari-refine {request_id}` first."
           - `setup` → STOP: "Already set up. Run `/ari-plan {request_id}` to continue."
           - Any other → STOP: "Unexpected status. Cannot set up."

        PART C — Batch mode preparation (only if mode = batch)

        8. If mode = `batch`:
           a. Read `.ari-artifacts/artifacts/{request_id}/plan.md` — parse the DAG table for sub-item IDs, dependencies, and waves.
           b. Collect ALL entries from `requests.json` that have:
              - `parent_id` matching `{request_id}` (direct children), OR
              - `parent_id` matching any descendant (for recursive decomposition — traverse the tree to find all leaf-level items)
              - Status = `decomposed:atomic`
           c. If zero atomic sub-items found → STOP: "No atomic sub-items ready for setup. Sub-items may need to complete Loop1 first."
           d. Run: `python3 {DAG_SCRIPT} --artifact-dir .ari-artifacts/artifacts/{request_id}`
              Parse the JSON output for wave ordering.
              If DAG is invalid → STOP with the error message.

        9. Determine repo name for branch naming:
           Use `basename $(git rev-parse --show-toplevel)` or extract from the git remote URL.

        PART D — Summary

        Record for subsequent steps:
        - mode: single | batch
        - base_branch: (from step 3)
        - base_commit: (from step 4)
        - task_list: [{request_id}] for single, or [sub_item_ids...] for batch
        - wave_map: {{task_id: wave_number}} (wave 1 for single, from DAG for batch)
        - dependency_map: {{task_id: [dep_ids...]}} (empty for single, from DAG for batch)""")

    invoke_single = _invoke(2, request_id, "--mode single")
    invoke_batch = _invoke(2, request_id, "--mode batch")

    invoke_after = textwrap.dedent(f"""\
        <invoke_after>
          <if_single>{invoke_single}</if_single>
          <if_batch>{invoke_batch}</if_batch>
        </invoke_after>

        Choose <if_single> if mode is `single` (status was decomposed:atomic).
        Choose <if_batch> if mode is `batch` (status was decomposed:compound).""")

    return format_step(1, 4, "Git Prereqs + State Validation", "VALIDATE",
                       actions, invoke_after, "ari-setup", show_mandate=True)


def step_2_scaffold(request_id: str, mode: str) -> str:
    """SCAFFOLD — Create branches + worktrees + artifact dirs."""
    actions = textwrap.dedent(f"""\
        Request ID: {request_id}
        Mode: {mode}

        For each task (1 in single mode, N in batch mode — process in wave order):

        PART A — Gitignore safety check (once, before first worktree)

        1. Run: `git check-ignore -q .worktrees`
           If exit code is non-zero (NOT ignored):
           a. Add `.worktrees/` to `.gitignore` (append a line)
           b. Run: `git add .gitignore && git commit -m "chore: add .worktrees/ to .gitignore"`
           c. Re-verify: `git check-ignore -q .worktrees`

        PART B — Create worktrees (for EACH task)

        2. Create the `.worktrees/` directory if it doesn't exist: `mkdir -p .worktrees`

        3. For each task_id in the task list (wave order):

           a. Check if worktree already exists: `git worktree list --porcelain | grep "worktree.*{request_id}"`
              and check if `.worktrees/<task_id>/` directory exists.
              If both the worktree and directory exist → log "Worktree for <task_id> already exists, skipping." and continue to next task.

           b. Check if branch already exists: `git branch --list "ari/{request_id}/<task_id>"`
              If branch exists but worktree doesn't → the branch was created by a prior interrupted run.
              Delete the stale branch: `git branch -D ari/{request_id}/<task_id>`

           c. Create branch + worktree:
              `git worktree add -b "ari/{request_id}/<task_id>" ".worktrees/<task_id>/" HEAD`

           d. Create artifact directory:
              `mkdir -p ".ari-artifacts/artifacts/{request_id}/tasks/<task_id>/"`

        PART C — Copy environment files (for EACH task)

        4. For each task_id, copy `.env*` files (except `.env.example`) from repo root into the worktree:
           - Find files matching `.env*` in repo root (e.g., `.env`, `.env.local`, `.env.development`)
           - Exclude `.env.example`
           - Copy each to `.worktrees/<task_id>/`
           - These are not tracked by git but needed for local development

        PART D — Project setup detection (for EACH task)

        5. For each task_id, detect project type and run setup if applicable:
           - If `package.json` exists in worktree → detect package manager:
             - If `pnpm-lock.yaml` exists → `cd .worktrees/<task_id> && pnpm install`
             - If `yarn.lock` exists → `cd .worktrees/<task_id> && yarn install`
             - Otherwise → `cd .worktrees/<task_id> && npm install`
           - If `requirements.txt` exists → `cd .worktrees/<task_id> && pip install -r requirements.txt`
           - If `pyproject.toml` exists → `cd .worktrees/<task_id> && pip install -e .` (or `poetry install` if poetry.lock exists)
           - If `Cargo.toml` exists → `cd .worktrees/<task_id> && cargo build`
           - If `go.mod` exists → `cd .worktrees/<task_id> && go mod download`
           - If none detected → skip (no setup needed)

        PART E — Summary

        After all tasks are processed, record:
        - Total worktrees created (new)
        - Total worktrees skipped (already existed)
        - Any setup commands run
        - Any errors encountered (but do NOT fail the entire workflow for non-critical setup errors like npm install failures)""")

    invoke = f"<invoke_after>\n  {_invoke(3, request_id, f'--mode {mode}')}\n</invoke_after>"
    return format_step(2, 4, "Worktree Scaffolding", "SCAFFOLD", actions,
                       invoke, "ari-setup")


def step_3_document(request_id: str, mode: str) -> str:
    """DOCUMENT — Write setup.md per task."""
    actions = textwrap.dedent(f"""\
        Request ID: {request_id}
        Mode: {mode}

        For each task, write `.ari-artifacts/artifacts/{request_id}/tasks/<task_id>/setup.md`.

        Read the template from `.ari/templates/setup.md` for the structure.

        PART A — Gather information per task

        For each task_id:
        1. base_branch and base_commit from step 1
        2. wave number from the wave_map (1 for single mode)
        3. Dependencies from the dependency_map (empty for single mode)
        4. Dependency branches: for each dep_id, the branch is `ari/{request_id}/<dep_id>`
        5. Task summary and scope:
           - Single mode: read from `.ari-artifacts/artifacts/{request_id}/extended.md` (or `plan.md`)
           - Batch mode: read from the sub-item's `request.md` at `.ari-artifacts/artifacts/{request_id}/<task_id>/request.md`
        6. Acceptance criteria: extract from the same source as scope

        PART B — Classify dependency shape per task

        For each task with dependencies, determine the rebase strategy by
        looking up each dependency's wave in the wave_map:

        - **none**: No dependencies → no rebase needed (Wave 1 tasks)
        - **linear**: Single dependency, OR multiple dependencies all at
          different waves → rebase onto the highest-wave dependency
          (it transitively includes lower-wave changes)
        - **fan-in**: Multiple dependencies share the same wave (sibling
          branches that diverged from the same base) → requires an
          integration branch to merge sibling deps before rebasing

        Record the `rebase_strategy` (none | linear | fan-in) for each task.

        PART C — Write setup.md for each task

        Fill in the template:

        **Frontmatter:**
        ```yaml
        ---
        id: <task_id>
        request_id: {request_id}
        created_at: <current ISO 8601 timestamp>
        status: setup
        wave: <wave_number>
        base_branch: <base_branch>
        base_commit: <base_commit>
        branch: ari/{request_id}/<task_id>
        worktree_path: .worktrees/<task_id>/
        depends_on: [<dependency_task_ids>]
        dependency_branches: [ari/{request_id}/<dep_id>, ...]
        rebase_strategy: <none|linear|fan-in>
        ---
        ```

        **Task Summary:** Brief description of what this task covers.

        **Worktree:** Path, branch, base info.

        **Dependencies:**
        - If no dependencies: "No dependencies — Wave 1. Can begin immediately."
        - If has dependencies, include a table:

          | Dependency | Branch | Wave |
          |------------|--------|------|
          | <dep_id>   | ari/{request_id}/<dep_id> | <wave> |

        **Rebase Protocol** — choose the section matching the task's rebase_strategy:

        === If rebase_strategy = none ===

        Write: "No dependencies. No rebase required."

        === If rebase_strategy = linear ===

        Write:
        ```
        ### CRITICAL: Rebase Before Planning

        **Strategy: linear** — Rebase onto the highest-wave dependency.
        It transitively includes all lower-wave changes.

        ari-plan MUST begin by rebasing this branch onto the dependency branch.
        This worktree was created from the base branch before dependency work
        was completed.

        Target branch: ari/{request_id}/<highest_wave_dep_id>

        1. Ensure dependency task has completed (status: reviewed:pass or later)
        2. Check for conflicts (dry-run):
           git -C .worktrees/<task_id> merge-tree \\
             $(git merge-base HEAD ari/{request_id}/<dep_id>) \\
             HEAD ari/{request_id}/<dep_id>
        3. Rebase:
           cd .worktrees/<task_id>
           git rebase ari/{request_id}/<highest_wave_dep_id>
        4. If conflicts arise, resolve before proceeding
        ```

        === If rebase_strategy = fan-in ===

        Write:
        ```
        ### CRITICAL: Integration Rebase Before Planning

        **Strategy: fan-in** — Multiple dependencies at the same wave produced
        independent branches. A direct rebase onto one would miss the other(s).

        ari-plan MUST create an integration branch, merge all dependency
        branches into it, then rebase this task's branch onto the result.

        Dependencies at same wave: <list dep_ids and their shared wave>

        1. Ensure ALL dependency tasks have completed (status: reviewed:pass or later)
        2. Create integration branch from this task's base:
           git branch ari/{request_id}/integrate-<task_id> <base_commit>
        3. Merge each dependency branch into the integration branch:
           git checkout ari/{request_id}/integrate-<task_id>
           git merge ari/{request_id}/<dep_id_1> --no-edit
           git merge ari/{request_id}/<dep_id_2> --no-edit
           (repeat for each dependency, ordered by wave — lowest wave first)
        4. If any merge conflicts arise during integration, resolve them.
           These are conflicts BETWEEN dependency branches, not with this
           task's work (which hasn't started yet).
        5. Rebase this task's branch onto the integration branch:
           cd .worktrees/<task_id>
           git rebase ari/{request_id}/integrate-<task_id>
        6. If rebase conflicts arise, resolve before proceeding
        7. After successful rebase, delete the integration branch:
           git branch -d ari/{request_id}/integrate-<task_id>
        ```

        If a task has BOTH fan-in deps (same wave) AND a higher-wave dep,
        the higher-wave dep transitively includes the fan-in deps' changes
        only if it also depended on them. Check the DAG: if the higher-wave
        dep itself depended on those same-wave tasks, use strategy `linear`
        (rebase onto the higher-wave dep). Otherwise, include the higher-wave
        dep in the integration branch merge sequence.

        **Scope:** Extracted from plan.md or sub-item request.md.

        **Acceptance Criteria:** Extracted from the same source.""")

    invoke = f"<invoke_after>\n  {_invoke(4, request_id, f'--mode {mode}')}\n</invoke_after>"
    return format_step(3, 4, "Task Documentation", "DOCUMENT", actions,
                       invoke, "ari-setup")


def step_4_finalize(request_id: str, mode: str) -> str:
    """FINALIZE — Update state, retro, breadcrumb."""
    actions = textwrap.dedent(f"""\
        Request ID: {request_id}
        Mode: {mode}

        PART A — State update

        Read `.ari-artifacts/state/requests.json`.

        For each task that was set up:
        1. Find the entry matching the task_id
        2. Update:
           - `status` → `"setup"`
           - `updated_at` → current ISO 8601 timestamp
           - `worktree_path` → `.worktrees/<task_id>/`
           - `branch` → `ari/{request_id}/<task_id>`

        Note: The parent compound request (if mode = batch) stays at `decomposed:compound`.
        Only leaf atomic tasks transition to `setup`.

        Write the updated file back.

        PART B — Tier 1 retro

        Append a YAML entry to `.ari-artifacts/artifacts/{request_id}/retro-log.yaml`.
        Create the file if it doesn't exist (start with an empty YAML list).

        Budget: <500 tokens. Use ONLY session context — no additional file reads.

        ```yaml
        - id: <generate a UUID>
          timestamp: <ISO 8601>
          skill: ari-setup
          loop: loop2
          task_id: null
          session_id: null
          duration_seconds: <estimate from session start>
          status: success
          mode: {mode}
          tasks_setup: <count of tasks set up>
          worktrees_created: <count of new worktrees>
          worktrees_skipped: <count of existing worktrees skipped>
          outcome_summary: "<max 2 sentences — what happened>"
          surprise: "<max 2 sentences — what deviated from expectation>"
          decisions_under_uncertainty:
            - "<judgment call>"
          self_critique: "<max 2 sentences>"
          tags:
            - setup
            - {mode}
        ```

        PART C — Breadcrumb""")

    if mode == "single":
        actions += textwrap.dedent(f"""

        Report:
          Set up {request_id} — worktree ready for planning.
          Worktree: .worktrees/{request_id}/
          Branch: ari/{request_id}/{request_id}

          Next: /ari-plan {request_id}""")
    else:
        actions += textwrap.dedent(f"""

        Report a summary table grouped by wave:

          Set up N tasks for {request_id}.

          | Wave | Task ID | Branch | Worktree |
          |------|---------|--------|----------|
          | 1    | <id>    | ari/...| .worktrees/<id>/ |
          | 2    | <id>    | ari/...| .worktrees/<id>/ |

          Note: Wave 2+ tasks require rebase onto dependency branches
          before planning. The rebase protocol is documented in each
          task's setup.md.

          Next: /ari-plan <first_wave1_task_id>""")

    invoke_after = textwrap.dedent("""\
        WORKFLOW COMPLETE — Setup finished.
        Tasks are ready for Loop2 execution via ari-plan.""")

    return format_step(4, 4, "State Update + Breadcrumb", "FINALIZE",
                       actions, invoke_after, "ari-setup")


# ─── Main ────────────────────────────────────────────────────────────────────


def main():
    parser = argparse.ArgumentParser(description="ari-setup — 4-step workflow")
    parser.add_argument("--step", type=int, required=True, choices=range(1, 5),
                        help="Step number (1-4)")
    parser.add_argument("--request-id", required=True,
                        help="Request ID (REQ-YYYYMMDD-NNN-slug)")
    parser.add_argument("--mode", choices=["single", "batch"],
                        help="Setup mode (step 2+ only)")
    args = parser.parse_args()

    request_id = args.request_id
    mode = args.mode or "single"

    if args.step == 1:
        print(step_1_validate(request_id))
    elif args.step == 2:
        if not args.mode:
            print("ERROR: --mode is required for step 2", file=sys.stderr)
            sys.exit(1)
        print(step_2_scaffold(request_id, args.mode))
    elif args.step == 3:
        if not args.mode:
            print("ERROR: --mode is required for step 3", file=sys.stderr)
            sys.exit(1)
        print(step_3_document(request_id, args.mode))
    elif args.step == 4:
        if not args.mode:
            print("ERROR: --mode is required for step 4", file=sys.stderr)
            sys.exit(1)
        print(step_4_finalize(request_id, args.mode))


if __name__ == "__main__":
    main()
