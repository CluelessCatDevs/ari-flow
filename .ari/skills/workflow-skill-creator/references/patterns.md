# Workflow Patterns

## Pattern 1: Linear sequence

Steps execute in order. Each step's `<invoke_after>` points to step N+1.

```python
STEPS = {
    1: {"title": "Gate",     "actions": [...]},
    2: {"title": "Analyze",  "actions": [...]},
    3: {"title": "Synthesize","actions": [...]},
    4: {"title": "Output",   "actions": [...]},
}

# In format_step:
next_cmd = f"python3 -m {MODULE} --step {step + 1}"
```

## Pattern 2: Mode branching

A step produces different `<invoke_after>` commands based on a `--mode` argument.

```python
def format_step_5(args):
    actions = list(STEPS[5]["actions"])
    actions.append("")
    actions.append("<mode_branch>")
    actions.append("  <if_full>Proceed to Step 6 (detailed analysis)</if_full>")
    actions.append("  <if_quick>Skip to Step 10 (synthesis)</if_quick>")
    actions.append("</mode_branch>")

    if args.mode == "full":
        next_cmd = f"python3 -m {MODULE} --step 6 --mode full"
    else:
        next_cmd = f"python3 -m {MODULE} --step 10 --mode quick"

    return format_output(5, actions, next_cmd)
```

Usage: `python3 -m module --step 5 --mode quick`

## Pattern 3: Confidence-driven iteration

A step re-invokes itself with an incremented `--iteration` until confidence is reached or max iterations hit.

```python
MAX_ITERATIONS = 5

def format_step_3(args):
    iteration = getattr(args, "iteration", 1)
    confidence = getattr(args, "confidence", "exploring")

    actions = list(STEPS[3]["actions"])
    actions.append("")
    actions.append(f"Iteration {iteration}/{MAX_ITERATIONS}.")
    actions.append("After executing, assess your confidence:")
    actions.append("  exploring | low | medium | high | certain")
    actions.append("Pass your confidence level to the next invocation.")

    if confidence == "certain" or iteration >= MAX_ITERATIONS:
        next_cmd = f"python3 -m {MODULE} --step 4"
    else:
        next_cmd = (
            f"python3 -m {MODULE} --step 3"
            f" --iteration {iteration + 1}"
            f" --confidence <your_confidence>"
        )

    return format_output(3, actions, next_cmd)
```

The `<your_confidence>` placeholder is filled by the AI based on its own assessment.

## Pattern 4: State-based routing (QR gates)

A dispatcher step inspects file-system state and routes to different sub-workflows.

```python
import os

def format_step_1(args):
    """Router: dispatch to execute or fix based on QR state."""
    state_dir = args.state_dir
    qr_failures = os.path.exists(os.path.join(state_dir, "qr-failures.json"))

    if qr_failures:
        next_cmd = f"python3 -m {MODULE}_fix --step 1 --state-dir {state_dir}"
        return format_output(1, [
            "QR failures detected. Routing to fix workflow.",
        ], next_cmd)
    else:
        next_cmd = f"python3 -m {MODULE}_execute --step 1 --state-dir {state_dir}"
        return format_output(1, [
            "No QR failures. Routing to execute workflow.",
        ], next_cmd)
```

## Pattern 5: Branching invoke_after (pass/fail)

When a step's outcome determines the next path, use branching XML:

```python
def format_branching_invoke(pass_cmd, fail_cmd):
    return (
        "<invoke_after>\n"
        f"  <if_pass><invoke cmd=\"{pass_cmd}\" /></if_pass>\n"
        f"  <if_fail><invoke cmd=\"{fail_cmd}\" /></if_fail>\n"
        "</invoke_after>"
    )
```

The AI evaluates its own output against the step's criteria, then follows the matching branch.

## Writing effective step actions

Actions are the visible instructions the AI reads. Write them as structured frameworks:

```python
STEPS[2] = {
    "title": "Analyze",
    "actions": [
        "Analyze the input against these dimensions:",
        "",
        "A. COMPLETENESS: Are all required elements present?",
        "   - List what's present",
        "   - List what's missing",
        "",
        "B. CONSISTENCY: Do elements contradict each other?",
        "   - Flag any contradictions",
        "",
        "C. FEASIBILITY: Can this be implemented as described?",
        "   - Technical constraints",
        "   - Resource constraints",
        "",
        "Produce a structured assessment with verdict: PASS | FAIL | PARTIAL.",
    ],
}
```

**Guidelines:**
- Use PART/section labels (A, B, C) for multi-part analysis
- State explicit output format expectations (verdict, structured report)
- Include criteria, not just instructions ("check completeness" → "are all required elements present?")
- Keep each action list under 30 lines — if longer, split into sub-steps
