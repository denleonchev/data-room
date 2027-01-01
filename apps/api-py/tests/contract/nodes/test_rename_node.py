from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import httpx2
import pytest

from app.auth.models import User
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
    build_name_conflict,
    build_session_headers,
    get_as_user,
    patch_as_user,
)


def rename_node(
    api_client: httpx2.Client, user: User, node_id: str, name: str = "Contracts"
) -> httpx2.Response:
    return patch_as_user(api_client, user, f"/nodes/{node_id}", {"name": name})


def test_renamed_folder_is_returned_and_listed(api_client: httpx2.Client) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    folder = FolderFactory(
        parent=data_room,
        name="Legal",
        created_at=datetime(2026, 1, 2, 3, 4, 5),
        updated_at=datetime(2026, 1, 2, 3, 4, 5),
    )

    response = rename_node(api_client, user, folder.id)

    renamed_folder = response.json()
    assert response.status_code == 200
    assert renamed_folder == {
        "id": folder.id,
        "type": "FOLDER",
        "name": "Contracts",
        "parentId": data_room.id,
        "size": None,
        "mimeType": None,
        "status": None,
        "createdAt": "2026-01-02T03:04:05.000Z",
        "updatedAt": renamed_folder["updatedAt"],
    }
    assert renamed_folder["updatedAt"] > renamed_folder["createdAt"]
    assert get_as_user(api_client, user, "/nodes").json()["nodes"] == [renamed_folder]


def test_renamed_file_keeps_its_contents(api_client: httpx2.Client) -> None:
    user = UserFactory()
    file = FileFactory(parent=RootNodeFactory(owner=user), name="old.pdf", size=2048)

    response = rename_node(api_client, user, file.id, "new.pdf")

    assert response.status_code == 200
    assert response.json()["name"] == "new.pdf"
    assert response.json()["size"] == 2048
    assert response.json()["status"] == "READY"


def test_data_room_can_be_renamed(api_client: httpx2.Client) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)

    response = rename_node(api_client, user, data_room.id, "Acme deal")

    assert response.status_code == 200
    assert get_as_user(api_client, user, "/data-room").json()["name"] == "Acme deal"


def test_new_name_is_trimmed(api_client: httpx2.Client) -> None:
    user = UserFactory()
    folder = FolderFactory(parent=RootNodeFactory(owner=user))

    response = rename_node(api_client, user, folder.id, "  Contracts ")

    assert response.json()["name"] == "Contracts"


def test_node_can_be_renamed_to_its_own_name(api_client: httpx2.Client) -> None:
    user = UserFactory()
    folder = FolderFactory(parent=RootNodeFactory(owner=user), name="Contracts")

    response = rename_node(api_client, user, folder.id, "Contracts")

    assert response.status_code == 200
    assert response.json()["name"] == "Contracts"


@pytest.mark.parametrize("name", ["", "   ", "a" * 256, "Legal/Contracts", "Le\ngal"])
def test_invalid_new_name_is_400(api_client: httpx2.Client, name: str) -> None:
    user = UserFactory()
    folder = FolderFactory(parent=RootNodeFactory(owner=user))

    response = rename_node(api_client, user, folder.id, name)

    assert response.status_code == 400
    assert response.json()["message"] == "Validation failed"


def test_update_without_any_fields_is_400(api_client: httpx2.Client) -> None:
    user = UserFactory()
    folder = FolderFactory(parent=RootNodeFactory(owner=user))

    response = patch_as_user(api_client, user, f"/nodes/{folder.id}", {})

    assert response.status_code == 400
    assert response.json()["message"] == "Validation failed"


def test_new_name_taken_by_a_sibling_is_409(api_client: httpx2.Client) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    FileFactory(parent=data_room, name="Contracts")
    folder = FolderFactory(parent=data_room, name="Legal")

    response = rename_node(api_client, user, folder.id, "Contracts")

    assert response.status_code == 409
    assert response.json() == build_name_conflict("Contracts")


def test_only_one_of_concurrent_renames_to_the_same_name_succeeds(
    api_client: httpx2.Client,
) -> None:
    user = UserFactory()
    data_room = RootNodeFactory(owner=user)
    folder_ids = [FolderFactory(parent=data_room).id for _ in range(5)]
    headers = build_session_headers(user)

    def rename_to_contracts(folder_id: str) -> httpx2.Response:
        return api_client.patch(
            f"/nodes/{folder_id}", json={"name": "Contracts"}, headers=headers
        )

    with ThreadPoolExecutor(max_workers=5) as executor:
        responses = list(executor.map(rename_to_contracts, folder_ids))

    status_codes = sorted(response.status_code for response in responses)
    assert status_codes == [200, 409, 409, 409, 409]


def test_grantee_cannot_rename_a_shared_folder(api_client: httpx2.Client) -> None:
    grantee = UserFactory()
    shared_folder = FolderFactory()
    RestrictedShareFactory(node=shared_folder, grantee_email=grantee.email)

    response = rename_node(api_client, grantee, shared_folder.id)

    assert response.status_code == 404
    assert response.json() == NODE_NOT_FOUND


def test_renaming_an_unknown_node_is_404(api_client: httpx2.Client) -> None:
    response = rename_node(api_client, UserFactory(), "unknown")

    assert response.status_code == 404
    assert response.json() == NODE_NOT_FOUND


def test_rename_is_401_without_a_session(api_client: httpx2.Client) -> None:
    response = api_client.patch(
        f"/nodes/{FolderFactory().id}", json={"name": "Contracts"}
    )

    assert response.status_code == 401
    assert response.json() == UNAUTHORIZED
