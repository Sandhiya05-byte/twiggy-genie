import os
os.environ["DATABASE_URL"] = "sqlite:///./tests/test_twiggy_genie.db"
os.environ["JWT_SECRET"] = "test-secret-key-for-local-test-suite"
os.environ["CONFIRMATION_TTL_SECONDS"] = "300"
os.environ["ORDER_SIMULATOR_DELAY_SECONDS"] = "300"

from fastapi.testclient import TestClient
import pytest

from backend.app.main import app


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


def create_token(client: TestClient, *, diet="veg", allergens=None, city="Bengaluru", budget=1000):
    response = client.post(
        "/api/eval/token",
        json={"diet": diet, "allergens": allergens or [], "city": city, "budget": budget},
    )
    assert response.status_code == 200, response.text
    return response.json()["token"]

