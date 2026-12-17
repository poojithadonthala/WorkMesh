from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = Field(default="development", alias="APP_ENV")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    backend_port: int = Field(default=8000, alias="BACKEND_PORT")
    frontend_port: int = Field(default=5173, alias="FRONTEND_PORT")

    database_url: str = Field(
        default="postgresql+psycopg2://postgres:postgres@127.0.0.1:5432/workmesh_dev",
        alias="DATABASE_URL",
    )

    jwt_secret_key: str = Field(
        default="local-development-only-secret-key-change-before-deployment-2026",
        alias="JWT_SECRET_KEY",
    )
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    jwt_access_token_expire_minutes: int = Field(
        default=60, alias="JWT_ACCESS_TOKEN_EXPIRE_MINUTES"
    )
    password_hash_scheme: str = Field(default="bcrypt", alias="PASSWORD_HASH_SCHEME")

    invitation_code_pepper: str = Field(
        default="change-me-in-local-env", alias="INVITATION_CODE_PEPPER"
    )

    cors_origins: str = Field(default="http://localhost:5173", alias="CORS_ORIGINS")

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()

