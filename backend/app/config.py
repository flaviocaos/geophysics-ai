"""Configuração central da aplicação (variáveis de ambiente)."""
from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Geophysics AI"
    environment: str = "development"

    database_url: str = "postgresql+psycopg2://geophysicsai:geophysicsai@db:5432/geophysicsai"
    redis_url: str = "redis://redis:6379/0"

    s3_endpoint_url: str = "http://minio:9000"
    s3_access_key: str = "geophysicsai"
    s3_secret_key: str = "geophysicsai-secret"
    s3_bucket_layers: str = "geophysics-ai-layers"
    s3_bucket_reports: str = "geophysics-ai-reports"

    anthropic_api_key: str | None = None
    agent_model: str = "claude-sonnet-4-5"
    agent_max_tool_iterations: int = 8

    # Login (Supabase). Ver app/auth.py.
    supabase_url: str = ""                      # https://<projeto>.supabase.co
    admin_user_ids: str = ""                    # números de conta (User UID), separados por vírgula: veem tudo
    acesso_levantamentos: Literal["proprios", "todos"] = "proprios"
    cors_origins: str = ""                      # sites que podem chamar a API, separados por vírgula

    # Mudança de banco, uma vez só. Ver app/copiar_banco.py.
    database_url_antigo: str = ""

    @property
    def admins(self) -> set[str]:
        return {x.strip().lower() for x in self.admin_user_ids.split(",") if x.strip()}

    @property
    def origens(self) -> list[str]:
        return [x.strip().rstrip("/") for x in self.cors_origins.split(",") if x.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
