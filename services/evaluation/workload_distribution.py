from statistics import pstdev
from typing import Dict

from models.evaluation.results import WorkloadDistributionResult
from utils.logger import get_logger

logger = get_logger(__name__)


class WorkloadDistributionScorer:
    def score(
        self,
        employee_story_points: Dict[str, int],
    ) -> WorkloadDistributionResult:
        points = list(employee_story_points.values())
        mean_points = sum(points) / len(points) if points else 0.0
        std_dev = pstdev(points) if len(points) > 1 else 0.0

        if not points:
            logger.warning("WorkloadDistributionScorer received empty employee map, returning zero std dev")

        return WorkloadDistributionResult(
            score=float(std_dev),
            per_employee_points=dict(employee_story_points),
            mean_points=float(mean_points),
            std_dev=float(std_dev),
        )
