"""Configuration management for Blog Automation System."""

from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )
    
    # OpenAI API
    openai_api_key: str = Field(..., description="OpenAI API Key")
    openai_org_id: str | None = Field(None, description="OpenAI Organization ID")
    
    # Model settings
    gpt_model: str = Field("gpt-4o", description="GPT model for text generation")
    dalle_model: str = Field("dall-e-3", description="DALL-E model for image generation")
    
    # Paths
    prompts_dir: Path = Field(
        default=Path(__file__).parent / "src" / "prompts",
        description="Directory containing prompt templates"
    )
    output_dir: Path = Field(
        default=Path(__file__).parent / "output",
        description="Directory for generated content"
    )


class ProductInfo:
    """티바인 저당 유자차 제품 정보."""
    
    name: str = "티바인 저당 유자차"
    key_features: list[str] = [
        "당류 50% 감소",
        "국내산 유자 사용",
        "자연스러운 단맛"
    ]
    target_audience: str = "당 섭취를 줄이고 싶은 건강 관심층"


# Singleton settings instance
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
