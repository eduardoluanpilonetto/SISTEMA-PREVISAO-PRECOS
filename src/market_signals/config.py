"""Configuração por variáveis de ambiente (prefixo SINAIS_) e arquivo .env local não versionado."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Parâmetros de execução. Segredos nunca têm valor padrão e nunca vão para o repositório."""

    model_config = SettingsConfigDict(
        env_prefix="SINAIS_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # URL usada pela aplicação e pelos jobs (papel sem DDL; ver ADR-001).
    database_url: SecretStr | None = Field(default=None)
    # URL do papel dono do schema, usada apenas para rodar migrações.
    migrations_database_url: SecretStr | None = Field(default=None)
    # Papel de banco da aplicação que recebe permissões de DML nas migrações.
    app_db_role: str = Field(default="sinais_app", pattern=r"^[a-z_][a-z0-9_]{0,62}$")
    log_dir: Path = Field(default=Path("var/logs"))
    # Cache local das respostas brutas das fontes de dados (RNF-016).
    cache_dir: Path = Field(default=Path("var/cache"))
    # Interface web (RN-036): só loopback por padrão; outro endereço exige configuração explícita.
    web_host: str = Field(default="127.0.0.1")
    web_port: int = Field(default=8000, ge=1, le=65535)
    # Nomes extras aceitos no cabeçalho Host quando exposta (separados por vírgula).
    web_allowed_hosts: str = Field(default="")
    log_level: str = Field(default="INFO")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


class ConfigurationError(RuntimeError):
    """Configuração obrigatória ausente ou inválida."""


def require_secret(value: SecretStr | None, env_name: str) -> str:
    if value is None or not value.get_secret_value():
        raise ConfigurationError(
            f"Variável de ambiente {env_name} não definida. Veja .env.example e o README."
        )
    return value.get_secret_value()
