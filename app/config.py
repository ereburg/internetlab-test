from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    openai_api_key: str = "sk-no-key-required"
    openai_base_url: str = "http://localhost:8080/v1"
    openai_model: str = "local-model"

    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    owner_email: str = ""

    cors_origins: str = "http://localhost:8000,http://127.0.0.1:8000"
    max_requests_per_minute: int = 10

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
