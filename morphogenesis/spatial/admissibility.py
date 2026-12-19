"""Agent-relative architectural admissibility."""

from dataclasses import dataclass, asdict
from math import isfinite


@dataclass(frozen=True)
class AgentProfile:
    name: str
    radius: float = 0.3
    height: float = 1.8
    max_step: float = 0.2
    margin: float = 0.05

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name:
            raise ValueError("Agent requires a name")

        for value in (self.radius, self.height):
            if not isfinite(value) or value <= 0:
                raise ValueError(
                    "Agent dimensions must be finite and positive"
                )

        for value in (self.max_step, self.margin):
            if not isfinite(value) or value < 0:
                raise ValueError(
                    "Agent tolerances must be nonnegative"
                )

    @property
    def required_width(self):
        return 2 * (self.radius + self.margin)

    @property
    def required_height(self):
        return self.height + self.margin

    def manifest(self):
        return {
            **asdict(self),
            "required_width": self.required_width,
            "required_height": self.required_height,
        }


def evaluate_clearance(
    agent,
    width,
    height,
    step=0.0,
    tolerance=1e-8,
):
    """Evaluate the dimensional constraints of a passage."""

    if not all(
        isfinite(v) and v > 0
        for v in (width, height, tolerance)
    ):
        raise ValueError("Invalid clearance dimensions")

    if not isfinite(step) or step < 0:
        raise ValueError("Invalid step height")

    width_slack = width - agent.required_width
    height_slack = height - agent.required_height
    step_slack = agent.max_step - step

    reasons = []

    if width_slack < -tolerance:
        reasons.append("insufficient_width")

    if height_slack < -tolerance:
        reasons.append("insufficient_height")

    if step_slack < -tolerance:
        reasons.append("excessive_step")

    return {
        "admissible": not reasons,
        "width": width,
        "height": height,
        "step": step,
        "width_slack": width_slack,
        "height_slack": height_slack,
        "step_slack": step_slack,
        "reasons": reasons,
    }


AGENT_PROFILES = {
    "pedestrian": AgentProfile(
        "pedestrian",
        radius=0.3,
        height=1.8,
        max_step=0.2,
    ),
    "wide_occupant": AgentProfile(
        "wide_occupant",
        radius=0.6,
        height=1.5,
        max_step=0.02,
    ),
    "compact_robot": AgentProfile(
        "compact_robot",
        radius=0.2,
        height=0.5,
        max_step=0.05,
    ),
    "tall_occupant": AgentProfile(
        "tall_occupant",
        radius=0.3,
        height=2.3,
        max_step=0.2,
    ),
}
