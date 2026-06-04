from models.evaluation.results import SprintBalanceResult
from models.workspace.sprint import SprintPlan
from utils.logger import get_logger

logger = get_logger(__name__)


class SprintBalanceScorer:
    def score(
        self,
        sprint_plan: SprintPlan,
    ) -> SprintBalanceResult:
        if not sprint_plan.sprints:
            logger.warning("SprintBalanceScorer received empty sprint plan, returning perfect balance")
            return SprintBalanceResult(
                score=100.0,
                per_sprint_points={},
                max_points=0,
                min_points=0,
                mean_points=0.0,
            )

        per_sprint_points = {
            sprint.sprint_id: sum(int(task.story_points or 0) for task in sprint.tasks)
            for sprint in sprint_plan.sprints
        }
        points = list(per_sprint_points.values())
        max_points = max(points)
        min_points = min(points)
        mean_points = sum(points) / len(points)

        if max_points == 0:
            score = 100.0
        else:
            imbalance_ratio = (max_points - min_points) / max_points
            score = round((1.0 - imbalance_ratio) * 100)
            score = float(max(0, min(100, score)))

        return SprintBalanceResult(
            score=score,
            per_sprint_points=per_sprint_points,
            max_points=max_points,
            min_points=min_points,
            mean_points=mean_points,
        )
