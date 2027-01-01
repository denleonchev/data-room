import httpx2

from tests.contract.common.factories.nodes import (
    FileFactory,
    FolderFactory,
    RootNodeFactory,
)
from tests.contract.common.factories.shares import RestrictedShareFactory
from tests.contract.common.factories.users import UserFactory
from tests.contract.common.helpers import (
    NODE_NOT_FOUND,
    UNAUTHORIZED,
    delete_as_user,
    get_as_user,
)
from tests.storage_stub import StorageStub


def test_deleted_file_disappears_from_the_list_and_storage(
    api_client: httpx2.Client, storage_stub: StorageStub
) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    file = FileFactory(parent=data_room)
    staying_file = FileFactory(parent=data_room)

    response = delete_as_user(api_client, user, f"/nodes/{file.id}")

    assert response.status_code == 204
    assert response.content == b""
    [listed_node] = get_as_user(api_client, user, "/nodes").json()["nodes"]
    assert listed_node["id"] == staying_file.id
    assert storage_stub.delete_requests == [[file.storage_key]]


def test_deleted_folder_takes_everything_inside_along(
    api_client: httpx2.Client, storage_stub: StorageStub
) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    folder = FolderFactory(parent=data_room)
    file = FileFactory(parent=folder)
    nested_file = FileFactory(parent=FolderFactory(parent=folder))
    FileFactory(parent=data_room)

    response = delete_as_user(api_client, user, f"/nodes/{folder.id}")

    assert response.status_code == 204
    subtree_stats = get_as_user(
        api_client, user, f"/nodes/{data_room.id}/subtree-stats"
    )
    assert subtree_stats.json() == {"folders": 0, "files": 1}
    [deleted_keys] = storage_stub.delete_requests
    assert set(deleted_keys) == {file.storage_key, nested_file.storage_key}


def test_deleting_an_empty_folder_leaves_storage_alone(
    api_client: httpx2.Client, storage_stub: StorageStub
) -> None:
    user = UserFactory()
    folder = FolderFactory(parent=RootNodeFactory(owner=user))

    response = delete_as_user(api_client, user, f"/nodes/{folder.id}")

    assert response.status_code == 204
    assert storage_stub.delete_requests == []


def test_storage_failure_does_not_fail_the_delete(
    api_client: httpx2.Client, storage_stub: StorageStub
) -> None:
    user = UserFactory()
    file = FileFactory(parent=RootNodeFactory(owner=user))
    storage_stub.is_failing = True

    response = delete_as_user(api_client, user, f"/nodes/{file.id}")

    assert response.status_code == 204
    assert get_as_user(api_client, user, "/nodes").json()["nodes"] == []


def test_deleted_shared_folder_closes_for_its_grantee(
    api_client: httpx2.Client,
) -> None:
    owner = UserFactory()
    grantee = UserFactory()
    shared_folder = FolderFactory(parent=RootNodeFactory(owner=owner))
    RestrictedShareFactory(node=shared_folder, grantee_email=grantee.email)

    response = delete_as_user(api_client, owner, f"/nodes/{shared_folder.id}")

    assert response.status_code == 204
    listing = get_as_user(api_client, grantee, "/nodes", {"parentId": shared_folder.id})
    assert listing.status_code == 404


def test_deleting_the_data_room_is_400(api_client: httpx2.Client) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)

    response = delete_as_user(api_client, user, f"/nodes/{data_room.id}")

    assert response.status_code == 400
    assert response.json() == {
        "statusCode": 400,
        "message": "A Data Room can't be deleted",
        "error": "RootNodeError",
    }


def test_grantee_cannot_delete_a_shared_folder(api_client: httpx2.Client) -> None:
    grantee = UserFactory()
    shared_folder = FolderFactory()
    RestrictedShareFactory(node=shared_folder, grantee_email=grantee.email)

    response = delete_as_user(api_client, grantee, f"/nodes/{shared_folder.id}")

    assert response.status_code == 404
    assert response.json() == NODE_NOT_FOUND


def test_deleting_a_node_twice_is_404(api_client: httpx2.Client) -> None:
    user = UserFactory()
    folder = FolderFactory(parent=RootNodeFactory(owner=user))
    delete_as_user(api_client, user, f"/nodes/{folder.id}")

    response = delete_as_user(api_client, user, f"/nodes/{folder.id}")

    assert response.status_code == 404
    assert response.json() == NODE_NOT_FOUND


def test_delete_is_401_without_a_session(api_client: httpx2.Client) -> None:
    response = api_client.delete(f"/nodes/{FolderFactory().id}")

    assert response.status_code == 401
    assert response.json() == UNAUTHORIZED
