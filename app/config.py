from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(slots=True)
class Settings:
    app_name: str = "OnPrem Mental Assistant API"
    environment: str = os.getenv("APP_ENV", "dev")
    secret_key: str = os.getenv("APP_SECRET_KEY", "dev-secret-change-me")
    retention_days: int = int(os.getenv("RETENTION_DAYS", "30"))
    hotline_endpoint: str = os.getenv("HOTLINE_ENDPOINT", "https://hotline.local/escalate")
    safety_level: str = os.getenv("SAFETY_LEVEL", "conservative")


settings = Settings()
