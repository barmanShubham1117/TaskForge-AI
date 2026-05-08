from dataclasses import dataclass


@dataclass
class Settings:
    app_name: str = "TaskForge AI"
    app_version: str = "0.1.0"
    app_description: str = "AI-powered sprint planning API"


settings = Settings()
