#!/usr/bin/env python3
"""ari-decompose — 6-step workflow for request decomposition.

Evaluates a challenged-and-passed specification to decide whether it is
atomic (single implementable unit → graduates to Loop2) or compound
(needs breakdown into sub-items → each re-enters Loop1).

Steps:
  1: LOAD       — Input validation, read artifacts, gather context
  2: DELIBERATE — Multi-agent assessment (3 subagents: PM, UX, Dev)
  3: DECIDE     — Vote evaluation + routing (atomic → step 6, compound → step 4)
  4: DECOMPOSE  — Sub-item creation with IDs and dependencies (compound path)
  5: VALIDATE   — DAG validation + escalation check (compound path)
  6: FINALIZE   — Write plan.md, update state, retro, breadcrumb (both paths)

Usage:
    python3 decompose.py --step 1 --request-id REQ-20260218-001-auth-flow
"""

import argparse
import sys
import textwrap
from pathlib import Path

# ─── Shared workflow infrastructure ──────────────────────────────────────────
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "lib"))
from workflow.step import format_step, build_invoke  # noqa: E402

SCRIPT_PATH = ".ari/skills/ari-decompose/scripts/decompose.py"
DAG_SCRIPT = ".ari/skills/ari-decompose/scripts/dag.py"


def _invoke(step: int, request_id: str, extra_args: str = "") -> str:
    """Build an <invoke> command for a decompose step."""
    return build_invoke(SCRIPT_PATH, step, "request-id", request_id, extra_args)


# ─── Step actions ────────────────────────────────────────────────────────────


def step_1_load(request_id: str) -> str:
    """LOAD — Input validation + context gathering."""
    actions = textwrap.dedent(f"""\
        Request ID: {request_id}

        PART A — Validate pipeline state

        1. Read `.ari-artifacts/state/requests.json`.
           If `.ari-artifacts/` doesn't exist, STOP: "No pipeline state found. Run `/ari-new` first."
        2. Find the entry matching `{request_id}`.
           If not found, STOP: "Request not found in pipeline state."
        3. Validate status is `challenged:pass`.
           - `new` → STOP: "Run `/ari-define {request_id}` first."
           - `defined` → STOP: "Run `/ari-refine {request_id}` first."
           - `refined` → STOP: "Run `/ari-extend {request_id}` first."
           - `extended` → STOP: "Run `/ari-challenge {request_id}` first."
           - `decomposed:*` → STOP: "Already decomposed."
           - Any other state → STOP: "Unexpected state. Cannot decompose."

        PART B — Read input artifacts

        4. Read `.ari-artifacts/artifacts/{request_id}/extended.md` — the full specification with [EXT] gaps.
           If missing, STOP: "Extended artifact not found."
        5. Read `.ari-artifacts/artifacts/{request_id}/challenge.md` — the challenge verdict and notes.
           If missing, STOP: "Challenge artifact not found."
        6. Read `.ari-artifacts/artifacts/{request_id}/definition.md` — parse `type` and `complexity` from frontmatter.
           If missing, STOP: "Definition artifact not found."

        PART C — Prior learnings (optional)

        7. Check if `.ari-artifacts/knowledge/_index.json` exists.
           If yes: load top 3 matching entries (by tags/type overlap), max 1500 tokens.
           If no: proceed without — knowledge is additive, not required.

        PART D — Context summary

        8. Note for subsequent steps:
           - Type: (from definition.md)
           - Complexity: (from definition.md)
           - Challenge verdict: pass (confirmed from challenge.md)
           - Number of acceptance criteria in extended.md
           - Number of [EXT] extensions found
           - Prior learnings loaded (count or 0)""")

    invoke = f"<invoke_after>\n  {_invoke(2, request_id)}\n</invoke_after>"
    return format_step(1, 6, "Input Validation + Context", "LOAD", actions,
                       invoke, "ari-decompose", show_mandate=True)


