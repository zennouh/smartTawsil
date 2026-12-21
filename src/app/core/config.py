from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str

    DEBUG: bool = False

    DATABASE_URL: str

    JWT_SECRET_KEY: str = Field(min_length=1)
    JWT_EXPIRE_MINUTES: int = 60
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

settings = Settings()
