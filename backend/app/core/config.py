"""Settings from environment variables or backend/.env."""

from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    llm_api_key: SecretStr | None = None
    # Any OpenAI-compatible endpoint; the default is Gemini's.
    llm_base_url: str = "https://generativelanguage.googleapis.com/v1beta/openai/"
    llm_model: str = "gemini-3.8-flash"
    chroma_path: Path = BACKEND_DIR / "chroma_db"
    policy_path: Path = BACKEND_DIR.parent / "sample_docs" / "corporate_policy.md"
