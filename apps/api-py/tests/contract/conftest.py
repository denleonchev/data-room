import os
from collections.abc import Iterator
from urllib.parse import urlsplit

import httpx2
import pytest
from sqlalchemy import create_engine, text

from tests.contract.common.factories.base import db_session
from tests.storage_stub import StorageStub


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


@pytest.fixture(scope="session")
def running_storage_stub() -> Iterator[StorageStub]:
    with StorageStub(urlsplit(os.environ["SUPABASE_URL"]).port or 0) as stub:
        yield stub


@pytest.fixture
def storage_stub(running_storage_stub: StorageStub) -> StorageStub:
    running_storage_stub.reset()
    return running_storage_stub
