"""Step output assembly for ari workflow scripts.

Provides format_step(), build_invoke(), and escape_xml() — the three
helpers every workflow script needs. Replaces per-script duplicates.

Adapted from solatis/claude-config lib/workflow/prompts/step.py, reshaped
for the ari flow's XML-based step format.
"""

XML_FORMAT_MANDATE = """\
<xml_format_mandate>
CRITICAL: All script outputs use XML format. You MUST:

1. Execute the action in <current_action>
2. When complete, invoke the exact command in <invoke_after>
3. For branching <invoke_after>, choose based on outcome
4. DO NOT modify commands. DO NOT skip steps.
</xml_format_mandate>"""


def escape_xml(s: str) -> str:
    """Escape XML special characters in text content."""
    return (s.replace("&", "&amp;").replace("<", "&lt;")
             .replace(">", "&gt;").replace('"', "&quot;"))


def build_invoke(script_path: str, step: int, id_arg: str, id_value: str,
                 extra_args: str = "") -> str:
    """Build an <invoke> command for a given step.

    Args:
        script_path: Path to the workflow script (e.g., ".ari/skills/ari-plan/scripts/plan.py")
        step: Target step number
        id_arg: CLI argument name for the ID (e.g., "request-id", "task-id")
        id_value: The actual ID value
        extra_args: Additional CLI arguments
    """
    cmd = f"python3 {script_path} --step {step} --{id_arg} {id_value}"
    if extra_args:
        cmd += f" {extra_args}"
    return f'<invoke cmd="{cmd}" />'


def format_step(step: int, total: int, title: str, phase: str,
                actions: str, invoke_after: str, script_name: str,
                show_mandate: bool = False) -> str:
    """Format a complete step output with XML blocks.

    Produces the standard ari step format:
      <step_header> ... </step_header>
      [XML_FORMAT_MANDATE]
      Phase: ...
      <current_action> ... </current_action>
      <invoke_after> ... </invoke_after>

    Args:
        step: Current step number
        total: Total steps in workflow
        title: Step title for the header
        phase: Current phase label
        actions: The action instructions (goes inside <current_action>)
        invoke_after: The invoke_after block (pre-formatted string)
        script_name: Skill name (e.g., "ari-decompose") — used in header
        show_mandate: If True, include XML_FORMAT_MANDATE (usually step 1 only)
    """
    parts = []

    parts.append(
        f'<step_header script="{script_name}" step="{step}" '
        f'total="{total}">{script_name.upper()} — {title}</step_header>'
    )
    parts.append("")

    if show_mandate:
        parts.append(XML_FORMAT_MANDATE)
        parts.append("")

    parts.append(f"Phase: {phase}")
    parts.append("")

    parts.append("<current_action>")
    parts.append(actions)
    parts.append("</current_action>")
    parts.append("")

    parts.append(invoke_after)

    return "\n".join(parts)
