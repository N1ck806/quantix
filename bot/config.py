"""Bot configuration loaded from the project .env file."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    token: str
    username: str
    public_base_url: str
    secret_key: str
    link_ttl_minutes: int = 10
    login_ttl_minutes: int = 10
    initdata_max_age: int = 86400
    project_root: Path = PROJECT_ROOT

    @property
    def mini_app_url(self) -> str:
        if not self.public_base_url:
            return ""
        return self.public_base_url.rstrip("/") + "/telegram/app"

    @property
    def site_url(self) -> str:
        return self.public_base_url.rstrip("/") if self.public_base_url else "http://127.0.0.1:8000"


def load_settings() -> Settings:
    token = (os.environ.get("TELEGRAM_BOT_TOKEN") or "").strip()
    if not token:
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN не задан. Добавьте его в .env в корне проекта."
        )
    username = (os.environ.get("TELEGRAM_BOT_USERNAME") or "matrixs_solver_bot").strip().lstrip("@")
    public_base_url = (os.environ.get("PUBLIC_BASE_URL") or "").strip().rstrip("/")
    secret_key = os.environ.get("SECRET_KEY") or "dev-secret-key-change-in-prod"
    return Settings(
        token=token,
        username=username,
        public_base_url=public_base_url,
        secret_key=secret_key,
        link_ttl_minutes=int(os.environ.get("TELEGRAM_LINK_TTL_MINUTES", "10") or 10),
        login_ttl_minutes=int(os.environ.get("TELEGRAM_LOGIN_TTL_MINUTES", "10") or 10),
        initdata_max_age=int(os.environ.get("TELEGRAM_INITDATA_MAX_AGE", "86400") or 86400),
    )
