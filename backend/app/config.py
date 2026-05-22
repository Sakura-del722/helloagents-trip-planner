import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel


BACKEND_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_DIR / ".env", override=True)


def _get_bool_env(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default

    return value.strip().lower() in {"1", "true", "yes", "on"}


class Settings(BaseModel):
    app_name: str = "helloagents-trip-planner backend"
    api_prefix: str = "/api"
    cors_origin_regex: str = r"http://(localhost|127\.0\.0\.1):\d+"
    amap_api_key: str | None = os.getenv("AMAP_API_KEY") or None
    unsplash_access_key: str | None = os.getenv("UNSPLASH_ACCESS_KEY") or None
    llm_api_key: str | None = os.getenv("LLM_API_KEY") or None
    llm_base_url: str | None = os.getenv("LLM_BASE_URL") or None
    llm_model: str | None = os.getenv("LLM_MODEL") or None
    use_mock_tools: bool = _get_bool_env("USE_MOCK_TOOLS", True)


settings = Settings()
