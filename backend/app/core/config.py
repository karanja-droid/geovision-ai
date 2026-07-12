from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import List

class Settings(BaseSettings):
    app_name: str = "GeoVision AI"
    environment: str = "development"
    secret_key: str = "dev-only-change-in-prod"
    database_url: str = "postgresql://geovision:geovision123@localhost:5432/geovision_db"

    backend_cors_origins: List[str] = []

    @field_validator("backend_cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    class Config:
        env_file = ".env"
        case_sensitive = False

settings = Settings()
