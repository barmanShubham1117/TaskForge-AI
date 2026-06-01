from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


@dataclass
class TranscriptAnalysis:
    timeline: bool = False
    tech_stack: bool = False
    priorities: bool = False
    scope: bool = False


@dataclass
class ClarificationQuestion:
    field: str
    question: str


@dataclass
class ClarificationArtifact:
    missing_fields: List[str] = field(default_factory=list)
    questions: List[ClarificationQuestion] = field(default_factory=list)
    has_gaps: bool = False