def step_2_deliberate(request_id: str) -> str:
    """DELIBERATE — Multi-agent assessment via Swarm B."""
    actions = textwrap.dedent(f"""\
        Request ID: {request_id}

        Dispatch 3 subagents in parallel using the Task tool (ALL in a SINGLE message).
        Each subagent evaluates whether this request is ATOMIC or COMPOUND.

        Pass each subagent the FULL content of extended.md (the complete specification).
        Also pass: type, complexity, challenge verdict, and the number of acceptance criteria.

        ── SUBAGENT 1: PM PERSPECTIVE ──
        subagent_type: "general-purpose"
        Prompt: You are a Product Manager evaluating request {request_id} for decomposition.

        [Paste the full extended.md content here]

        Evaluate:
        - Does this represent a SINGLE coherent user-facing capability, or MULTIPLE distinct capabilities?
        - Can the entire request be described in one user story ("As a user, I want X so that Y")?
        - Would a user perceive this as one feature or several?
        - Is the scope clear enough to estimate as a single deliverable?

        Vote ATOMIC if: single capability, one user story, one deliverable.
        Vote COMPOUND if: multiple capabilities, multiple user stories, or scope too broad for one unit.

        Respond with:
        VOTE: ATOMIC or COMPOUND
        RATIONALE: (2-3 sentences)
        IF COMPOUND — SUGGESTED SPLIT: (bullet list of logical sub-items)

        ── SUBAGENT 2: UX PERSPECTIVE ──
        subagent_type: "general-purpose"
        Prompt: You are a UX Designer evaluating request {request_id} for decomposition.

        [Paste the full extended.md content here]

        Evaluate:
        - Does this involve ONE user interaction paradigm or MULTIPLE (e.g., form + dashboard + notification)?
        - Can a single user journey cover all acceptance criteria?
        - Are there distinct user flows that could be built and tested independently?
        - Would splitting improve the ability to get incremental user feedback?

        Vote ATOMIC if: one interaction paradigm, one user journey, tightly coupled flows.
        Vote COMPOUND if: multiple paradigms, independent flows, or incremental delivery possible.

        Respond with:
        VOTE: ATOMIC or COMPOUND
        RATIONALE: (2-3 sentences)
        IF COMPOUND — SUGGESTED SPLIT: (bullet list of logical sub-items)

        ── SUBAGENT 3: DEV PERSPECTIVE ──
        subagent_type: "general-purpose"
        Prompt: You are a Senior Developer evaluating request {request_id} for decomposition.

        [Paste the full extended.md content here]

        Evaluate:
        - Can this be implemented touching 3 or fewer modules/components?
        - Are there cross-cutting concerns (auth, DB schema, API changes) that suggest independent work streams?
        - Could one developer implement this in a single focused effort, or does it require coordination?
        - Are there natural technical boundaries (frontend/backend, data layer/API layer)?

        Vote ATOMIC if: ≤3 modules, no cross-cutting concerns, single-developer scope.
        Vote COMPOUND if: >3 modules, cross-cutting concerns, or multi-developer coordination needed.

        Respond with:
        VOTE: ATOMIC or COMPOUND
        RATIONALE: (2-3 sentences)
        IF COMPOUND — SUGGESTED SPLIT: (bullet list of logical sub-items)

        ── COLLECTION ──

        After all 3 subagents return, collect their votes and rationales.
        Record each vote, rationale, and suggested split (if any) for step 3.""")

    invoke = f"<invoke_after>\n  {_invoke(3, request_id)}\n</invoke_after>"
    return format_step(2, 6, "Multi-Agent Deliberation", "DELIBERATE", actions,
                       invoke, "ari-decompose")


