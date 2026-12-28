# Settings for the app. Every value can come from an env variable.
import os
from typing import Literal

from pydantic import SecretStr, ValidationError
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Names match env variables, ignoring case.
    # So app_env reads APP_ENV, and database_url reads DATABASE_URL.
    app_name: str = "Deploy Demo"
    app_version: str = "0.1.0"
    # Only these three words are allowed. Others fail at startup.
    app_env: Literal["dev", "test", "prod"] = "dev"
    # The default is an in-memory database, fine for learning.
    database_url: str = "sqlite://"
    # SecretStr hides the value when settings are printed.
    api_key: SecretStr = SecretStr("")


def get_settings() -> Settings:
    # Build a fresh Settings object from the current environment.
    return Settings()


if __name__ == "__main__":
    # Pretend the server set these environment variables.
    db = "postgresql+psycopg://app:pw@db:5432/app"
    os.environ["APP_ENV"] = "prod"
    os.environ["DATABASE_URL"] = db
    os.environ["API_KEY"] = "my-secret-key"

    settings = get_settings()
    print("app_env:", settings.app_env)
    host_part = settings.database_url.split("@")[1]
    print("database_url host part:", host_part)
    print("api_key printed as:", settings.api_key)
    # Reading the real secret needs an explicit call.
    secret = settings.api_key.get_secret_value()
    print("api_key length:", len(secret))

    # A wrong value is rejected when Settings is created.
    os.environ["APP_ENV"] = "staging"
    try:
        get_settings()
    except ValidationError as error:
        first = error.errors()[0]
        print("rejected:", first["type"])
