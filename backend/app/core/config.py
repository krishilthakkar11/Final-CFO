import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

# Calculate absolute path to the .env file in the backend directory
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
env_path = os.path.join(BACKEND_DIR, ".env")

class Settings(BaseSettings):
    DATABASE_URL: str = Field(default="postgresql://cfo_admin:cfo_secure_password123@localhost:5432/cfo_lens_v2")
    LOCAL_DATABASE_URL: str = Field(default="postgresql://cfo_admin:cfo_secure_password123@localhost:5432/cfo_lens_v2")

    PORT: int = 8000
    HOST: str = "0.0.0.0"
    
    # JWT security settings
    JWT_SECRET_KEY: str = Field(default="cfo_super_secret_signing_key_for_jwt_tokens_2026_cfo_lens")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours (1440 minutes)
    
    # CORS settings (comma-separated origins)
    CORS_ALLOWED_ORIGINS: str = "http://localhost:5173"

    # Frontend URL for links sent in emails
    FRONTEND_URL: str = Field(default="http://localhost:5173")

    # Resend API Key & SMTP Mail settings
    RESEND_API_KEY: str | None = None
    SMTP_EMAIL: str | None = None
    SMTP_PASSWORD: str | None = None

    # LLM Settings — supports OpenAI-compatible APIs AND Anthropic (Claude)
    # LLM_PROVIDER: 'openai' for Gemini/OpenAI/Kimi/DeepSeek, 'anthropic' for Claude
    LLM_PROVIDER: str = "openai"
    LLM_API_KEY: str | None = None
    LLM_BASE_URL: str = "https://generativelanguage.googleapis.com/v1beta/openai"
    LLM_MODEL: str = "gemini-2.0-flash"
    LLM_TEMPERATURE: float = 0.3

    # Agent Settings
    TAVILY_API_KEY: str | None = None

    # AI Credit Tracking — set this to your current Anthropic prepaid balance.
    # Update whenever you top up on console.anthropic.com and restart the server.
    AI_BUDGET_USD: float = 20.0

    model_config = SettingsConfigDict(
        env_file=env_path,
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
