from agents.assigner_agent import AssignerAgent
from models.retrieval import RetrievalCandidate, RetrievalMetadata, TaskRetrievalResult


class FakeLLMService:
    def __init__(self):
        self.calls = []

    def generate_sprint_plan(self, prompt, schema):
        self.calls.append((prompt, schema))
        return {"selected_employee_id": "emp-fullstack"}


def candidate(employee_id, name, role, skills, combined_score=0.75, availability="High", experience=5):
    return RetrievalCandidate(
        employee_id=employee_id,
        name=name,
        role=role,
        skills=skills,
        availability=availability,
        experience=experience,
        semantic_score=0.7,
        skill_overlap_score=0.7,
        combined_score=combined_score,
        metadata={"additional_info": " ".join(skills)},
    )


FRONTEND = candidate(
    "emp-frontend",
    "Frontend Person",
    "Frontend Engineer",
    ["React", "Next.js", "TypeScript", "JavaScript"],
)
BACKEND = candidate(
    "emp-backend",
    "Backend Person",
    "Backend Engineer",
    ["Python", "FastAPI", "REST APIs", "PostgreSQL"],
)
FULLSTACK = candidate(
    "emp-fullstack",
    "Fullstack Person",
    "Senior Full Stack Engineer",
    ["React", "FastAPI", "PostgreSQL", "TypeScript", "Testing"],
)
QA = candidate(
    "emp-qa",
    "QA Person",
    "QA Automation Engineer",
    ["Playwright", "Selenium", "API Testing", "Test Automation"],
)
DEVOPS = candidate(
    "emp-devops",
    "DevOps Person",
    "DevOps Engineer",
    ["Docker", "Terraform", "GitHub Actions", "Monitoring"],
)
CLOUD = candidate(
    "emp-cloud",
    "Cloud Person",
    "Cloud Engineer",
    ["Azure", "Terraform", "Monitoring"],
)


def retrieval(task_id, query, candidates):
    return TaskRetrievalResult(
        task_id=task_id,
        query_used=query,
        candidates=candidates,
        retrieval_metadata=RetrievalMetadata(
            top_k_requested=len(candidates),
            top_k_returned=len(candidates),
            filters_applied={},
            collection_name="employees",
        ),
    )


def test_clerk_razorpay_assignment_reduces_llm_calls_and_preserves_role_fit():
    llm = FakeLLMService()
    agent = AssignerAgent(llm_service=llm)
    results = [
        retrieval(
            "TASK-002",
            "Implement Client-Side Auth Components Integrate Clerk embedded React components for signup and login flows in Next.js.",
            [BACKEND, FRONTEND, FULLSTACK],
        ),
        retrieval(
            "TASK-003",
            "Backend Token Validation Endpoint Develop FastAPI auth verify endpoint to validate Clerk JWT tokens and middleware.",
            [FRONTEND, BACKEND, FULLSTACK],
        ),
        retrieval(
            "TASK-006",
            "Create Order Backend Endpoint Implement POST payments create-order endpoint with Razorpay API.",
            [FRONTEND, BACKEND, FULLSTACK],
        ),
        retrieval(
            "TASK-007",
            "Webhook Handler Implement payments webhook endpoint with signature verification and idempotency.",
            [DEVOPS, BACKEND, FULLSTACK],
        ),
        retrieval(
            "TASK-008",
            "Client-Side Checkout Flow Implementation Develop frontend UI/UX payment checkout flow with Razorpay script.",
            [BACKEND, FRONTEND, FULLSTACK],
        ),
        retrieval(
            "TASK-010",
            "End-to-End Test Suite Coverage Build Playwright e2e tests for payment happy path and failure path.",
            [BACKEND, QA, FULLSTACK],
        ),
        retrieval(
            "TASK-011",
            "Monitoring and Alerting Setup Implement logging monitoring and alerting for webhook failures.",
            [FRONTEND, DEVOPS, CLOUD],
        ),
    ]

    batch = agent.assign_batch(results)
    assignments = {assignment.task_id: assignment for assignment in batch.assignments}

    assert assignments["TASK-002"].assignee in {"emp-frontend", "emp-fullstack"}
    assert assignments["TASK-002"].assignee != "emp-backend"
    assert assignments["TASK-003"].assignee in {"emp-backend", "emp-fullstack"}
    assert assignments["TASK-006"].assignee in {"emp-backend", "emp-fullstack"}
    assert assignments["TASK-007"].assignee in {"emp-backend", "emp-fullstack"}
    assert assignments["TASK-008"].assignee in {"emp-frontend", "emp-fullstack"}
    assert assignments["TASK-010"].assignee == "emp-qa"
    assert assignments["TASK-011"].assignee in {"emp-devops", "emp-cloud"}
    assert len(llm.calls) <= 3
    assert all("Assigned to" in assignment.reasoning_summary for assignment in batch.assignments)
