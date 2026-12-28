import os
from functools import lru_cache

from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()


class Settings(BaseModel):
    """Typed application settings loaded from environment variables."""

    google_api_key: str = Field(default="")
    gemini_model: str = Field(default="gemini-3.5-flash-lite")
    langchain_tracing_v2: str = Field(default="false")
    langchain_api_key: str = Field(default="")
    langchain_project: str = Field(default="voice-ai-repair-agent")
    postgres_url: str = Field(default="")
    mongo_url: str = Field(default="")
    mongo_db_name: str = Field(default="repair_service")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings loaded from the environment."""
    return Settings(
        google_api_key=os.getenv("GOOGLE_API_KEY", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip(),
        langchain_tracing_v2=os.getenv("LANGCHAIN_TRACING_V2", "false").strip(),
        langchain_api_key=os.getenv("LANGCHAIN_API_KEY", "").strip(),
        langchain_project=os.getenv("LANGCHAIN_PROJECT", "voice-ai-repair-agent").strip(),
        postgres_url=os.getenv("POSTGRES_URL", "").strip(),
        mongo_url=os.getenv("MONGO_URL", "").strip(),
        mongo_db_name=os.getenv("MONGO_DB_NAME", "repair_service").strip(),
    )
