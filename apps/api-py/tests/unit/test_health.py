from collections.abc import AsyncIterator

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.db import get_session
from app.main import create_app


class FakeDbSession:
    def __init__(self, execute_error: Exception | None = None) -> None:
        self.execute_error = execute_error

    async def execute(self, _statement: object) -> None:
        if self.execute_error:
            raise self.execute_error


def build_app_with_db_session(session: FakeDbSession) -> FastAPI:
    async def get_fake_session() -> AsyncIterator[FakeDbSession]:
        yield session

    app = create_app()
    app.dependency_overrides[get_session] = get_fake_session
    return app


def test_health_is_ok_when_the_database_answers() -> None:
    app = build_app_with_db_session(FakeDbSession())

    response = TestClient(app).get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "api"}


def test_health_is_503_when_the_database_is_down() -> None:
    connection_error = OperationalError("SELECT 1", {}, OSError("connection refused"))
    app = build_app_with_db_session(FakeDbSession(connection_error))

    response = TestClient(app).get("/health")

    assert response.status_code == 503
    assert response.json() == {
        "statusCode": 503,
        "message": "Database unreachable",
        "error": "Service Unavailable",
    }
