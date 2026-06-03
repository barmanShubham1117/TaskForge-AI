from __future__ import annotations


STAGE_PROGRESS: dict[str, tuple[float, float]] = {
    "clarification": (0.05, 0.12),
    "planner": (0.12, 0.30),
    "retrieval": (0.30, 0.45),
    "assignment": (0.45, 0.62),
    "evaluation": (0.62, 0.74),
    "validation": (0.74, 0.84),
    "assembly": (0.84, 0.92),
    "persistence": (0.92, 0.98),
}


def get_stage_progress(stage: str, status: str) -> float:
    if status == "workflow.completed":
        return 1.0
    if stage not in STAGE_PROGRESS:
        raise ValueError(f"Unknown pipeline stage: {stage}")
    if status == "started":
        return STAGE_PROGRESS[stage][0]
    if status == "completed":
        return STAGE_PROGRESS[stage][1]
    raise ValueError(f"Unknown stage status: {status}")
