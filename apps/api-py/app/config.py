from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    cors_origin: str
    better_auth_secret: str


settings = Settings()  # pyright: ignore[reportCallIssue]
