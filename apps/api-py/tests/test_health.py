from collections.abc import AsyncIterator

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.db import get_session
from app.main import create_app


class FakeSession:
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error

    async def execute(self, _statement: object) -> None:
        if self.error:
            raise self.error


def client(session: FakeSession) -> TestClient:
    async def override() -> AsyncIterator[FakeSession]:
        yield session

    app = create_app()
    app.dependency_overrides[get_session] = override
    return TestClient(app)


def test_health_is_ok_when_the_database_answers() -> None:
    res = client(FakeSession()).get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok", "service": "api"}


def test_health_is_503_when_the_database_is_down() -> None:
    error = OperationalError("SELECT 1", {}, OSError("connection refused"))
    res = client(FakeSession(error)).get("/health")
    assert res.status_code == 503
    assert res.json() == {
        "statusCode": 503,
        "message": "Database unreachable",
        "error": "Service Unavailable",
    }