def step_3_decide(request_id: str) -> str:
    """DECIDE — Vote evaluation + routing."""
    actions = textwrap.dedent(f"""\
        Request ID: {request_id}

        PART A — Tally votes

        Count the votes from step 2:
        - PM vote: ATOMIC or COMPOUND
        - UX vote: ATOMIC or COMPOUND
        - Dev vote: ATOMIC or COMPOUND

        PART B — Apply decision rules

        DECISION RULES (strict):
        1. Unanimous ATOMIC (3/3) → verdict is ATOMIC
        2. Any COMPOUND vote (1/3, 2/3, or 3/3) → verdict is COMPOUND
        3. Any missing or unclear vote → default to COMPOUND (conservative)

        The conservative threshold exists because under-decomposition (discovering
        mid-implementation that a request was too complex) is harder to recover from
        than over-decomposition (merging sub-items back is straightforward).

        PART C — Synthesize rationale

        Write a 2-3 sentence synthesis explaining the verdict. Reference the
        strongest arguments from each perspective. If there was disagreement,
        explain why the COMPOUND votes outweighed the ATOMIC ones.

        OUTPUT: State the verdict clearly:
        "VERDICT: ATOMIC — [rationale]" or "VERDICT: COMPOUND — [rationale]"
        Include each agent's individual vote and rationale for the record.""")

    invoke_atomic = _invoke(6, request_id, "--verdict atomic")
    invoke_compound = _invoke(4, request_id)

    invoke_after = textwrap.dedent(f"""\
        <invoke_after>
          <if_atomic>{invoke_atomic}</if_atomic>
          <if_compound>{invoke_compound}</if_compound>
        </invoke_after>

        Choose <if_atomic> if ALL 3 agents voted ATOMIC.
        Choose <if_compound> if ANY agent voted COMPOUND (or any vote was unclear).""")

    return format_step(3, 6, "Vote Evaluation + Routing", "DECIDE", actions,
                       invoke_after, "ari-decompose")


def step_4_decompose(request_id: str) -> str:
    """DECOMPOSE — Sub-item creation (compound path only)."""
    actions = textwrap.dedent(f"""\
        Request ID: {request_id}

        You are on the COMPOUND path. Break this request into sub-items.

        PART A — Determine granularity

        Read complexity from definition.md frontmatter. Target sub-item counts:
        - Trivial/Small: 2–3 sub-items (rare to reach compound; keep minimal)
        - Medium: 2–5 sub-items
        - Large: 3–10 sub-items
        - Epic: 5–20 sub-items

        PRINCIPLE: Each sub-item will re-enter Loop1 (refine → extend → challenge → decompose).
        So each sub-item must be:
        - Independently specifiable (understandable without sibling context)
        - At most "Medium" complexity (if it would be Large/Epic, it gets decomposed again)
        - Testable and deliverable on its own

        PART B — Generate sub-item IDs

        ID format: REQ-YYYYMMDD-NNN-D<depth>-<parent_NN>-<seq_NN>-<slug>

        Where:
        - YYYYMMDD-NNN: copied from the parent request ID (e.g., 20260218-001)
        - D<depth>: decomposition depth (D1 for first-level, D2 for second, etc.)
          Read `decomposition_depth` from the parent request's plan.md if it exists,
          otherwise this is D1.
        - <parent_NN>: 2-digit position of parent (01 for the original request)
        - <seq_NN>: 2-digit sequence number (01, 02, 03, ...)
        - <slug>: 2-4 word AI-derived slug (lowercase, hyphenated)

        Example: REQ-20260218-001-D1-01-01-user-login
                 REQ-20260218-001-D1-01-02-session-mgmt
                 REQ-20260218-001-D1-01-03-token-refresh

        PART C — Create sub-item artifacts

        For EACH sub-item, create:
          .ari-artifacts/artifacts/{request_id}/<sub_item_id>/request.md

        Each request.md must have this frontmatter and body:

        ---
        id: <sub_item_id>
        parent_id: {request_id}
        created_at: <ISO 8601 timestamp>
        status: new
        source_type: decomposition
        decomposition_depth: <depth>
        depends_on: [<sibling_sub_item_ids_or_empty>]
        name: "<descriptive name>"
        ---

        # <Sub-item title>

        <Scope description — what this sub-item covers, derived from the parent spec>

        ## Acceptance Criteria

        <Specific, testable criteria derived from the parent's acceptance criteria>

        ## Context

        Parent: {request_id}
        Extracted from sections: <which sections of extended.md this covers>

        PART D — Declare dependencies

        DEPENDENCY RULES:
        - Only declare DIRECT dependencies (not transitive)
        - Only reference SIBLING sub-item IDs (same parent)
        - A sub-item with no dependencies can start immediately
        - Prefer minimal dependencies — only when one sub-item's output is
          genuinely required as input for another

        PART E — Human checkpoint (MANDATORY)

        Present the decomposition to the user:

        Decomposition of {request_id} into N sub-items:

        1. <sub_item_id> — <brief description>
           Depends on: none
        2. <sub_item_id> — <brief description>
           Depends on: 1
        3. <sub_item_id> — <brief description>
           Depends on: 1, 2

        Accept: yes / revise / abort

        User responses:
        - "yes" → proceed to step 5
        - "revise" → user provides feedback, adjust decomposition, re-present
        - "abort" → STOP. Do not update state. Report: "Decomposition aborted.
          Request remains at challenged:pass."

        Do NOT proceed to step 5 until the user explicitly accepts.""")

    invoke = f"<invoke_after>\n  {_invoke(5, request_id)}\n</invoke_after>"
    return format_step(4, 6, "Sub-Item Creation", "DECOMPOSE", actions,
                       invoke, "ari-decompose")


