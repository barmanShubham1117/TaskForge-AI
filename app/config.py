import os
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Settings:
    app_name: str = "TaskForge AI"
    app_version: str = "0.1.0"
    app_description: str = "AI-powered sprint planning API"
    trello_api_key: str = ""
    trello_api_token: str = ""
    trello_api_base_url: str = "https://api.trello.com/1"

    def __post_init__(self):
        env_path = Path(__file__).parent.parent / ".env"
        env = self._load_dotenv(env_path)
        self.trello_api_key = os.getenv("TRELLO_API_KEY", env.get("TRELLO_API_KEY", "")) or ""
        self.trello_api_token = os.getenv("TRELLO_API_TOKEN", env.get("TRELLO_API_TOKEN", "")) or ""
        self.trello_api_base_url = os.getenv("TRELLO_API_BASE_URL", env.get("TRELLO_API_BASE_URL", self.trello_api_base_url)) or self.trello_api_base_url

    def _load_dotenv(self, path: Path) -> dict[str, str]:
        if not path.exists():
            return {}

        config: dict[str, str] = {}
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            config[key.strip()] = value.strip().strip('"').strip("'")
        return config


settings = Settings()
