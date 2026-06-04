from agents.clarification.question_selector import (
    QUESTION_TEMPLATES,
    select_questions,
)
from models.workspace.clarification import ClarificationQuestion


def test_question_selector_uses_static_templates_and_caps_at_three_questions():
    questions = select_questions(["timeline", "tech_stack", "priorities", "scope"])

    assert len(questions) == 3
    assert [question.field for question in questions] == [
        "timeline",
        "tech_stack",
        "priorities",
    ]
    assert [question.question for question in questions] == [
        QUESTION_TEMPLATES["timeline"],
        QUESTION_TEMPLATES["tech_stack"],
        QUESTION_TEMPLATES["priorities"],
    ]


def test_question_selector_ignores_unknown_fields():
    questions = select_questions(["unknown", "scope"])

    assert questions == [
        ClarificationQuestion(
            field="scope",
            question=QUESTION_TEMPLATES["scope"],
        )
    ]
