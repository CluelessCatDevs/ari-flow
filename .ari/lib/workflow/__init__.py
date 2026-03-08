"""Shared workflow infrastructure for ari flow skills.

Provides reusable step assembly, QR state tracking, and deescalation
logic used by all workflow-type skills (ari-decompose, ari-setup, ari-plan, etc.).

Import pattern (from any .ari/skills/<name>/scripts/<script>.py):

    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "lib"))

    from workflow.step import format_step, build_invoke
    from workflow.types import QRState, deescalation_note
"""
