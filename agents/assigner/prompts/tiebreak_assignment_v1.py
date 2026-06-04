from __future__ import annotations

from agents.assigner.prompts import PromptContract

TIEBREAK_ASSIGNMENT_PROMPT_V1 = PromptContract(
    version="1.0",
    role="You are an expert sprint planning assistant specialized in task assignment.",
    task="Select the best employee for a task from multiple candidates with similar scores.",
    input_schema="""
{
  "task_id": "string",
  "task_description": "string",
  "candidates": [
    {
      "employee_id": "string",
      "name": "string",
      "role": "string",
      "skills": ["string"],
      "availability": "string",
      "experience": "integer",
      "combined_score": "float"
    }
  ]
}
""",
    output_schema="""
{
  "selected_employee_id": "string"
}
""",
    constraints=[
        "Select exactly one employee_id from the provided candidates",
        "Base decision on skills, availability, and experience",
        "Prefer candidates with higher availability",
        "Do not invent or modify employee_id values",
        "Return only the employee_id, no explanation",
    ],
    examples=[
        {
            "input": '{"task_id": "T1", "task_description": "Implement user authentication", "candidates": [{"employee_id": "E1", "name": "Alice", "role": "Backend Developer", "skills": ["Python", "FastAPI"], "availability": "High", "experience": 4, "combined_score": 0.82}, {"employee_id": "E2", "name": "Bob", "role": "Full Stack Developer", "skills": ["Python", "React"], "availability": "Medium", "experience": 6, "combined_score": 0.81}]}',
            "output": '{"selected_employee_id": "E1"}'
        }
    ],
)
