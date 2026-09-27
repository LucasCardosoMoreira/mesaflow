from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://mesaflow:mesaflow@localhost:55432/mesaflow"
    database_url_unpooled: str = ""
    environment: str = "development"
    app_origin: str = "http://localhost:5173"
    demo_mode: bool = False
    bootstrap_password: str = ""
    demo_password: str = ""
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
if settings.environment == "production" and settings.demo_mode:
    raise RuntimeError("Modo de demonstração não pode ser habilitado em produção.")
if settings.environment != "development" and "sslmode=require" not in settings.database_url:
    raise RuntimeError("Conexão PostgreSQL requer TLS fora do ambiente local.")
