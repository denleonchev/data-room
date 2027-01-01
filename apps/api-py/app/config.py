from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    cors_origin: str
    better_auth_secret: str
    supabase_url: str
    supabase_service_role_key: str
    supabase_storage_bucket: str


settings = Settings()  # pyright: ignore[reportCallIssue]
