import os
from collections.abc import Iterator

import httpx2
import pytest
from sqlalchemy import create_engine, text

from tests.contract.common.factories.base import db_session


@pytest.fixture(scope="session")
def api_client() -> Iterator[httpx2.Client]:
    base_url = os.environ.get("BASE_URL")
    if not base_url:
        pytest.exit("BASE_URL is not set: point it at a running API", returncode=2)
    with httpx2.Client(base_url=base_url, timeout=10) as client:
        yield client


@pytest.fixture(scope="session", autouse=True)
def connect_factories_to_test_database() -> Iterator[None]:
    engine = create_engine(os.environ["TEST_DATABASE_URL"])
    db_session.configure(bind=engine)
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def truncate_tables() -> Iterator[None]:
    yield
    # Every seeded table references user, so CASCADE empties them all.
    db_session.execute(text('TRUNCATE "user" CASCADE'))
    db_session.commit()
    db_session.remove()
