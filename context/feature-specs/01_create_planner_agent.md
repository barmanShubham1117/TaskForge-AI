Read `AGENTS.md` before starting.

I want you to create a Sprint series planner agent. These sprint series can have one or multiple sprints, depending upon the scenario.

Requirements:
- Logs:
    - Generate logs for each error, success, warning or any decision and info
    - Daily log files created automatically in `logs/` directory with format `TaskForgeAI {YYYY-MM-DD}.log`
    - Each log entry includes timestamp, logger name, level, and message
    - Console output shows INFO level and above; file output includes DEBUG and above
- Model:
    - Create a sprint(s) model in `sprint_model.py`, using the commented structure which exist in the file
- Agent:
    - `planner_agent.py` will act as a expert sprint series planner agent.
    - It will recieve a transcript of meeting, which will be used for planning
    - Perform necessary validations on it.
    - Generate a prompt accordingly with all the instructions, context, response format and other related information
    - Then calls the LLM to get the response
    - Validate the response recieved from the `llm_service.py`
    - Tracks how much time is taken for the complete process.
- Service:
    - Create `llm_service.py` which will act as a service layer only.
    - Use Groq as primary LLM, using installed Groq package.
    - Use Ollama(local) as fallback alternative LLM. 
    - LLM configuarations are already defined in `.env` file, using `python-dotenv` python package.
    - Use `sprint_model.py` model (if required).
    - It should STRICTLY return JSON value
    - Tracks how much time is taken by the LLM to get the response

Notes:
- Do not use any deprecated method.
- Install packages if required

Sample Groq implementation (for reference):
```
from groq import Groq
import json

groq = Groq()

response = groq.chat.completions.create(
    model="openai/gpt-oss-20b",
    messages=[
        {"role": "system", "content": "Extract product review information from the text."},
        {
            "role": "user",
            "content": "I bought the UltraSound Headphones last week and I'm really impressed! The noise cancellation is amazing and the battery lasts all day. Sound quality is crisp and clear. I'd give it 4.5 out of 5 stars.",
        },
    ],
    response_format={
        "type": "json_schema",
        "json_schema": {
            "name": "product_review",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": {
                    "product_name": {"type": "string"},
                    "rating": {"type": "number"},
                    "sentiment": {
                        "type": "string",
                        "enum": ["positive", "negative", "neutral"]
                    },
                    "key_features": {
                        "type": "array",
                        "items": {"type": "string"}
                    }
                },
                "required": ["product_name", "rating", "sentiment", "key_features"],
                "additionalProperties": False
            }
        }
    }
)

result = json.loads(response.choices[0].message.content or "{}")
print(json.dumps(result, indent=2))
```