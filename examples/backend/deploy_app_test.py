# Tests for the app. Pytest runs each function named test_*.
# The bottom of this file runs them too, so pytest is optional.
import os

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from deploy_app import create_app
from deploy_config import Settings


def make_client() -> TestClient:
    # A new app with its own empty database, so tests stay apart.
    settings = Settings(api_key="test-key")
    return TestClient(create_app(settings))


def test_health_says_ok():
    response = make_client().get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_ready_checks_database():
    assert make_client().get("/ready").json() == {"status": "ready"}


def test_post_needs_api_key():
    response = make_client().post("/items", json={"name": "tea"})
    assert response.status_code == 401


def test_no_key_set_means_no_writes():
    # If API_KEY is empty, every write is refused.
    client = TestClient(create_app(Settings(api_key="")))
    response = client.post(
        "/items",
        json={"name": "tea"},
        headers={"x-api-key": ""},
    )
    assert response.status_code == 503


def test_post_then_count():
    client = make_client()
    headers = {"x-api-key": "test-key"}
    response = client.post(
        "/items",
        json={"name": "tea"},
        headers=headers,
    )
    assert response.status_code == 201
    assert client.get("/items/count").json() == {"count": 1}


def test_settings_read_environment():
    # Set environment variables, read them, then remove them again.
    os.environ["APP_ENV"] = "prod"
    os.environ["API_KEY"] = "from-env"
    try:
        settings = Settings()
        assert settings.app_env == "prod"
        assert settings.api_key.get_secret_value() == "from-env"
    finally:
        del os.environ["APP_ENV"]
        del os.environ["API_KEY"]


def test_bad_environment_value_is_rejected():
    os.environ["APP_ENV"] = "staging"
    try:
        with pytest.raises(ValidationError):
            Settings()
    finally:
        del os.environ["APP_ENV"]


if __name__ == "__main__":
    # Run each test_ function in this file, in alphabetical order.
    names = [name for name in dir() if name.startswith("test_")]
    for name in names:
        globals()[name]()
        print("PASS", name)
    print(f"{len(names)} tests passed")
