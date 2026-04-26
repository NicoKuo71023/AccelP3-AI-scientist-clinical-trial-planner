from functools import lru_cache

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()


class Settings(BaseSettings):
    app_env: str = Field(default="development", alias="APP_ENV")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    logs_dir: str = Field(default="logs", alias="LOGS_DIR")
    max_revision_rounds: int = Field(default=3, alias="MAX_REVISION_ROUNDS")
    openai_request_timeout_seconds: int = Field(default=240, alias="OPENAI_REQUEST_TIMEOUT_SECONDS")
    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-5.2", alias="OPENAI_MODEL")
    openai_critic_model: str = Field(default="", alias="OPENAI_CRITIC_MODEL")
    openai_base_url: str = Field(default="https://api.openai.com/v1", alias="OPENAI_BASE_URL")
    pubmed_api_key: str = Field(default="", alias="PUBMED_API_KEY")
    pubmed_tool: str = Field(default="ai_scientist_trial_planner", alias="PUBMED_TOOL")
    pubmed_email: str = Field(default="", alias="PUBMED_EMAIL")
    pubmed_base_url: str = Field(
        default="https://eutils.ncbi.nlm.nih.gov/entrez/eutils",
        alias="PUBMED_BASE_URL",
    )
    clinicaltrials_api_base: str = Field(
        default="https://clinicaltrials.gov/api/query",
        alias="CLINICALTRIALS_API_BASE",
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
