from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List


@dataclass
class PromptContract:
    version: str
    role: str
    task: str
    input_schema: str
    output_schema: str
    constraints: List[str]
    examples: List[Dict[str, str]]

__all__ = ["PromptContract"]
