"""Domain types for ari workflow orchestration.

QRState tracks quality review iterations with progressive deescalation.
Adapted from solatis/claude-config planner/shared/qr/types.py.
"""

from dataclasses import dataclass
from enum import Enum


class LoopState(Enum):
    """QR iteration loop phases."""

    INITIAL = "initial"
    RETRY = "retry"
    COMPLETE = "complete"


class QRStatus(Enum):
    """Quality review result."""

    PASS = "pass"
    FAIL = "fail"

    def __bool__(self) -> bool:
        """PASS is truthy, FAIL is falsy."""
        return self == QRStatus.PASS


@dataclass
class QRState:
    """Quality Review loop state machine.

    Tracks iteration count, loop state, and QR result. Provides
    deescalation-aware properties for routing decisions.

    Usage:
        qr = QRState(max_iterations=5)
        # After QR review returns FAIL:
        qr.transition(QRStatus.FAIL)
        # qr.iteration is now 2, qr.state is RETRY
        if qr.force_proceed:
            # Max iterations reached, proceed anyway
    """

    iteration: int = 1
    max_iterations: int = 5
    state: LoopState = LoopState.INITIAL
    status: QRStatus | None = None

    @property
    def passed(self) -> bool:
        """Check if QR passed."""
        return self.status == QRStatus.PASS

    @property
    def failed(self) -> bool:
        """Check if in retry state (QR failed, needs rework)."""
        return self.state == LoopState.RETRY

    @property
    def force_proceed(self) -> bool:
        """True when max iterations reached — sub-phase should proceed."""
        return self.iteration >= self.max_iterations

    def transition(self, status: QRStatus) -> None:
        """Transition state based on QR result.

        PASS -> COMPLETE (terminal). FAIL -> RETRY (increments iteration).
        """
        self.status = status
        if status == QRStatus.PASS:
            self.state = LoopState.COMPLETE
        else:
            self.state = LoopState.RETRY
            self.iteration += 1


# ─── Deescalation ────────────────────────────────────────────────────────────
#
# Progressive severity deescalation from the ari-flow-release spec:
#   Iterations 1-2: block on ALL severities
#   Iteration 3: drop cosmetic
#   Iteration 4+: critical only


def deescalation_note(iteration: int) -> str:
    """Human-readable severity threshold for the given iteration."""
    if iteration <= 2:
        return ("Severity threshold: ALL "
                "(block on critical, major, minor, cosmetic)")
    elif iteration == 3:
        return ("Severity threshold: MAJOR+ "
                "(drop cosmetic — block on critical, major, minor)")
    else:
        return ("Severity threshold: CRITICAL ONLY "
                "(major, minor, cosmetic become informational)")


def deescalation_rules(iteration: int) -> str:
    """Deescalation rules for QR evaluation instructions."""
    if iteration <= 2:
        return "Blocking severities: critical, major, minor, cosmetic (ALL)"
    elif iteration == 3:
        return ("Blocking severities: critical, major, minor "
                "(cosmetic is informational)")
    else:
        return ("Blocking severities: critical ONLY "
                "(major, minor, cosmetic are informational)")


def blocking_severities(iteration: int) -> set[str]:
    """Return the set of severities that block at the given iteration."""
    if iteration <= 2:
        return {"critical", "major", "minor", "cosmetic"}
    elif iteration == 3:
        return {"critical", "major", "minor"}
    else:
        return {"critical"}
