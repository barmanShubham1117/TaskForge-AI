from __future__ import annotations

import json
import logging
import os
import re
import time
from pathlib import Path
from typing import Any

from groq import Groq
import requests

from utils.logger import get_logger


class LLMService:
    def __init__(self) -> None:
        self.logger = get_logger(self.__class__.__name__)
        self.env = self._load_dotenv(Path(__file__).parent.parent / ".env")
        self.groq_api_key = self._get_config_value("GROQ_API_KEY")
        self.groq_model = self._get_config_value("GROQ_MODEL", default="openai/gpt-oss-20b")
        self.groq_timeout = float(self._get_config_value("GROQ_TIMEOUT", default="30"))
        self.ollama_endpoint = self._get_config_value("OLLAMA_ENDPOINT", default="http://localhost:11434/api/generate")
        self.ollama_model = self._get_config_value("OLLAMA_MODEL", default="gemma4:latest")
        self.ollama_timeout = float(self._get_config_value("OLLAMA_TIMEOUT", default="60"))

    def _load_dotenv(self, path: Path) -> dict[str, str]:
        if not path.exists():
            return {}

        config: dict[str, str] = {}
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" not in line:
                continue
            key, value = line.split("=", 1)
            config[key.strip()] = value.strip().strip('"').strip("'")
        return config

    def _get_config_value(self, name: str, default: str = "") -> str:
        return os.getenv(name, self.env.get(name, default)) or default

    def generate_sprint_plan(self, prompt: str, schema: dict[str, Any]) -> Any:
        return self.generate_structured_json(
            prompt=prompt,
            schema=schema,
            schema_name="sprint_plan",
            system_message="You are an expert sprint series planner. Create a structured sprint series plan from the meeting transcript provided by the user.",
        )

    def generate_structured_json(
        self,
        prompt: str,
        schema: dict[str, Any],
        schema_name: str = "structured_response",
        system_message: str = "Return only valid JSON matching the provided schema.",
    ) -> Any:
        start_time = time.perf_counter()
        try:
            if self.groq_api_key:
                self.logger.info("Using Groq as primary LLM provider.")
                return self._generate_with_groq(prompt, schema, schema_name, system_message)

            self.logger.warning("Groq API key is missing, falling back to Ollama.")
            return self._generate_with_ollama(prompt, schema)
        except Exception as exc:  # noqa: BLE001
            self.logger.warning("Primary Groq call failed, attempting Ollama fallback: %s", exc)
            return self._generate_with_ollama(prompt, schema)
        finally:
            elapsed = time.perf_counter() - start_time
            self.logger.info("LLM service completed in %.3f seconds", elapsed)

    def _generate_with_groq(
        self,
        prompt: str,
        schema: dict[str, Any],
        schema_name: str,
        system_message: str,
    ) -> Any:
        self.logger.debug("Preparing Groq chat completions request for model %s", self.groq_model)
        client = Groq(api_key=self.groq_api_key, timeout=self.groq_timeout)
        
        completion = client.chat.completions.create(
            model=self.groq_model,
            messages=[
                {
                    "role": "system",
                    "content": system_message
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            response_format={ 'type': 'json_schema', 'json_schema': { 'name': schema_name, 'strict': True, 'schema': schema, }, },
            temperature=0.2,
            max_completion_tokens=4000,
            stream=False
        )

        self.logger.debug("Groq response received: %s", completion)
        if completion.choices and len(completion.choices) > 0:
            raw = completion.choices[0].message.content
            self.logger.debug("Extracted content from Groq response")
            return self._ensure_json(raw)
        
        raise ValueError("Groq response did not contain any choices")

    def _generate_with_ollama(self, prompt: str, schema: dict[str, Any]) -> Any:
        self.logger.info("Using Ollama fallback at %s", self.ollama_endpoint)
        payload = {
            "model": self.ollama_model,
            "prompt": prompt,
            "temperature": 0.2,
            "max_tokens": 4000,
            'stream': False,
            'format': schema
        }

        response = requests.post(self.ollama_endpoint, json=payload, timeout=self.ollama_timeout)
        response.raise_for_status()
        raw_payload = response.json()
        self.logger.debug("Ollama response payload: %s", raw_payload)

        if isinstance(raw_payload, dict) and "response" in raw_payload:
            return self._ensure_json(raw_payload["response"])

        if isinstance(raw_payload, str):
            return self._ensure_json(raw_payload)

        return self._ensure_json(json.dumps(raw_payload))

    def _ensure_json(self, raw_text: str) -> Any:
        self.logger.debug("Ensuring JSON response from raw text.")
        if not isinstance(raw_text, str):
            raise ValueError("LLM output was not text")

        cleaned = raw_text.strip()
        cleaned = re.sub(r"^```json\s*|```$", "", cleaned, flags=re.IGNORECASE).strip()

        if cleaned.startswith("{") or cleaned.startswith("["):
            try:
                return json.loads(cleaned)
            except json.JSONDecodeError:
                pass

        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end != -1 and start < end:
            candidate = cleaned[start:end + 1]
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                pass

        start = cleaned.find("[")
        end = cleaned.rfind("]")
        if start != -1 and end != -1 and start < end:
            candidate = cleaned[start:end + 1]
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                pass

        raise ValueError("LLM output was not valid JSON")


__all__ = ["LLMService"]
