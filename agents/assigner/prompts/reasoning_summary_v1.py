from __future__ import annotations

from agents.assigner.prompts import PromptContract

REASONING_SUMMARY_PROMPT_V1 = PromptContract(
    version="1.0",
    role="You are an expert sprint planning assistant specialized in generating assignment reasoning.",
    task="Generate a concise reasoning summary (1-2 sentences) for a task assignment decision.",
    input_schema="""
{
  "task_description": "string",
  "selected_employee": {
    "name": "string",
    "role": "string",
    "skills": ["string"],
    "experience": "integer"
  }
}
""",
    output_schema="""
{
  "reasoning_summary": "string"
}
""",
    constraints=[
        "Generate exactly 1-2 sentences (max 150 characters)",
        "Focus on key strengths: skills, experience, or availability",
        "Use plain language, no technical jargon",
        "Do not mention scores or rankings",
        "Start with 'Assigned to {name}'",
    ],
    examples=[
        {
            "input": '{"task_description": "Implement user authentication", "selected_employee": {"name": "Alice", "role": "Backend Developer", "skills": ["Python", "FastAPI", "Auth"], "experience": 4}}',
            "output": '{"reasoning_summary": "Assigned to Alice (Backend Developer) based on strong authentication expertise and Python skills."}'
        }
    ],
)