def step_5_validate(request_id: str) -> str:
    """VALIDATE — DAG validation + escalation check."""
    actions = textwrap.dedent(f"""\
        Request ID: {request_id}

        PART A — Run DAG builder

        Execute:
          python3 {DAG_SCRIPT} --artifact-dir .ari-artifacts/artifacts/{request_id}

        This scans sub-item directories, reads frontmatter, builds the DAG,
        computes execution waves, and checks for cycles.

        If the output shows "valid": false, there is a cycle in the dependencies.
        Go back and fix the depends_on fields in the affected sub-item request.md
        files, then re-run the DAG builder.

        PART B — Verify decomposition quality

        Using the DAG output, verify:

        1. COVERAGE: Do the sub-items collectively cover ALL acceptance criteria
           from extended.md? List each acceptance criterion and which sub-item
           addresses it. Flag any uncovered criteria.

        2. INDEPENDENCE: Can each sub-item be specified without knowing the
           other sub-items' implementation details? A sub-item should only need
           to know its dependencies' INTERFACES, not their internals.

        3. GRANULARITY: Is each sub-item at most "Medium" complexity?
           Flag any sub-item that seems Large or Epic — it will need further
           decomposition in its own Loop1 pass. This is OK but should be noted.

        4. DEPENDENCIES: Are dependency declarations minimal and correct?
           - No transitive dependencies declared
           - No circular dependencies (DAG builder catches this)
           - Dependencies are genuinely necessary (not just nice-to-have ordering)

        If any issues are found, fix them before proceeding.

        PART C — Escalation threshold check

        Read `.ari-artifacts/state/requests.json` and count ALL entries with
        status `decomposed:atomic` (across all requests, not just this one).
        Add the number of sub-items from this decomposition that appear to be
        at most Medium complexity (likely to become atomic after their own Loop1 pass).

        If this total crosses a 100-task boundary (100, 200, 300, ...),
        flag for escalation: "ESCALATION: ~N atomic tasks total. Human checkpoint required."

        OUTPUT: DAG validation summary with wave ordering and any issues found.""")

    invoke_pass = _invoke(6, request_id, "--verdict compound")
    invoke_escalated = _invoke(6, request_id, "--verdict compound --escalated")

    invoke_after = textwrap.dedent(f"""\
        <invoke_after>
          <if_pass>{invoke_pass}</if_pass>
          <if_escalated>{invoke_escalated}</if_escalated>
        </invoke_after>

        Choose <if_pass> if DAG is valid and no escalation threshold crossed.
        Choose <if_escalated> if the 100-task escalation threshold was crossed.""")

    return format_step(5, 6, "DAG Validation + Escalation", "VALIDATE", actions,
                       invoke_after, "ari-decompose")


