from models.sprint_model import (
    EpicPlan,
    PlannerOutput,
    SprintPlan,
    TaskPlan,
)


def test_planner_output_serializes_to_contract_shape():
    output = PlannerOutput(
        epics=[
            EpicPlan(
                id="epic-1",
                title="Workspace Foundation",
                description="Create the planning workspace foundation.",
            )
        ],
        tasks=[
            TaskPlan(
                id="task-1",
                epic_id="epic-1",
                title="Create workspace state",
                description="Define the state contract.",
                priority="high",
                dependencies=[],
                story_points=3,
                sprint_id="sprint-1",
            )
        ],
        sprints=[
            SprintPlan(
                id="sprint-1",
                title="Sprint 1",
                goal="Establish planning foundations.",
                start_date="2026-06-01",
                end_date="2026-06-14",
            )
        ],
    )

    assert output.to_dict() == {
        "epics": [
            {
                "id": "epic-1",
                "title": "Workspace Foundation",
                "description": "Create the planning workspace foundation.",
            }
        ],
        "tasks": [
            {
                "id": "task-1",
                "epic_id": "epic-1",
                "title": "Create workspace state",
                "description": "Define the state contract.",
                "priority": "high",
                "dependencies": [],
                "story_points": 3,
                "sprint_id": "sprint-1",
            }
        ],
        "sprints": [
            {
                "id": "sprint-1",
                "title": "Sprint 1",
                "goal": "Establish planning foundations.",
                "start_date": "2026-06-01",
                "end_date": "2026-06-14",
            }
        ],
    }


def test_planner_output_constructs_from_raw_json():
    output = PlannerOutput.from_dict(
        {
            "epics": [{"id": "epic-1", "title": "Epic", "description": "Description"}],
            "tasks": [
                {
                    "id": "task-1",
                    "epic_id": "epic-1",
                    "title": "Task",
                    "description": "Description",
                    "priority": "medium",
                    "dependencies": [],
                    "story_points": 2,
                    "sprint_id": "sprint-1",
                }
            ],
            "sprints": [
                {
                    "id": "sprint-1",
                    "title": "Sprint 1",
                    "goal": "Goal",
                    "start_date": "2026-06-01",
                    "end_date": "2026-06-14",
                }
            ],
        }
    )

    assert output.epics[0].id == "epic-1"
    assert output.tasks[0].story_points == 2
    assert output.sprints[0].goal == "Goal"

