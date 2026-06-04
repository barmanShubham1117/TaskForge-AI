from dataclasses import dataclass
from typing import Optional

from .clarification import ClarificationArtifact


@dataclass
class WorkspaceMetadata:
    workspace_id: str
    workspace_name: Optional[str] = None
    owner: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    clarification: Optional[ClarificationArtifact] = None
