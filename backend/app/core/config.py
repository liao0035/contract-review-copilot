"""Settings from environment variables or backend/.env."""

from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    # No provider default: backend/.env is the only place that picks the provider.
    # Any OpenAI-compatible endpoint works. Missing values are reported when the
    # model is first used, so the health check still works without them.
    llm_api_key: SecretStr | None = None
    llm_base_url: str | None = None
    llm_model: str | None = None
    chroma_path: Path = BACKEND_DIR / "chroma_db"
    # Bundled inside backend/ so a deploy that only ships this folder still works.
    policy_path: Path = BACKEND_DIR / "data" / "corporate_policy.md"
    sample_contract_path: Path = BACKEND_DIR / "data" / "sample_vendor_contract.txt"
    # Browser origins allowed to call the API (the Vite dev server).
    cors_origins: list[str] = ["http://localhost:5173"]
    # Analyses allowed per day across all users; unset means no cap. Each one
    # costs real money, so the hosted deployment sets it.
    daily_analysis_limit: int | None = None
    # Where "a day" starts and ends for that cap.
    daily_limit_timezone: str = "America/Toronto"