def step_6_finalize(request_id: str, verdict: str, escalated: bool) -> str:
    """FINALIZE — Write artifacts, update state, retro, breadcrumb."""

    if verdict == "atomic":
        actions = textwrap.dedent(f"""\
            Request ID: {request_id}
            Verdict: ATOMIC — no further breakdown needed.

            PART A — Write plan.md

            Write `.ari-artifacts/artifacts/{request_id}/plan.md` using the template
            from `.ari/templates/plan.md`.

            Fill in:
            - status: decomposed:atomic
            - verdict: atomic
            - total_sub_items: 0
            - All three agent assessments from step 2 (votes + rationales)
            - The synthesized rationale from step 3
            - No Sub-Items section (or note "No decomposition required")

            PART B — Update requests.json

            Read `.ari-artifacts/state/requests.json`, find {request_id}, update:
            - status → "decomposed:atomic"
            - updated_at → current ISO 8601 timestamp

            PART C — Tier 1 retro

            Append to `.ari-artifacts/artifacts/{request_id}/retro-log.yaml`.
            Create the file if it doesn't exist (start with empty YAML list).

            Budget: <500 tokens. Use ONLY session context — no additional file reads.

            - id: <generate a UUID>
              timestamp: <ISO 8601>
              skill: ari-decompose
              loop: loop1
              task_id: null
              session_id: null
              duration_seconds: <estimate from session start>
              status: success
              decomposition_depth: 0
              parent_item_id: null
              verdict: atomic
              total_sub_items: 0
              outcome_summary: "<max 2 sentences — what happened>"
              surprise: "<max 2 sentences — what deviated from expectation>"
              decisions_under_uncertainty:
                - "<judgment call>"
              self_critique: "<max 2 sentences>"
              tags:
                - decompose
                - atomic

            PART D — Breadcrumb

            Report:
              Decomposed {request_id} → ATOMIC (no further breakdown needed).
              Artifact: .ari-artifacts/artifacts/{request_id}/plan.md

              Next: /ari-setup {request_id}  (graduates to Loop2)""")

        invoke_after = textwrap.dedent("""\
            WORKFLOW COMPLETE — Decomposition finished (ATOMIC path).
            The request graduates to Loop2. Next skill: ari-setup.""")

    else:
        # COMPOUND path (with or without escalation)
        status = "decomposed:compound"
        escalation_note = ""
        if escalated:
            status = "escalated:decompose"
            escalation_note = textwrap.dedent("""

            ESCALATION NOTE: The 100-task checkpoint threshold was crossed.
            After writing artifacts, report:
              "ESCALATION: ~N atomic tasks total across all requests.
               Human review required before sub-items proceed through Loop1.
               Review the decomposition at: .ari-artifacts/artifacts/{request_id}/plan.md"
            """)

        actions = textwrap.dedent(f"""\
            Request ID: {request_id}
            Verdict: COMPOUND — request broken into sub-items.
            Status: {status}{escalation_note}

            PART A — Write plan.md

            Write `.ari-artifacts/artifacts/{request_id}/plan.md` using the template
            from `.ari/templates/plan.md`.

            Fill in:
            - status: {status}
            - verdict: compound
            - total_sub_items: <count of sub-items created in step 4>
            - All three agent assessments from step 2 (votes + rationales)
            - The synthesized rationale from step 3
            - The DAG output from step 5 (sub-items, dependencies, waves)
            - Sub-Item Details: for each sub-item, include ID, name, scope summary,
              acceptance criteria summary, dependencies, and wave assignment

            PART B — Register sub-items in requests.json

            Read `.ari-artifacts/state/requests.json`.

            For EACH sub-item created in step 4, add a new entry to the requests array:
            - id: <sub_item_id>
            - status: "new"
            - created_at: <ISO 8601>
            - updated_at: <ISO 8601>
            - source_type: "decomposition"
            - parent_id: "{request_id}"
            - artifact_path: ".ari-artifacts/artifacts/{request_id}/<sub_item_id>/"

            Update the parent entry:
            - status → "{status}"
            - updated_at → current ISO 8601 timestamp

            Write the updated file back.

            PART C — Tier 1 retro

            Append to `.ari-artifacts/artifacts/{request_id}/retro-log.yaml`.
            Create the file if it doesn't exist.

            Budget: <500 tokens. Use ONLY session context.

            - id: <generate a UUID>
              timestamp: <ISO 8601>
              skill: ari-decompose
              loop: loop1
              task_id: null
              session_id: null
              duration_seconds: <estimate>
              status: success
              decomposition_depth: 0
              parent_item_id: null
              verdict: compound
              total_sub_items: <count>
              escalation_triggered: {"true" if escalated else "false"}
              outcome_summary: "<max 2 sentences>"
              surprise: "<max 2 sentences>"
              decisions_under_uncertainty:
                - "<judgment call>"
              self_critique: "<max 2 sentences>"
              tags:
                - decompose
                - compound{chr(10) + "                - escalation" if escalated else ""}

            PART D — Breadcrumb

            Report:
              Decomposed {request_id} → COMPOUND (<N> sub-items, <W> waves).
              Artifact: .ari-artifacts/artifacts/{request_id}/plan.md

              Sub-items created:
                - <sub_item_id_1> (wave 1) — <brief desc>
                - <sub_item_id_2> (wave 1) — <brief desc>
                - <sub_item_id_3> (wave 2) — <brief desc>

              Next: /ari-refine <first_sub_item_id>  (sub-items re-enter Loop1)""")

        invoke_after = textwrap.dedent(f"""\
            WORKFLOW COMPLETE — Decomposition finished (COMPOUND path).
            Sub-items re-enter Loop1 starting from ari-refine.{
            chr(10) + "HUMAN CHECKPOINT REQUIRED — escalation threshold crossed."
            if escalated else ""}""")

    return format_step(6, 6, "Artifact Generation + State Update", "FINALIZE",
                       actions, invoke_after, "ari-decompose")


# ─── Main ────────────────────────────────────────────────────────────────────


def main():
    parser = argparse.ArgumentParser(description="ari-decompose — 6-step workflow")
    parser.add_argument("--step", type=int, required=True, choices=range(1, 7),
                        help="Step number (1-6)")
    parser.add_argument("--request-id", required=True,
                        help="Request ID (REQ-YYYYMMDD-NNN-slug)")
    parser.add_argument("--verdict", choices=["atomic", "compound"],
                        help="Decomposition verdict (step 6 only)")
    parser.add_argument("--escalated", action="store_true",
                        help="Escalation threshold crossed (step 6 only)")
    args = parser.parse_args()

    request_id = args.request_id

    if args.step == 1:
        print(step_1_load(request_id))
    elif args.step == 2:
        print(step_2_deliberate(request_id))
    elif args.step == 3:
        print(step_3_decide(request_id))
    elif args.step == 4:
        print(step_4_decompose(request_id))
    elif args.step == 5:
        print(step_5_validate(request_id))
    elif args.step == 6:
        if not args.verdict:
            print("ERROR: --verdict is required for step 6", file=sys.stderr)
            sys.exit(1)
        print(step_6_finalize(request_id, args.verdict, args.escalated))


if __name__ == "__main__":
    main()
