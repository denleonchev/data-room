import asyncio
from collections.abc import Iterator

import pytest

from app.config import settings
from app.storage.client import StorageClient
from app.storage.errors import StorageError
from tests.storage_stub import StorageStub


@pytest.fixture
def storage_stub(monkeypatch: pytest.MonkeyPatch) -> Iterator[StorageStub]:
    with StorageStub() as stub:
        monkeypatch.setattr(settings, "supabase_url", stub.url)
        yield stub


def test_objects_are_deleted_with_the_service_role_key(
    storage_stub: StorageStub,
) -> None:
    asyncio.run(StorageClient().delete_objects(["first", "second"]))

    assert storage_stub.delete_requests == [["first", "second"]]
    assert storage_stub.authorization == "Bearer unit-tests-key"


def test_objects_are_deleted_a_thousand_per_request(storage_stub: StorageStub) -> None:
    object_keys = [f"object-{number}" for number in range(2500)]

    asyncio.run(StorageClient().delete_objects(object_keys))

    assert [len(keys) for keys in storage_stub.delete_requests] == [1000, 1000, 500]


def test_storage_failure_raises_a_storage_error(storage_stub: StorageStub) -> None:
    storage_stub.is_failing = True

    with pytest.raises(StorageError):
        asyncio.run(StorageClient().delete_objects(["first"]))


def test_unreachable_storage_raises_a_storage_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "supabase_url", "http://localhost:1")

    with pytest.raises(StorageError):
        asyncio.run(StorageClient().delete_objects(["first"]))
